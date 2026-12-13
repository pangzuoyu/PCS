"""批 1 新守卫的**变异自证**（清理计划 §1.6 ⑨ · 2026-12-13）。

## 为什么要有这一份

本仓反复踩的假绿是「**守门没跑**」：

- 守门的判据比较的是**空集**（东西没被采到 ⇒ 恒绿）；
- 守门挂在**旧路径**上（改了 ⇒ 它还在看别的地方）；
- 守门**逻辑本身**写错了（比的东西根本不是要守的东西）。

⇒ ⇒ ⇒ 「守卫在**当前仓库**上通过」**证明不了**它能抓住回归
⇒ ⇒ ⇒ 每条新守卫都必须能证明「**改坏 ⇒ 打红**」。

## 怎么证明（**零生产源码改动**）

① **正向对照**：守卫在**当前仓库**上通过（否则下面全是空话）；
② **变异**：把被守的东西**复制到 tmp** ⇒ **改坏副本** ⇒ 守卫的判据必须报红。

⚠️ **不许**改生产源码来制造「打红」⇒ 所以这里跑的都是**副本**
（迁移文件副本 / 注册表副本 / `_guard.py` 副本 / 模型目录副本）。

## 本文件覆盖的守卫（批 1 的新守卫）

| 守卫 | 判据出处 | 变异方式 |
|---|---|---|
| 词表审计 C1（裸串词表棘轮） | `scripts/check_vocab_consistency.py` | tmp 模型目录塞一个**未登记**的裸串 |
| 词表审计 C2/C3/C4（键 == 值） | 同上 | tmp 注册表把键写成**蛇形**（不是类名） |
| 词表审计 C2「审计失效」 | 同上 | tmp 路径**不存在** ⇒ 必须报「失效」而不是空过 |
| 迁移取值来自枚举（p10_017） | `tests/alembic/test_p10_017_stream_source_vocab_rename.py` | 副本里**硬编码** IN 列表 |
| 迁移取值来自枚举（p10_018） | `tests/alembic/test_p8_011_streams_vocab.py` | 副本里**直接硬编码** / **借变量**硬编码 |
| 守卫码统一（默认分支） | `tests/api/v1/test_guard_code_unification.py` | `_guard.py` 副本把码改回 `HTTP_404` |
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import uuid
from unittest.mock import AsyncMock

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = REPO_ROOT / "pcs-backend"

#: 批 1 的两条相关迁移（head 链上）。
P10_017 = BACKEND / "alembic" / "versions" / "p10_017_stream_source_vocab_rename.py"
P10_018 = BACKEND / "alembic" / "versions" / "p10_018_streams_source_check_from_enum.py"
P10_019 = BACKEND / "alembic" / "versions" / "p10_019_stream_state_points_source_vocab.py"


# ---------------------------------------------------------------------------
# 词表审计脚本（C1 / C2 / C3 / C4）
# ---------------------------------------------------------------------------


def _load_vocab_audit():
    """加载 `scripts/check_vocab_consistency.py`（纯 AST ⇒ 无副作用）。"""
    path = REPO_ROOT / "scripts" / "check_vocab_consistency.py"
    spec = importlib.util.spec_from_file_location("check_vocab_consistency_probe", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def vocab_audit():
    return _load_vocab_audit()


class TestC1BareVocabRatchet:
    """C1 · 裸串词表**不许涨**（新增未登记的裸串 ⇒ 红）。"""

    def test_正向对照_当前仓库的C1是干净的(self, vocab_audit):
        """⚠️ 没有这一条 ⇒ 后面「能抓住」全是空话（可能比的是空集）。"""
        assert vocab_audit.check_c1() == []

    def test_变异_新增一个未登记的裸串_C1必须报红(
        self, vocab_audit, tmp_path, monkeypatch,
    ):
        """把「模型目录」换成一个 tmp 副本 ⇒ 塞一个未登记的裸串。"""
        app = tmp_path / "pcs-backend" / "app" / "models"
        app.mkdir(parents=True)
        (app / "probe_model.py").write_text(
            "from sqlalchemy import Column, String\n"
            "\n"
            "\n"
            "class Probe:\n"
            "    __tablename__ = 'probe'\n"
            "    kind = Column(String, default='ZZ_UNREGISTERED_VOCAB')\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(vocab_audit, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(vocab_audit, "APP", tmp_path / "pcs-backend" / "app")
        problems = vocab_audit.check_c1()
        assert any("ZZ_UNREGISTERED_VOCAB" in p for p in problems), (
            f"C1 没抓住未登记的裸串：{problems}"
        )


class TestRegistryKeyShape:
    """C2 / C3 / C4 · 注册表**键**必须与**值**逐字同形。"""

    @staticmethod
    def _registry_file(tmp_path: pathlib.Path, name: str, body: str) -> pathlib.Path:
        p = tmp_path / name
        p.write_text(body, encoding="utf-8")
        return p

    def test_正向对照_当前仓库的C2到C4是干净的(self, vocab_audit):
        assert vocab_audit.check_c2() == []
        assert vocab_audit.check_c3() == []
        assert vocab_audit.check_c4() == []

    def test_变异_C2的键写成蛇形_必须报红(self, vocab_audit, tmp_path):
        path = self._registry_file(
            tmp_path,
            "calc_lineage.py",
            "RECORD_TYPE_REGISTRY: dict[str, type] = {\n"
            "    'cv_result': CvResult,\n"
            "}\n",
        )
        problems = vocab_audit._check_registry_keys(
            "C2 RECORD_TYPE_REGISTRY",
            path,
            "RECORD_TYPE_REGISTRY",
            value_form="name",
        )
        assert any("cv_result" in p for p in problems), f"C2 没抓住蛇形键：{problems}"

    def test_正向对照_C2键与类名逐字同形_不报(self, vocab_audit, tmp_path):
        path = self._registry_file(
            tmp_path,
            "calc_lineage.py",
            "RECORD_TYPE_REGISTRY: dict[str, type] = {\n"
            "    'CvResult': CvResult,\n"
            "}\n",
        )
        assert vocab_audit._check_registry_keys(
            "C2 RECORD_TYPE_REGISTRY",
            path,
            "RECORD_TYPE_REGISTRY",
            value_form="name",
        ) == []

    def test_变异_C4的值引用的注册表键与本键不同_必须报红(self, vocab_audit, tmp_path):
        path = self._registry_file(
            tmp_path,
            "edit_guard.py",
            "TABLE_CAPABILITIES = {\n"
            "    'cv_result': TableCapability(model=RECORD_TYPE_REGISTRY['CvResult']),\n"
            "}\n",
        )
        problems = vocab_audit._check_registry_keys(
            "C4 TABLE_CAPABILITIES",
            path,
            "TABLE_CAPABILITIES",
            value_form="registry",
        )
        assert any("cv_result" in p for p in problems), f"C4 没抓住不同形的键：{problems}"

    def test_变异_注册表文件不存在_必须报审计失效而不是空过(self, vocab_audit, tmp_path):
        """⚠️ **假绿的头号来源**：文件改名 / 挪走 ⇒ 审计「找不到」⇒ 空过。"""
        missing = tmp_path / "does_not_exist.py"
        problems = vocab_audit._check_registry_keys(
            "C2 RECORD_TYPE_REGISTRY",
            missing,
            "RECORD_TYPE_REGISTRY",
            value_form="name",
        )
        assert problems, "注册表文件不存在时 C2 必须报「审计失效」"
        assert any("失效" in p for p in problems), f"报的不是「失效」：{problems}"


# ---------------------------------------------------------------------------
# 迁移「取值来自枚举」（p10_017 / p10_018）
# ---------------------------------------------------------------------------


class TestMigrationEnumBacked:
    def test_正向对照_p10_017与p10_018的取值都来自枚举(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            enum_source_problems,
        )
        from tests.alembic.test_p8_011_streams_vocab import enum_backed_check_problems

        assert enum_source_problems(P10_017.read_text(encoding="utf-8")) == []
        assert enum_backed_check_problems(P10_018.read_text(encoding="utf-8")) == []

    def test_变异_p10_017副本硬编码IN列表_必须报红(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            enum_source_problems,
        )

        text = P10_017.read_text(encoding="utf-8")
        broken = text.replace(
            "values = _in_list(_enum_values())",
            "values = \"'MANUAL', 'LAB', 'CALCULATED'\"",
            1,
        )
        assert broken != text, "p10_017 的形状变了 ⇒ 本用例失去意义"
        assert enum_source_problems(broken), "p10_017 副本硬编码取值却没被抓住"

    def test_变异_p10_018副本直接硬编码IN列表_必须报红(self):
        from tests.alembic.test_p8_011_streams_vocab import enum_backed_check_problems

        text = P10_018.read_text(encoding="utf-8")
        broken = text.replace(
            "CHECK (source IN ({values}));",
            "CHECK (source IN ('MANUAL','SIM_IMPORT','EXCEL','LAB'));",
            1,
        )
        assert broken != text, "p10_018 的形状变了 ⇒ 本用例失去意义"
        problems = enum_backed_check_problems(broken)
        assert problems, "p10_018 副本硬编码取值却没被抓住"

    def test_变异_p10_018副本借变量硬编码_也必须报红(self):
        """⚠️ **借变量**的那扇门（只查 `IN ('...')` 字面量是抓不到的）。"""
        from tests.alembic.test_p8_011_streams_vocab import enum_backed_check_problems

        text = P10_018.read_text(encoding="utf-8")
        broken = text.replace(
            "values = _in_list(_enum_values())",
            "values = \"'MANUAL','SIM_IMPORT','EXCEL','LAB'\"",
            1,
        )
        assert broken != text, "p10_018 的形状变了 ⇒ 本用例失去意义"
        problems = enum_backed_check_problems(broken)
        assert problems, "p10_018 副本借变量硬编码却没被抓住"


class TestConstraintLookupIsSchemaScoped:
    """「查 `pg_constraint` 必须限定 schema」—— 2026-12-13 引擎级验证时发现的真缺陷。

    ⚠️ 只按 `conname` 查 ⇒ 库里**别的 schema** 有同名列
    ⇒ ⇒ ⇒ 本 schema 的约束**被静默跳过** ⇒ ⇒ ⇒ 安全网根本没装。
    """

    def test_正向对照_p10_017与p10_018的约束查询都限定了schema(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            constraint_lookup_problems,
        )

        assert constraint_lookup_problems(P10_017.read_text(encoding="utf-8")) == []
        assert constraint_lookup_problems(P10_018.read_text(encoding="utf-8")) == []

    def test_变异_p10_017副本去掉schema限定_必须报红(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            constraint_lookup_problems,
        )

        text = P10_017.read_text(encoding="utf-8")
        broken = text.replace(
            "                  AND conrelid = to_regclass('{_TABLE}')\n",
            "",
            1,
        )
        assert broken != text, "p10_017 的形状变了 ⇒ 本用例失去意义"
        assert constraint_lookup_problems(broken), "去掉 schema 限定却没被抓住"

    def test_变异_p10_018副本去掉schema限定_必须报红(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            constraint_lookup_problems,
        )

        text = P10_018.read_text(encoding="utf-8")
        broken = text.replace(
            "                  AND conrelid = to_regclass('{_TABLE}')\n",
            "",
            1,
        )
        assert broken != text, "p10_018 的形状变了 ⇒ 本用例失去意义"
        assert constraint_lookup_problems(broken), "去掉 schema 限定却没被抓住"

    def test_正向对照_p10_019的约束查询也限定了schema(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            constraint_lookup_problems,
        )

        assert constraint_lookup_problems(P10_019.read_text(encoding="utf-8")) == []

    def test_变异_p10_019副本去掉schema限定_必须报红(self):
        from tests.alembic.test_p10_017_stream_source_vocab_rename import (
            constraint_lookup_problems,
        )

        text = P10_019.read_text(encoding="utf-8")
        broken = text.replace(
            "                  AND conrelid = to_regclass('{_TABLE}')\n",
            "",
            1,
        )
        assert broken != text, "p10_019 的形状变了 ⇒ 本用例失去意义"
        assert constraint_lookup_problems(broken), "去掉 schema 限定却没被抓住"


# ---------------------------------------------------------------------------
# 守卫码统一（默认分支的码 == `PROJECT_NOT_FOUND`）
# ---------------------------------------------------------------------------


def _load_guard_mutant(tmp_path: pathlib.Path, old: str, new: str):
    """把 `app/api/v1/_guard.py` **复制**到 tmp 并改坏 ⇒ 加载成独立模块。

    ⚠️ **零生产源码改动** ⇒ 生产文件一个字节都不动。
    """
    src = (BACKEND / "app" / "api" / "v1" / "_guard.py").read_text(encoding="utf-8")
    assert old in src, f"变异目标不存在（守卫形状变了）：{old!r}"
    path = tmp_path / "_guard_mutant.py"
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("_guard_mutant_probe", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestGuardCodeUnification:
    async def test_正向对照_默认分支的码是PROJECT_NOT_FOUND(self, db_session):
        from app.api.v1._guard import check_project_access_or_404
        from app.services.exceptions import PcsError

        # 随机 user_id + 随机 project_id ⇒ 天然「无权」⇒ 不必 mock
        with pytest.raises(PcsError) as exc:
            await check_project_access_or_404(
                db_session, user_id=uuid.uuid4(), project_id=uuid.uuid4(),
            )
        assert exc.value.code == "PROJECT_NOT_FOUND"

    async def test_变异_默认分支的码改回HTTP_404_生产守卫会红(
        self, db_session, tmp_path, monkeypatch,
    ):
        from app.services.exceptions import PcsError
        from app.services.user_project_service import UserProjectService

        mod = _load_guard_mutant(
            tmp_path,
            'code="PROJECT_NOT_FOUND",\n            message=f"Project not found: {project_id}",',
            'code="HTTP_404",\n            message=f"Project not found: {project_id}",',
        )
        monkeypatch.setattr(
            UserProjectService,
            "check_user_project_access",
            AsyncMock(return_value=False),
        )
        with pytest.raises(PcsError) as exc:
            await mod.check_project_access_or_404(
                db_session, user_id=uuid.uuid4(), project_id=uuid.uuid4(),
            )
        # 变异确实生效（码真的变了）：
        assert exc.value.code == "HTTP_404"
        # ⇒ ⇒ ⇒ 生产守卫的断言（`tests/api/v1/test_guard_code_unification.py`）会红：
        with pytest.raises(AssertionError):
            assert exc.value.code == "PROJECT_NOT_FOUND"
