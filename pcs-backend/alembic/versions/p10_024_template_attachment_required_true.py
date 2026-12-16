"""p10_024：`customer_approval.attachment_required` 归一为 `true`（TODO-315）。

## 为什么（TODO-315 · 裁决：**显式拒绝 False**）

`projects.customer_approval_attachment_required` 这一列**有写无读**：
`project_template_service.apply` 把模板配置里的值抄进列
（`project_template_service.py:332`）⇒ ⇒ ⇒ 而代录闸**只读 `proxy_allowed`**
（`app/services/deliverable/proxy.py:111` 的注释就写着「`attachment_required`
**不接线**」）⇒ ⇒ ⇒ 那是一个**说谎的开关**：写 `false` 的人以为「附件可以不交」，
实际行为**完全一样**。

⇒ ⇒ ⇒ 裁决：**不删列**（删列 = 迁移 + 契约变更 + 存量语义全丢），
**也不接线**（「附件可选」= 新功能 = 新批次）⇒ ⇒ ⇒ 而是**显式拒绝 `false`**：
`ProjectTemplateService.validate_config` 遇到 `attachment_required=false`
⇒ **422 `TEMPLATE_CONFIG_INVALID`** ⇒ ⇒ ⇒ 那个开关从「写了没人读」变成
「**只有 `True` 被接受**」⇒ ⇒ ⇒ 不再说谎。

⚠️ **零契约变更**：OpenAPI 的 schema **没变**（列还在、类型没变、默认值仍是
`True`）⇒ ⇒ ⇒ 只是**取值域被收窄**（`false` 现在非法）⇒ ⇒ ⇒ 前端契约零变化。

## 本迁移做三件事（**纯数据订正**，不改任何列）

1. `project_templates.default_config_json` ⇒
   `customer_approval.attachment_required` 为 `false` 的 ⇒ 改成 `true`
   ⇒ ⇒ ⇒ 否则**这些模板再也加载不了**（`load()` 会 422 ⇒ 治理页整页 422）。
2. `config_assets.content_json`（`asset_subtype='PROJECT_TEMPLATE'` 的**镜像**）
   ⇒ 同样改成 `true` ⇒ ⇒ ⇒ 否则镜像与模板**说法不一致**。
3. `projects.customer_approval_attachment_required` 为 `false` 的 ⇒ 改成 `true`
   ⇒ ⇒ ⇒ 那些项目是**从非法模板抄来的** ⇒ ⇒ ⇒ 留着就与新规则矛盾。
   ⚠️ **`NULL` 不动**（= 从未配置 ⇒ 沿用既有 fail-open 语义）。

## 幂等

`UPDATE … WHERE …->>'attachment_required' = 'false'` ⇒ ⇒ ⇒ 第二次跑**零行命中**
⇒ ⇒ ⇒ 幂等。

## Revision

`revision = p10_024`，`down_revision = p10_023`（当前 head）。
"""

from __future__ import annotations

from alembic import op

revision = "p10_024"
down_revision = "p10_023"
branch_labels = None
depends_on = None

_TEMPLATE = "project_templates"
_ASSET = "config_assets"
_PROJECT = "projects"


def upgrade() -> None:
    """把三处的 `attachment_required=false` 归一为 `true`（幂等）。"""
    # ---- ① 模板配置 --------------------------------------------------
    op.execute(
        f"""
        UPDATE {_TEMPLATE}
           SET default_config_json = jsonb_set(
                   default_config_json,
                   '{{customer_approval,attachment_required}}',
                   'true'::jsonb,
                   true)
         WHERE default_config_json ? 'customer_approval'
           AND default_config_json->'customer_approval'->>'attachment_required' = 'false'
        """
    )
    # ---- ② 模板资产的镜像内容 ----------------------------------------
    op.execute(
        f"""
        UPDATE {_ASSET}
           SET content_json = jsonb_set(
                   content_json,
                   '{{customer_approval,attachment_required}}',
                   'true'::jsonb,
                   true)
         WHERE asset_subtype = 'PROJECT_TEMPLATE'
           AND content_json ? 'customer_approval'
           AND content_json->'customer_approval'->>'attachment_required' = 'false'
        """
    )
    # ---- ③ 项目列（从非法模板抄来的 false） ----------------------------
    # ⚠️ **`NULL` 不动**（= 从未配置 ⇒ 既有 fail-open 语义不变）
    op.execute(
        f"UPDATE {_PROJECT} SET customer_approval_attachment_required = true "
        f"WHERE customer_approval_attachment_required IS FALSE"
    )


def downgrade() -> None:
    """**数据回不来**（哪些行原本是 `false` 已无从分辨）⇒ ⇒ ⇒ 不编造。

    ⚠️ 与 `p10_012` 同一纪律：**降级后 `false` 变成非法值**
    ⇒ ⇒ ⇒ 回滚到本迁移之前 ⇒ ⇒ ⇒ `validate_config` 会拒那些模板
    ⇒ ⇒ ⇒ 这是**回滚的固有代价**（老代码允许 `false` ⇒ 恰恰是本批要消灭的东西）。
    """
    return None
