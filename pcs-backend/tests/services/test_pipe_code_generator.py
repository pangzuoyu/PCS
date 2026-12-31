"""PipeCodeGenerator 集成测试（FMT-3）。

覆盖：基本生成/递增/并发 10/验证/无效符号/锁定。
"""
import asyncio
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.pipe_code_template import (
    PipeCodeTemplate,
    PipeCodeTemplateSequence,
    ProjectPipeCodeConfig,
)
from app.models.project import Project, Workspace
from app.services.exceptions import PcsError
from app.services.pipe_code_generator import PipeCodeGenerator
from app.services.stream_symbol_service import StreamSymbolService

_VALID_FMT = {
    "separator": "-",
    "segments": [
        {"key": "sym", "type": "stream_symbol", "length": 10, "position": 1},
        {"key": "seq", "type": "auto_increment", "length": 3,
         "start_value": 1, "step": 1, "padding": "zero", "position": 2},
    ],
}


async def _publish_fmt(db, project_id, fmt=None):
    """创建项目级 PUBLISHED 配置（绕过模板直建项目配置 + 走 5 态）。"""
    cfg = ProjectPipeCodeConfig(
        project_id=project_id,
        source_template_id=None,
        config_name=f"CFG-{uuid.uuid4().hex[:6]}",
        format_definition_json=fmt or _VALID_FMT,
        status="PUBLISHED",
    )
    db.add(cfg)
    await db.commit()
    return cfg


@pytest_asyncio.fixture
async def make_project(db):
    async def _make():
        ws = Workspace(workspace_type="FORMAL", name=f"ws-{uuid.uuid4().hex[:8]}")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no=f"P-{uuid.uuid4().hex[:8]}",
            project_name="测试项目",
            owner_company="测试业主",
            location="测试地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.commit()
        return proj
    return _make


async def _seed_project_symbol(db, project_id, symbol="FOO"):
    # 项目级符号不在公司表；直接 StreamSymbolService.add_project_symbol
    await StreamSymbolService.add_project_symbol(
        db, project_id=project_id, symbol=symbol,
        name=f"符号 {symbol}", category="PROCESS", actor=type("A", (), {"user_id": uuid.uuid4()})(),
    )


# ---------- 基本生成 ----------


async def test_generate_basic(db, make_project):
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    await _publish_fmt(db, proj.project_id)
    code = await PipeCodeGenerator.generate(
        db, proj.project_id, {"stream_symbol": "FOO"},
    )
    assert code == "FOO-001"


async def test_generate_increments(db, make_project):
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    await _publish_fmt(db, proj.project_id)
    codes = []
    for _ in range(3):
        c = await PipeCodeGenerator.generate(
            db, proj.project_id, {"stream_symbol": "FOO"},
        )
        codes.append(c)
    assert codes == ["FOO-001", "FOO-002", "FOO-003"]


async def test_generate_invalid_symbol_errors(db, make_project):
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    await _publish_fmt(db, proj.project_id)
    with pytest.raises(PcsError) as e:
        await PipeCodeGenerator.generate(
            db, proj.project_id, {"stream_symbol": "MISS"},
        )
    assert e.value.status == 422
    assert e.value.code == "PIPE_CODE_BAD_SYMBOL"


async def test_generate_no_published_config_errors(db, make_project):
    proj = await make_project()
    with pytest.raises(PcsError) as e:
        await PipeCodeGenerator.generate(db, proj.project_id, {})
    assert e.value.code == "PIPE_CODE_NO_CONFIG"


async def test_generate_company_template_fallback_uses_template_sequence(
    db, make_project,
):
    """无项目级配置时回退公司级 PUBLISHED 模板，计数器写独立表（不碰项目配置 FK）。"""
    from sqlalchemy import text

    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    tpl = PipeCodeTemplate(
        template_name=f"TPL-{uuid.uuid4().hex[:8]}",
        format_definition_json=_VALID_FMT,
        status="PUBLISHED",
        version="1",
    )
    db.add(tpl)
    await db.commit()

    codes = []
    for _ in range(2):
        codes.append(
            await PipeCodeGenerator.generate(
                db, proj.project_id, {"stream_symbol": "FOO"},
            )
        )
    assert codes == ["FOO-001", "FOO-002"]

    rows = (
        await db.execute(
            text(
                "SELECT template_id, next_value "
                "FROM pipe_code_template_sequences"
            )
        )
    ).fetchall()
    assert len(rows) == 1
    assert str(rows[0][0]) == str(tpl.template_id)
    assert rows[0][1] == 3

    out = await PipeCodeGenerator.validate(db, proj.project_id, "FOO-002")
    assert out.valid is True


# ---------- 验证 ----------


async def test_validate_round_trip(db, make_project):
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    await _publish_fmt(db, proj.project_id)
    code = await PipeCodeGenerator.generate(
        db, proj.project_id, {"stream_symbol": "FOO"},
    )
    out = await PipeCodeGenerator.validate(db, proj.project_id, code)
    assert out.valid is True
    assert out.errors == []
    assert out.segments["sym"] == "FOO"
    assert out.segments["seq"] == "001"


async def test_validate_invalid_symbol_flags(db, make_project):
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    await _publish_fmt(db, proj.project_id)
    out = await PipeCodeGenerator.validate(db, proj.project_id, "BAD-001")
    assert out.valid is False
    assert any("BAD" in e for e in out.errors)


# ---------- 并发 ----------


async def test_concurrent_generate_unique(db, db_engine, make_project):
    """10 并发：每个生成器拿到独立 session；auto_increment 全部唯一。

    ⚠️ StaticPool 审计（2026-10-18）：`db_engine` 是 `:memory:`，所有 session
    共享**一条**连接 —— 但本条**不受**那个盲区影响，原因是唯一性来自
    `_next_sequence` 的**单语句 UPSERT + RETURNING**（语句级原子，
    与连接拓扑无关；真 PG 上走行锁，结论相同）。
    这里并发跑的意义是验「拼号流程在交错 await 下不出重复」，
    不是模拟生产连接级并发。
    """
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    await _publish_fmt(db, proj.project_id)

    # 10 个并发任务各自 new 一个 session（共享 db_engine in-memory SQLite）
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def worker():
        async with factory() as s:
            code = await PipeCodeGenerator.generate(
                s, proj.project_id, {"stream_symbol": "FOO"},
            )
            return code

    codes = await asyncio.gather(*[worker() for _ in range(10)])
    seqs = sorted(int(c.split("-")[1]) for c in codes)
    assert seqs == list(range(1, 11))
    assert len(set(codes)) == 10


# ---------- 管径 / 等级表 / 段 key 兼容 ----------


async def test_generate_pipe_size_from_calc_and_unit_system(db, make_project):
    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    fmt = {
        "separator": "-",
        "segments": [
            {"key": "pipe_size", "type": "free_text", "length": 2, "regex": "[0-9]{1,2}", "position": 1},
            {"key": "P", "type": "stream_symbol", "length": 5, "position": 2},
            {"key": "seq", "type": "auto_increment", "length": 3, "position": 3},
        ],
    }
    await _publish_fmt(db, proj.project_id, fmt)
    code = await PipeCodeGenerator.generate(
        db, proj.project_id, {"P": "FOO", "pipe_size_mm": "100"},
    )
    assert code == "DN100-FOO-001"

    # 同一项目切到 US ⇒ 英制 NPS
    proj.unit_system = "US"
    await db.commit()
    code_us = await PipeCodeGenerator.generate(
        db, proj.project_id, {"stream_symbol": "FOO", "selected_dn": "100"},
    )
    assert code_us == '4"-FOO-002'


async def test_generate_material_and_class_must_come_from_pipe_class_table(db, make_project):
    from app.models.config_domain import PipeClass

    proj = await make_project()
    await _seed_project_symbol(db, proj.project_id, "FOO")
    db.add(PipeClass(
        class_id="CS-A1",
        class_name="碳钢 A1",
        material_standard="GB/T 150",
        base_material="20#",
        corrosion_allowance=1.5,
        design_pressure=2.0,
        design_temperature=200.0,
        allowable_stress_json={},
        dn_series_json={"min": 15, "max": 300},
        sch_series_json={},
        flange_class="PN16",
        source="COMPANY_STD",
        version="1",
        status="PUBLISHED",
    ))
    await db.commit()
    fmt = {
        "separator": "-",
        "segments": [
            {"key": "P", "type": "stream_symbol", "position": 1},
            {"key": "material", "type": "free_text", "position": 2},
            {"key": "unit_class", "type": "enum", "position": 3, "values": ["0", "1"], "required": True},
            {"key": "seq", "type": "auto_increment", "position": 4, "length": 3},
        ],
    }
    await _publish_fmt(db, proj.project_id, fmt)
    code = await PipeCodeGenerator.generate(
        db, proj.project_id,
        {"P": "FOO", "material": "20#", "unit_class": "CS-A1"},
    )
    assert code.endswith("-CS-A1-001")
    assert code.startswith("FOO-20#-")

    with pytest.raises(PcsError) as e:
        await PipeCodeGenerator.generate(
            db, proj.project_id,
            {"P": "FOO", "material": "自定义材料", "unit_class": "CS-A1"},
        )
    assert e.value.code == "PIPE_CODE_BAD_MATERIAL"

    with pytest.raises(PcsError) as e2:
        await PipeCodeGenerator.generate(
            db, proj.project_id,
            {"P": "FOO", "material": "20#", "unit_class": "CS-UNKNOWN"},
        )
    assert e2.value.code == "PIPE_CODE_BAD_ENUM"


def test_format_pipe_size_si_and_us():
    from app.services.pipe_size_format import format_pipe_size

    assert format_pipe_size(100, "SI") == "DN100"
    assert format_pipe_size(100, "US") == '4"'
    assert format_pipe_size(150, None) == "DN150"
    assert format_pipe_size(40, "US") == '1 1/2"'
