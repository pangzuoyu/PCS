"""p10_023：项目模板挂进配置治理层（`TODO-206` · 裁决实施批 E · E1/E2/E5）。

## 为什么（TODO-206 · E1 裁决）

`project_templates.status` 是一套**自己的** 3 值词表（DRAFT / PUBLISHED /
OBSOLETE）+ 一条 CHECK 约束 ⇒ ⇒ ⇒ 而公司级配置资产（`config_assets.status`）
是 **5 态**（DRAFT / PENDING / APPROVED / PUBLISHED / OBSOLETE）+ 一整套
`ConfigStateMachine`（提交 / 审批 / 发布 / 下架 + 审计）⇒ ⇒ ⇒ **两套状态机**
⇒ ⇒ ⇒ 模板**没法走治理流程**（谁建、怎么发布、怎么下架**全未定**）
⇒ ⇒ ⇒ 本批**只靠 seed 写 PUBLISHED**（`scripts/seed_project_templates.py`）。

⇒ 处置（E1）：**单一真相源 = `ConfigAsset.status`** ⇒ ⇒ ⇒
`project_templates.status` 降为**镜像列**（与 `pipe_classes.status` 同款先例：
**双写必须同事务**）⇒ ⇒ ⇒ 模板的「运营与发布流程」复用既有的
`ConfigStateMachine`（**不新造一套**）⇒ ⇒ ⇒ 审计留痕一致。

## E2：模板资产 = `CATEGORY_1` + `asset_subtype='PROJECT_TEMPLATE'`

`spec` SUP-001 的口径：CATEGORY_1 = 项目模板（**单层审批**）⇒ ⇒ ⇒
不触发 `CATEGORY_2` 的**双段签** ⇒ ⇒ ⇒ 模板审批一次即 APPROVED。

⚠️ `asset_subtype` **无 CHECK 约束** ⇒ ⇒ ⇒ 加新取值**不需要**迁移。

## 本迁移做三件事

1. **放宽 CHECK** `ck_project_templates_status`：3 值 ⇒ 5 值。
   ⚠️ 旧 3 值**全在**新 5 态里 ⇒ ⇒ ⇒ **无需改任何存量数据**。
2. **回填**存量模板（E5）：`asset_id IS NULL` 的行 ⇒ 各建 1 个
   `config_assets` + 1 个 `config_versions` + 回填 `project_templates.asset_id`。
   ⚠️ **存量行数在两个库里不同**（`pcs` 2 行 · `pcs_test` 0 行）⇒ ⇒ ⇒
   ⇒ ⇒ ⇒ 迁移必须**按行数走**（`INSERT ... SELECT`）⇒ ⇒ ⇒ 不能写死条数。
   ⚠️ **资产 / 版本的主键由 `template_id` 派生**（`md5(...)::uuid`）
   ⇒ ⇒ ⇒ **模板 ↔ 资产严格 1:1** ⇒ ⇒ ⇒ 同名同版本的两个模板
   **不会共用**一个资产（H4）⇒ ⇒ ⇒ 也不会「回填不上 ⇒ asset_id 仍为 NULL」。
3. **`down`**：把 5 态里越界的 `PENDING` / `APPROVED` **归一到 `DRAFT`**
   ⇒ ⇒ ⇒ 删**被模板引用过**的资产（连带其版本）⇒ ⇒ ⇒ 恢复 3 值 CHECK。
   ⚠️ **归一化必须在加回 CHECK 之前** ⇒ ⇒ ⇒ 否则任何「提交过但没发布」的
   模板都会让**回滚炸掉**（`ALTER TABLE ... ADD CONSTRAINT` 直接失败）。

## 幂等

`INSERT ... SELECT ... WHERE NOT EXISTS` ⇒ ⇒ ⇒ 重复执行**不重复建**
⇒ ⇒ ⇒ `check_migration_idempotency.py` 查的 create/drop index 与
create/drop table **不在**本迁移的语句形态里 ⇒ ⇒ ⇒ 本迁移**不产生违规**。

## Revision

`revision = p10_023`，`down_revision = p10_022`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_023"
down_revision = "p10_022"
branch_labels = None
depends_on = None

_TEMPLATE = "project_templates"
_ASSET = "config_assets"
_VERSION = "config_versions"

#: 新词表（= `ConfigStatus` 的 5 态）。
_NEW_STATUSES = ("DRAFT", "PENDING", "APPROVED", "PUBLISHED", "OBSOLETE")
#: 旧词表（down 时恢复）。
_OLD_STATUSES = ("DRAFT", "PUBLISHED", "OBSOLETE")


def upgrade() -> None:
    """放宽 CHECK + 回填资产（幂等）。"""
    # ---- ① CHECK 放宽 ------------------------------------------------
    op.execute(
        f"ALTER TABLE {_TEMPLATE} DROP CONSTRAINT IF EXISTS ck_project_templates_status"
    )
    values = ", ".join(f"'{s}'" for s in _NEW_STATUSES)
    op.execute(
        f"ALTER TABLE {_TEMPLATE} ADD CONSTRAINT ck_project_templates_status "
        f"CHECK (status IN ({values}))"
    )

    # ---- ② 回填：每个无资产的模板 ⇒ 1 资产 + 1 版本 -------------------
    # ⚠️ **资产 / 版本的主键是「由 template_id 派生」的**（`md5(...)::uuid`）
    # ⇒ ⇒ ⇒ **模板 ↔ 资产严格 1:1** ⇒ ⇒ ⇒ 同名模板**不会共用**一个资产
    # ⇒ ⇒ ⇒ 也不会出现「回填不上 ⇒ asset_id 仍为 NULL」。
    # ⚠️ **为什么不用 `gen_random_uuid()`** —— 那样就得靠
    # 「(name, current_version) 文本匹配」把模板和资产对上 ⇒ ⇒ ⇒
    # **同名同版本的两个模板会共用一个资产**（H4）⇒ ⇒ ⇒ 故改成派生主键。
    op.execute(
        f"""
        INSERT INTO {_ASSET}
            (asset_id, category, asset_subtype, name, current_version, status,
             content_json, created_at, updated_at)
        SELECT
            md5('pcs:tpl-asset:' || t.template_id::text)::uuid,
            'CATEGORY_1',
            'PROJECT_TEMPLATE',
            t.name,
            t.version,
            t.status,
            t.default_config_json,
            now(),
            now()
        FROM {_TEMPLATE} t
        WHERE t.asset_id IS NULL
          AND NOT EXISTS (
              SELECT 1 FROM {_ASSET} a
              WHERE a.asset_id = md5('pcs:tpl-asset:' || t.template_id::text)::uuid
          )
        """
    )
    op.execute(
        f"""
        INSERT INTO {_VERSION}
            (version_id, asset_id, version_code, content_json, status, created_at, updated_at)
        SELECT
            md5('pcs:tpl-version:' || t.template_id::text)::uuid,
            a.asset_id,
            a.current_version,
            a.content_json,
            a.status,
            now(),
            now()
        FROM {_TEMPLATE} t
        JOIN {_ASSET} a
          ON a.asset_id = md5('pcs:tpl-asset:' || t.template_id::text)::uuid
        WHERE NOT EXISTS (
              SELECT 1 FROM {_VERSION} v WHERE v.asset_id = a.asset_id
          )
        """
    )
    # ---- ③ 回填 asset_id --------------------------------------------
    op.execute(
        f"""
        UPDATE {_TEMPLATE} t
        SET asset_id = md5('pcs:tpl-asset:' || t.template_id::text)::uuid
        WHERE t.asset_id IS NULL
          AND EXISTS (
              SELECT 1 FROM {_ASSET} a
              WHERE a.asset_id = md5('pcs:tpl-asset:' || t.template_id::text)::uuid
          )
        """
    )


def downgrade() -> None:
    """删模板资产 + 恢复 3 值 CHECK。

    ⚠️ **必须先归一化越界状态**（M1）—— 5 态里的 `PENDING` / `APPROVED`
    **不在**旧 3 值里 ⇒ ⇒ ⇒ 若直接加回 3 值 CHECK ⇒ ⇒ ⇒ **ALTER 会失败**
    ⇒ ⇒ ⇒ 任何「提交过但没发布」的模板都会让**回滚炸掉**。
    ⇒ ⇒ ⇒ 归一到 `DRAFT`（**不**归一到 PUBLISHED ⇒ 保守：不凭空「发布」）。
    """
    op.execute(
        f"UPDATE {_TEMPLATE} SET status = 'DRAFT' WHERE status IN ('PENDING', 'APPROVED')"
    )
    # ⚠️ **只删「被模板引用过」的资产**（M1）—— 本迁移造的资产**一定**被引用
    #   ⇒ ⇒ ⇒ 等价于删掉本迁移的产物；但**不**误伤别的资产（哪怕它也被打了
    #   `PROJECT_TEMPLATE` 标签）⇒ ⇒ ⇒ 回滚**不越界**。
    op.execute(
        f"DELETE FROM {_VERSION} WHERE asset_id IN "
        f"(SELECT asset_id FROM {_TEMPLATE} WHERE asset_id IS NOT NULL)"
    )
    op.execute(
        f"DELETE FROM {_ASSET} WHERE asset_id IN "
        f"(SELECT asset_id FROM {_TEMPLATE} WHERE asset_id IS NOT NULL)"
    )
    op.execute(f"UPDATE {_TEMPLATE} SET asset_id = NULL WHERE asset_id IS NOT NULL")
    op.execute(
        f"ALTER TABLE {_TEMPLATE} DROP CONSTRAINT IF EXISTS ck_project_templates_status"
    )
    values = ", ".join(f"'{s}'" for s in _OLD_STATUSES)
    op.execute(
        f"ALTER TABLE {_TEMPLATE} ADD CONSTRAINT ck_project_templates_status "
        f"CHECK (status IN ({values}))"
    )
