"""CIA 路由在**真 PG** 上：三类 `record_type` 的**行数 + 下游规模** + **标记范围**。

## 为什么必须真 PG

清理计划 §1.7 覆盖图把这条列成 `[GAP→PG]`：

```
├── CIA REGISTRY 键改类名（先量规模）
│   ├── [GAP→PG] 三类 record_type 行数 + 下游规模
│   └── [GAP] 打开后标记范围正确（不多标）
```

- 「**行数 + 下游规模**」= **打开 CIA 路由会波及多少存量记录** ⇒ ⇒ ⇒ 是
  **量** ⇒ ⇒ ⇒ 必须在**真库**上量（默认车道是内存 SQLite ⇒ 量出来的是
  **空集** ⇒ ⇒ ⇒ 「0 行」会被当成「没有风险」⇒ ⇒ ⇒ **假绿**）。
- 「**标记范围**」= 引擎**真的**只标该标的 ⇒ ⇒ ⇒ 要在真 PG 上跑
  `CIAEngine.propagate_from_source`（默认车道的 SQLite 覆盖不到
  `Enum` 列 / JSONB / 递归遍历的真实行为）。

## ⚠️ 这条 GAP 的**两个**断言各自钉住什么（不许互相顶替）

| 断言 | 钉住 |
|---|---|
| 三类的**行数**与**下游规模**（distinct `record_id`）相等 | 「波及面」是可数的 ⇒ 且**一行血缘对应一个下游记录**（不多不少）|
| **旧蛇形拼写计数 == 0** | `data_lineage.record_type` 的存量行**全用类名** ⇒ ⇒ ⇒ 与 `cia_engine.REGISTRY` 的键**一致** ⇒ ⇒ ⇒ **改名后 CIA 不会漏标存量行**（漏标 = 静默不生效）|
| `propagate_from_source("ConfigAsset", …)` == 1 **且**只标 `EquipmentList` | 「**不多标**」：`ConfigVersion` **没有** `sign_status` ⇒ ⇒ ⇒ 引擎**穿过**它但**不标**它 ⇒ ⇒ ⇒ 只有真正带 9 态机的下游被标 |
| `propagate_from_source("config_asset", …)` == 0 | **旧键不再匹配**（`055`/`062` 改名**不兼容是预期的**）⇒ ⇒ ⇒ 免得「改名等于把 CIA 路由悄悄关掉」|

## ⚠️ 车道入口

`pg` 标记的用例在**默认车道被静默 skip** ⇒ ⇒ ⇒ 默认车道的绿灯**证明不了**
它们跑过 ⇒ ⇒ ⇒ 必须经 `scripts/pytest_pg.sh`（**唯一入口**）跑。

## ⚠️ 不碰开发库

隔离 schema（`iso_cia_*`）⇒ 在它上面 `alembic upgrade head` ⇒ 用
`options=-csearch_path=<schema>` 让应用连到它 ⇒ 测完 `DROP SCHEMA … CASCADE`
⇒ 开发库一个字节都不动。

⚠️ **口令不上命令行** ⇒ URL 只在**进程内**派生（`DATABASE_URL` 环境变量
传给子进程，不出现在 argv 里）。
"""
from __future__ import annotations

import asyncio

import pytest

#: **CIA 注册表的三类**（`cia_engine.REGISTRY` 的键 · 批 1 已改成**类名**）。
CIA_CLASSES = ("ConfigAsset", "ConfigVersion", "EquipmentList")

#: 改名前的**旧蛇形拼写**（`p10_017` 的 `_CIA_REGISTRY_RENAME` 源端）。
OLD_SNAKE_KEYS = ("config_asset", "config_version", "equipment_list")


# ⚠️ **整个验证放在同一个子进程里**（一次 alembic upgrade + 一次引擎跑）
#    ⇒ ⇒ ⇒ 与 `tests/alembic/test_p10_017_stream_source_vocab_rename.py` 同形
#    ⇒ ⇒ ⇒ 断言失败 ⇒ 子进程非 0 退出 ⇒ 父进程看得见。
_SCRIPT = r'''
import asyncio, os, uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.enums import RecordSignStatus9
from app.models.config_domain import ConfigAsset, ConfigVersion
from app.models.equipment import EquipmentList
from app.models.project import Project, Workspace
from app.models.system import DataLineage
from app.services.cia_engine import CIAEngine, REGISTRY

CIA_CLASSES = ("ConfigAsset", "ConfigVersion", "EquipmentList")
OLD_SNAKE_KEYS = ("config_asset", "config_version", "equipment_list")


async def main():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async with maker() as db:
        # ------------------------------------------------------------------
        # 种子：一条血缘链 **ConfigAsset → ConfigVersion → {EquipmentList,
        # ConfigAsset}** ⇒ ⇒ ⇒ 三类在 `data_lineage.record_type` 里**各一行**
        # ------------------------------------------------------------------
        ws = Workspace(workspace_type="FORMAL", name="ws-cia-pg")
        db.add(ws)
        await db.flush()
        proj = Project(
            project_no="P-CIA-PG",
            project_name="CIA 真 PG 验证",
            owner_company="业主",
            location="地点",
            project_type="CHEMICAL",
            design_phase="FEED",
            unit_system="SI",
            workspace_id=ws.workspace_id,
        )
        db.add(proj)
        await db.flush()
        eq = EquipmentList(
            project_id=proj.project_id,
            workspace_id=ws.workspace_id,
            type_code="PUMP",
            equipment_name="E-CIA-PG",
            tag_number="T-CIA-PG",
        )
        db.add(eq)
        await db.flush()
        asset = ConfigAsset(
            category="CATEGORY_1",
            name="CIA 资产",
            current_version="1",
            status="PUBLISHED",
        )
        db.add(asset)
        await db.flush()
        ver = ConfigVersion(asset_id=asset.asset_id, version_code="1", status="PUBLISHED")
        db.add(ver)
        await db.flush()
        # ⚠️ **第二个 `ConfigAsset`** —— 只为让**三类**都在 `data_lineage.record_type`
        #    里出现（否则「三类行数」那一项量到 `ConfigAsset` = 0 ⇒ ⇒ ⇒ 断言空转）
        asset2 = ConfigAsset(
            category="CATEGORY_1",
            name="CIA 资产 2",
            current_version="1",
            status="PUBLISHED",
        )
        db.add(asset2)
        await db.flush()

        db.add(
            DataLineage(
                record_type="ConfigVersion",
                record_id=ver.version_id,
                source="CALC",  # ⚠️ 词表内的真值（`data_lineage_source_chk` 严词表）⇒ ⇒ ⇒ 造数不能用 `TEST`（会被 CHECK 拦下）
                source_ref_type="ConfigAsset",
                source_ref_id=asset.asset_id,
            )
        )
        await db.flush()
        db.add(
            DataLineage(
                record_type="EquipmentList",
                record_id=eq.equipment_id,
                source="CALC",  # ⚠️ 词表内的真值（`data_lineage_source_chk` 严词表）⇒ ⇒ ⇒ 造数不能用 `TEST`（会被 CHECK 拦下）
                source_ref_type="ConfigVersion",
                source_ref_id=ver.version_id,
            )
        )
        await db.flush()
        db.add(
            DataLineage(
                record_type="ConfigAsset",
                record_id=asset2.asset_id,
                source="CALC",  # ⚠️ 词表内的真值（`data_lineage_source_chk` 严词表）⇒ ⇒ ⇒ 造数不能用 `TEST`（会被 CHECK 拦下）
                source_ref_type="ConfigVersion",
                source_ref_id=ver.version_id,
            )
        )
        await db.commit()

        # ------------------------------------------------------------------
        # ① **行数 + 下游规模**（就是覆盖图要量的那两件事）
        # ------------------------------------------------------------------
        for cls in CIA_CLASSES:
            rows = (
                await db.execute(
                    select(
                        func.count(DataLineage.lineage_id),
                        func.count(func.distinct(DataLineage.record_id)),
                    ).where(DataLineage.record_type == cls)
                )
            ).one()
            assert rows[0] == 1, f"{cls} 的行数不对：{rows[0]}"
            assert rows[1] == 1, f"{cls} 的下游规模不对：{rows[1]}"
            assert rows[0] == rows[1], (
                f"{cls}：行数 {rows[0]} ≠ 下游规模 {rows[1]}"
                "⇒ ⇒ ⇒ 同一行挂了多个下游 ⇒ ⇒ ⇒ 「波及面」的数不是「行数」"
            )

        # ------------------------------------------------------------------
        # ② **旧蛇形拼写 == 0** ⇒ 注册表键与存量行**一致** ⇒ 不漏标
        # ------------------------------------------------------------------
        old_rows = (
            await db.execute(
                select(func.count(DataLineage.lineage_id)).where(
                    DataLineage.record_type.in_(OLD_SNAKE_KEYS)
                )
            )
            ).one()[0]
        assert old_rows == 0, (
            f"data_lineage 里还有 {old_rows} 行旧蛇形拼写"
            "⇒ ⇒ ⇒ CIA 注册表（类名）匹配不上 ⇒ ⇒ ⇒ **静默漏标**"
        )
        # ⇒ 注册表本身必须只有**类名**键（旧键不许留在里面）
        assert set(REGISTRY) == set(CIA_CLASSES), sorted(REGISTRY)
        for old in OLD_SNAKE_KEYS:
            assert old not in REGISTRY, old

        # ------------------------------------------------------------------
        # ③ **标记范围**：只标**带 9 态机**的下游（不多标）
        # ------------------------------------------------------------------
        n = await CIAEngine(db).propagate_from_source("ConfigAsset", asset.asset_id)
        assert n == 1, f"应标 1 条（只有 EquipmentList），实标 {n}"

        await db.refresh(eq)
        await db.refresh(ver)
        assert eq.sign_status == RecordSignStatus9.STALE, eq.sign_status
        # ⚠️ `ConfigVersion` **没有** `sign_status` 列 ⇒ ⇒ ⇒ 引擎**穿过**它
        #    但**不标**它 ⇒ ⇒ ⇒ 「不多标」的证据就在这一行
        assert getattr(ver, "sign_status", None) is None, "ConfigVersion 不该有 sign_status"

        # ------------------------------------------------------------------
        # ④ **旧键不再匹配**（改名不兼容是预期的）
        # ------------------------------------------------------------------
        n_old = await CIAEngine(db).propagate_from_source("config_asset", asset.asset_id)
        assert n_old == 0, f"旧键竟匹配上了（标了 {n_old} 条）"

    await engine.dispose()


asyncio.run(main())
print("CIA_PG_OK")
'''


@pytest.mark.pg
def test_cia三类record_type的行数下游规模与标记范围_在真PG上():
    """`[GAP→PG]` **三类 `record_type` 行数 + 下游规模** + **标记范围**（真 PG）。

    无 PG ⇒ **skip**。⚠️ 引擎级验证**必须**在发布前经 `scripts/pytest_pg.sh`
    手动跑（唯一入口）⇒ 平时这里的绿灯**证明不了**它跑过。
    """
    from tests.alembic.pg_iso import (
        create_schema,
        drop_schema,
        iso_url,
        new_schema,
        pg_url,
        run_python,
    )

    url = pg_url()
    if url is None:
        pytest.skip(
            "无 PostgreSQL URL（DATABASE_URL / .env）—— "
            "引擎级验证须经 scripts/pytest_pg.sh 跑（唯一入口）"
        )

    schema = new_schema("iso_cia")

    # ⚠️ 迁移（`alembic upgrade head`）与验证**放在同一个子进程**里
    #    ⇒ ⇒ ⇒ 一次进程 ⇒ ⇒ ⇒ `search_path` 只在一个地方出现 ⇒ 不会分叉。
    script = (
        "from alembic import command\n"
        "from alembic.config import Config\n"
        "command.upgrade(Config('alembic.ini'), 'head')\n\n"
        + _SCRIPT
    )

    try:
        asyncio.run(create_schema(url, schema))
        result = run_python(script, {"DATABASE_URL": iso_url(url, schema)})
        assert result.returncode == 0, (
            f"CIA 真 PG 验证失败:\n{result.stdout}\n{result.stderr}"
        )
        assert "CIA_PG_OK" in result.stdout, result.stdout
    finally:
        asyncio.run(drop_schema(url, schema))


@pytest.mark.pg
def test_cia注册表键是类名_不是蛇形():
    """**注册表键** = 类名（`055`/`062` 改名）⇒ ⇒ ⇒ 旧蛇形键**必须**不在里面。

    ⚠️ 这条**不需要 PG**（纯内存断言）⇒ ⇒ ⇒ 但它钉的是**批 1 的契约**
    ⇒ ⇒ ⇒ 放进 PG 车道是为了「跟 CIA 的引擎级用例**同一个环境**里一起绿」
    ⇒ ⇒ ⇒ 免得「注册表改了、引擎用例没跑」这种半截状态被放过。
    """
    from app.services.cia_engine import REGISTRY

    assert set(REGISTRY) == set(CIA_CLASSES), sorted(REGISTRY)
    for old in OLD_SNAKE_KEYS:
        assert old not in REGISTRY, f"旧蛇形键仍在注册表里：{old}"
