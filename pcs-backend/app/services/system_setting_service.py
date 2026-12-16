"""系统参数读写（§7.20.1 · T4）。

⚠️ **原子性**（委员会硬约束 1）：批量保存是**一次事务** ⇒ 任一键失败 ⇒
**全部不落** ⇒ 不留「半改」状态。实现上：先校验全部键存在，再一次性写。

⚠️ **已知限制（P2-3）**：系统参数**只能改已有键的值，不能新增键**。新增键需要
改代码（`DEFAULT_SETTINGS` 清单）+ 重启。理由：允许管理员新增键会导致
键名拼写错误污染表 —— **键的集合由开发者控制，值由管理员控制**。
（同一条限制写进 SPEC §7.20.1。）

⚠️ `updated_at` 是 `onupdate=func.now()` —— **服务端**表达式 ⇒ flush 之后 ORM
上的值是旧的（甚至过期）⇒ 端点层负责 refresh 读回（见 `api/v1/system_settings.py`）。
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction
from app.core.errors import PcsError
from app.models.system import SystemSetting

#: 默认参数清单 —— **键的集合由开发者控制**（见模块 docstring 的 P2-3）。
#: `stream.batch_submit_limit` 的消费者是
#: `stream_batch_service._batch_limit`（P9B-3b 批量提交校对）——
#: 它在本批**之前**就提前 seed 了（seed 幂等 ⇒ 多一个键零成本），
#: 且前端页面**能编辑它**（否则管理员看到「有配置但改不了」会困惑）。
DEFAULT_SETTINGS: list[dict[str, Any]] = [
    {"key": "session.timeout_minutes", "value": 30, "description": "会话超时（分钟）"},
    {"key": "notification.retention_days", "value": 30, "description": "已读通知保留天数"},
    {"key": "edit_lock.ttl_minutes", "value": 30, "description": "编辑锁有效期（分钟）"},
    {"key": "edit_lock.renew_enabled", "value": True, "description": "编辑锁自动续期"},
    {"key": "record.self_check_allowed", "value": False, "description": "是否允许设计兼任校核"},
    {"key": "equip_list.auto_sync_enabled", "value": True, "description": "CHECKED 触发设备表同步"},
    {
        "key": "stream.batch_submit_limit",
        "value": 100,
        "description": "物流批量提交上限（P9B-3b 用）",
    },
    # === P10-A · AI 预留（SPEC §4.1.3）===
    #
    # ⚠️ **AI 的开关只有这一个**（`ai_enabled`）—— env 侧**故意不设**
    #    `AI_ENABLED`（偏离登记 D13）：两个开关只能 AND ⇒ 管理员在页面上
    #    翻了却没生效 ⇒ 「改了配置没用」是最难查的一类问题。
    #    ⇒ **单一真相源 = `system_settings.ai_enabled`**。
    #
    # ⚠️ 这 6 个键**不需要**改前端 —— 参数页显示**全部**键
    #    （`tests/services/test_ai_settings.py` 钉住这条）。
    {
        "key": "ai_enabled",
        "value": False,
        "description": "AI 功能全局开关（P10 预留，默认关）",
    },
    {
        "key": "ai_model_version",
        "value": None,
        "description": "AI 模型版本标识（P10 预留）",
    },
    {
        "key": "ai_endpoint",
        "value": None,
        "description": "AI 内网服务端点（P10 预留；为空则用 env 的 AI_ENDPOINT）",
    },
    {
        "key": "ai_timeout",
        "value": 30,
        "description": "AI 推理超时秒数（P10 预留）",
    },
    {
        "key": "ai_max_tokens",
        "value": 4096,
        "description": "AI 单次最大 token 数（P10 预留）",
    },
    {
        "key": "ai_temperature",
        "value": 0.1,
        "description": "AI 采样温度（P10 预留）",
    },
]


async def seed_defaults(db: AsyncSession) -> list[str]:
    """幂等：缺失则写入，存在则跳过（**不覆盖**管理员改过的值）。

    Returns:
        本次**新增**的键（空列表 = 已是最新状态）。

    ⚠️ 自己 commit —— 启动钩子的 session 用完即关，不提交等于回滚。
    """
    existing = set(
        (await db.execute(select(SystemSetting.setting_key))).scalars().all()
    )
    created: list[str] = []
    for item in DEFAULT_SETTINGS:
        if item["key"] in existing:
            continue
        db.add(
            SystemSetting(
                setting_key=item["key"],
                setting_value_json=item["value"],
                description=item["description"],
            )
        )
        created.append(item["key"])
    if created:
        await db.commit()
    return created


async def list_all(db: AsyncSession) -> list[SystemSetting]:
    """列出全部系统参数（按键排序，页面上顺序稳定）。"""
    rows = (
        await db.execute(select(SystemSetting).order_by(SystemSetting.setting_key))
    ).scalars()
    return list(rows)


async def get_setting_value(
    db: AsyncSession, key: str, *, default: Any = None
) -> Any:
    """读一个系统参数的值；**键不存在** ⇒ 返回 `default`。

    ⚠️ 只读**值列**（不加载整行）⇒ 不会把实体塞进 session 的 identity map。
    ⚠️ 值是 JSONB ⇒ 可能是任意 JSON（数字 / 布尔 / 对象）⇒ 调用方负责收窄。
    """
    value = (
        await db.execute(
            select(SystemSetting.setting_value_json).where(
                SystemSetting.setting_key == key
            )
        )
    ).scalar_one_or_none()
    return default if value is None else value


async def get_setting_entry(db: AsyncSession, key: str) -> tuple[bool, Any]:
    """读一个系统参数 ⇒ 返回 **`(行是否存在, 值)`**。

    ## 为什么需要它（`get_setting_value` 不够用）

    `get_setting_value` 把「**键不存在**」与「**显式存了 JSON null**」**合并**
    成同一个返回值（都是 `None`）⇒ ⇒ ⇒ 调用方分不清：

    | 情形 | 语义 | 期望 |
    |---|---|---|
    | 键**不存在** | 没人配过 ⇒ 走默认 | 默认（启用）|
    | 键**存在**且值为 **null** | 管理员**显式**关掉 | 关闭 |

    ⇒ ⇒ ⇒ 两条路径必须**分开读**（裁决 R3）⇒ ⇒ ⇒ 本函数是**新增**读法，
    **不改** `get_setting_value` 的既有语义（其它调用方靠它拿默认值）。

    ⚠️ 行存在但值是 JSON `null` ⇒ SQL 侧取回 Python `None` ⇒ ⇒ ⇒ 靠
    **「有没有这一行」**区分 ⇒ ⇒ ⇒ 不能靠值本身。
    """
    row = (
        await db.execute(
            select(SystemSetting.setting_key, SystemSetting.setting_value_json).where(
                SystemSetting.setting_key == key
            )
        )
    ).one_or_none()
    if row is None:
        return False, None
    return True, row[1]


async def update_batch(
    db: AsyncSession,
    values: dict[str, Any],
    *,
    actor_user_id: uuid.UUID | None,
) -> list[SystemSetting]:
    """批量改值 —— **全改或全不改**。

    步骤：
    1. 一次 SELECT 取全部目标行；
    2. **缺任何一个键 ⇒ 抛 404**（**在任何写入之前** ⇒ 天然原子）；
    3. 全部命中 ⇒ 逐个赋值 + 一次 flush + **一条**审计。

    Raises:
        PcsError: 404 —— 键不存在。
    """
    keys = list(values.keys())
    if not keys:
        return []

    rows = (
        await db.execute(select(SystemSetting).where(SystemSetting.setting_key.in_(keys)))
    ).scalars()
    found = {row.setting_key: row for row in rows}
    missing = [k for k in keys if k not in found]
    if missing:
        raise PcsError(
            code="SYSTEM_SETTING_NOT_FOUND",
            message=f"系统参数不存在：{', '.join(missing)}",
            status=404,
            detail={"missing": missing},
        )

    before = {k: found[k].setting_value_json for k in keys}
    for key in keys:
        found[key].setting_value_json = values[key]
    await db.flush()

    from app.services.audit_service import AuditService

    await AuditService(db).write(
        action=AuditAction.SYSTEM_SETTINGS_UPDATED,
        resource_type="SYSTEM_SETTINGS",
        resource_id=None,
        user_id=actor_user_id,
        detail={"keys": keys, "before": before},
    )
    return [found[k] for k in keys]
