"""Meta API 服务层 — 枚举字典 + 状态机 + 权限码 + 错误码（P4.5 V1.1）。

前端 13 组件 + SchemaForm 从这 4 端点拉配置，避免硬编码状态色 / icon /
错误码 / 权限门禁。

V1.1 改进：
- enum 字典：20 组（含 P0–P4 全部 enum 类 + UnitSystem）
- state-machine：13 StateTransition 事件 × 9 态 → 含 from/action/to/
  allowed_roles/preconditions/side_effects；从 app/services/state_machine
  派生（单一来源）
- errors：全仓 AST 扫描 PcsError 实例（约 94 条）
- permissions：7 角色 × 全 require_roles 调用点（从 app/api/v1/* 扫描）
- CSV 导出：/meta/permissions.csv

设计原则：
- 枚举从 app/core/enums.py + schemas/stream.py 派生（颜色/icon 写死映射）
- state-machine 字段从 app/services/state_machine.ALLOWED_TRANSITIONS +
  TRANSITION_ROLES + TRANSITION_AUDIT_ACTION + SNAPSHOT_TRIGGERS 派生
- errors / permissions V1.1 自动 AST 扫仓（前端可直接消费全量）
"""
from __future__ import annotations

import ast
import glob
import importlib
from typing import Any

from fastapi import status as http_status

from app.core.enums import (
    ActualDataStatus,
    CalcStatus,
    CheckResult,
    ConfigStatus,
    ConfigTransition,
    DeliverableSignStatus,
    DesignStage,
    EquipmentStatus,
    FlowPattern,
    PipeType,
    PumpOperation,
    RecordSignStatus9,
    SnapshotStatus,
    StreamDataMode,
    StreamSignStatus,
    TwoPhaseCheck,
    UnitSystem,
    WorkspaceType,
)
from app.schemas.stream import StatePointCaseType, StreamCaseType
from app.services.state_machine import (
    ALLOWED_TRANSITIONS,
    SNAPSHOT_TRIGGERS,
    TRANSITION_AUDIT_ACTION,
    TRANSITION_ROLES,
)

# ⚠️ `StreamDataMode` 的定义 2026-10-19 从这里搬到 `app/core/enums.py`。
# 原来它在这里，而 `schemas/stream.py` 用的是**裸 `str`** —— 于是
# 「meta 端点返的 enum」与「响应 schema 接受的类型」是两份互不引用的定义，
# 改一处不会带动另一处。这正是 bug-187/188/190 这一族的根：
# **同一概念有多份定义，漂移只是时间问题。**
# 现在这里是 re-export（保持 `from meta_service import StreamDataMode` 可用），
# 且有测试锁住两者是**同一个对象**。


# 状态色 + icon 与 pcs-frontend/src/styles/tokens.css + PCS-UI-SPEC §6.1 对齐
_STATE_META: dict[str, dict[str, str]] = {
    "DRAFT":              {"color": "state-draft",           "icon": "EditOutlined"},
    "IN_APPROVAL":        {"color": "state-in-approval",     "icon": "LoadingOutlined"},
    "CHECKED":            {"color": "state-checked",         "icon": "CheckCircleOutlined"},
    "CHECK_REJECTED":     {"color": "state-check-rejected",  "icon": "CloseCircleOutlined"},
    "STALE":              {"color": "state-stale",           "icon": "WarningOutlined"},
    "CHANGE_PENDING":     {"color": "state-change-pending",  "icon": "EditOutlined"},
    "CHANGED":            {"color": "state-changed",         "icon": "SwapOutlined"},
    "REVERSAL_PENDING":   {"color": "state-reversal-pending", "icon": "UndoOutlined"},
    "OBSOLETE":           {"color": "state-obsolete",        "icon": "StopOutlined"},
}

_STATE_LABEL_ZH: dict[str, str] = {
    "DRAFT": "草稿", "IN_APPROVAL": "批准中", "CHECKED": "已批准",
    "CHECK_REJECTED": "已退回", "STALE": "数据存疑", "CHANGE_PENDING": "变更中",
    "CHANGED": "已变更", "REVERSAL_PENDING": "撤销中", "OBSOLETE": "已作废",
    "PENDING": "待处理", "APPROVED": "已批准",
    "PUBLISHED": "已发布",
    "NOT_CALCULATED": "未计算", "CALCULATING": "计算中",
    "COMPLETED": "已完成", "NEED_RECALC": "需重算",
    "NOT_ENTERED": "未录入", "PENDING_CONFIRM": "待确认", "CONFIRMED": "已确认",
    "NORMAL": "正常", "STANDBY": "备用", "OFF": "停运",
    "BASIC": "基础设计", "DETAIL": "详细设计",
    "ANNULAR": "环状流", "MIST": "雾状流", "BUBBLE": "泡状流",
    "SLUG": "段塞流", "STRATIFIED": "分层流", "WAVE": "波状流",
    "CHEMICAL": "化学品", "PETROLEUM": "石油", "SOLID": "固体",
    "END_OF_RUN": "末期", "START_OF_RUN": "开车", "TURN_DOWN": "调节",
    "MIN": "最小", "MAX": "最大", "ALTERNATE": "可替",
    "FORMAL": "正式", "PERSONAL": "个人", "TEMPORARY": "临时",
    "ACTIVE": "活跃", "CONSUMED": "已消费", "ABANDONED": "已废弃",
    "PUMP_SUCTION": "泵吸入管", "PUMP_DISCHARGE": "泵排出管",
    "SELF_FLOW": "自流", "HEATING_STEAM": "蒸汽伴热", "TWO_PHASE": "两相流",
    "PASS": "合格", "FAIL": "不合格", "WARNING": "警告",
}


#: **单位制**的显示名（TODO-213 · P10-K 验收唯一未达成项）。
#:
#: ⚠️ **为什么单独一张表**：`_STATE_LABEL_ZH` 是「**状态**标签」表
#: ⇒ ⇒ ⇒ 而 `SI` / `US` **不是状态** ⇒ ⇒ ⇒ ⇒ ⇒ 混进去 ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ 「状态标签表」就不再是状态表 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ 而单位制的 label 里带**这套制的单位**（kPa · ℃ · m）
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 那是**词表的一部分** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#: ⇒ ⇒ ⇒ ⇒ ⇒ 前端**手写**它 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 后端新增第三套 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 前端不会变
#: ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
_UNIT_SYSTEM_LABEL_ZH: dict[str, str] = {
    "SI": "SI（kPa · ℃ · m）",
    "US": "US（psi · ℉ · ft）",
}


def _enum_to_dict(
    enum_cls: type,
    *,
    with_meta: bool = True,
    labels: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """把 enum 类转成 [{value, label, color?, icon?, order?}, ...] 列表。

    ⚠️ `labels` 用来给**非状态**词表单独配显示名（默认走 `_STATE_LABEL_ZH`）
    ⇒ ⇒ ⇒ ⇒ 不传 ⇒ ⇒ ⇒ 就是状态表那套。
    """
    label_map = _STATE_LABEL_ZH if labels is None else labels
    out: list[dict[str, Any]] = []
    for order, member in enumerate(enum_cls.__members__.values(), start=1):
        value = member.value
        item: dict[str, Any] = {
            "value": value,
            "label": label_map.get(value, value),
            "order": order,
        }
        if with_meta and value in _STATE_META:
            item["color"] = _STATE_META[value]["color"]
            item["icon"] = _STATE_META[value]["icon"]
        out.append(item)
    return out


def get_enums() -> dict[str, list[dict[str, Any]]]:
    """20 组枚举字典（含 RecordSignStatus 9 态全集 + StreamDataMode +
    StreamCaseType/StatePointCaseType + P2 配置资产 + SUP-008 管道/泵 +
    **UnitSystem**（单位制 · TODO-213））。"""
    return {
        "RecordSignStatus":     _enum_to_dict(RecordSignStatus9),
        "StreamSignStatus":     _enum_to_dict(StreamSignStatus),
        "DeliverableSignStatus": _enum_to_dict(DeliverableSignStatus, with_meta=False),
        "WorkspaceType":        _enum_to_dict(WorkspaceType, with_meta=False),
        "EquipmentStatus":      _enum_to_dict(EquipmentStatus, with_meta=False),
        "CalcStatus":           _enum_to_dict(CalcStatus, with_meta=False),
        "ActualDataStatus":     _enum_to_dict(ActualDataStatus, with_meta=False),
        "SnapshotStatus":       _enum_to_dict(SnapshotStatus, with_meta=False),
        "ConfigStatus":         _enum_to_dict(ConfigStatus, with_meta=False),
        "ConfigTransition":     _enum_to_dict(ConfigTransition, with_meta=False),
        "PipeType":             _enum_to_dict(PipeType, with_meta=False),
        "CheckResult":          _enum_to_dict(CheckResult, with_meta=False),
        "PumpOperation":        _enum_to_dict(PumpOperation, with_meta=False),
        "DesignStage":          _enum_to_dict(DesignStage, with_meta=False),
        "FlowPattern":          _enum_to_dict(FlowPattern, with_meta=False),
        "TwoPhaseCheck":        _enum_to_dict(TwoPhaseCheck, with_meta=False),
        "StreamDataMode":       _enum_to_dict(StreamDataMode, with_meta=False),
        "StreamCaseType":       _enum_to_dict(StreamCaseType, with_meta=False),
        "StatePointCaseType":   _enum_to_dict(StatePointCaseType, with_meta=False),
        "UnitSystem":           _enum_to_dict(
            UnitSystem, with_meta=False, labels=_UNIT_SYSTEM_LABEL_ZH
        ),
    }


def _preconditions_for(action: str, from_state: str) -> list[str]:
    """从 state_machine 派生 preconditions（前端禁用按钮 + tooltip）。"""
    pre: list[str] = []
    if action == "MARK_STALE":
        pre.append("源快照哈希与下游比对不一致")
    if action == "INITIATE_CHANGE":
        pre.append(f"当前 {from_state} 且绑定 ConfigAsset/ConfigVersion")
    if action == "REQUEST_REVERSAL":
        pre.append("CHANGED 状态且未被交付物绑定")
    if action in ("APPROVE_REVERSAL", "REJECT_REVERSAL"):
        pre.append("存在 ACTIVE 快照")
    if action == "OBSOLETE":
        pre.append("无下游引用（计算结果/状态点）")
    return pre


def _side_effects_for(action: str) -> list[str]:
    """从 state_machine 派生 side_effects（前端告知用户后果）。"""
    eff: list[str] = []
    if action in SNAPSHOT_TRIGGERS:
        eff.append("CREATE record_change_snapshot")
    if action in ("PASS_CHECK", "REJECT_CHECK"):
        eff.append("WRITE audit_log")
    if action == "OBSOLETE":
        eff.append("WRITE audit_log + 阻断下游引用")
    if action in TRANSITION_AUDIT_ACTION:
        eff.append(f"AUDIT {TRANSITION_AUDIT_ACTION[action].name}")
    return eff


def get_state_machine() -> dict[str, Any]:
    """13 事件 × 9 态迁移表 — 从 ALLOWED_TRANSITIONS 派生，含
    from/action/to/allowed_roles/preconditions/side_effects。
    """
    transitions: list[dict[str, Any]] = []
    for (from_state, event), to_state in ALLOWED_TRANSITIONS.items():
        transitions.append({
            "from": from_state.value,
            "action": event.value,
            "to": to_state.value,
            "allowed_roles": sorted(TRANSITION_ROLES.get(event, set())),
            "preconditions": _preconditions_for(event.value, from_state.value),
            "side_effects": _side_effects_for(event.value),
        })
    return {
        "transitions": transitions,
        "allowed": {
            from_state.value: sorted(
                {e.value for (f, e), _ in ALLOWED_TRANSITIONS.items() if f == from_state}
            )
            for from_state in RecordSignStatus9
        },
    }


# 权限：AST 扫 app/api/v1/*.py 的 require_roles(user, "X", "Y", ...) 调用点
_PERMISSIONS_CACHE: list[dict[str, str]] | None = None


def _scan_permissions() -> list[dict[str, str]]:
    """AST 扫 app/api/v1/*.py 的 require_roles(user, "X", "Y", ...) 调用点。"""
    perms: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for fn in glob.glob("app/api/v1/*.py"):
        if "test_" in fn:
            continue
        with open(fn) as f:
            try:
                tree = ast.parse(f.read())
            except SyntaxError:
                continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f2 = node.func
            if not (isinstance(f2, ast.Name) and f2.id == "require_roles"):
                continue
            if len(node.args) < 2:
                continue
            roles: list[str] = []
            for a in node.args[1:]:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    roles.append(a.value)
            if not roles:
                continue
            resource = fn.replace("app/api/v1/", "").replace(".py", "")
            for role in roles:
                key = (role, resource, "WRITE")
                if key in seen:
                    continue
                seen.add(key)
                perms.append({
                    "role": role,
                    "resource": resource,
                    "action": "WRITE",
                    "permission_code": f"{resource.upper()}.WRITE",
                    "frontend_behavior": "show",
                })
    return perms


def get_permissions() -> list[dict[str, str]]:
    """权限矩阵 — 7 角色 × 所有 require_roles 调用点 + 状态机 TRANSITION_ROLES。"""
    global _PERMISSIONS_CACHE  # noqa: PLW0603
    if _PERMISSIONS_CACHE is None:
        perms = _scan_permissions()
        for event, roles in TRANSITION_ROLES.items():
            for role in sorted(roles):
                if (role, "state_machine", event.value) in seen_keys(perms):
                    continue
                perms.append({
                    "role": role,
                    "resource": "state_machine",
                    "action": event.value,
                    "permission_code": f"STATE_MACHINE.{event.value}",
                    "frontend_behavior": "show",
                })
        _PERMISSIONS_CACHE = perms
    return list(_PERMISSIONS_CACHE)


def seen_keys(perms: list[dict[str, str]]) -> set[tuple[str, str, str]]:
    return {(p["role"], p["resource"], p["action"]) for p in perms}


def get_permissions_csv() -> str:
    """权限矩阵 CSV 导出（前端可下载做权限审计）。"""
    lines = ["role,resource,action,permission_code,frontend_behavior"]
    for p in get_permissions():
        lines.append(",".join([
            p["role"], p["resource"], p["action"],
            p["permission_code"], p["frontend_behavior"],
        ]))
    return "\n".join(lines) + "\n"


# 错误码：AST 扫全仓 PcsError 实例
_UI_BEHAVIORS = {
    400: "block_toast", 401: "redirect_to_login", 403: "disable_with_tooltip",
    404: "block_toast", 409: "modal_confirm", 410: "block_toast",
    413: "block_toast", 422: "inline_field_error", 500: "block_toast_with_trace",
}


def _const_str(node: ast.expr | None) -> str:
    """取字面量字符串（非字面量 ⇒ 空串）。

    词表是**全仓派生**的 ⇒ ⇒ ⇒ 只有**字面量**能进表（别名 / 工厂函数产出的码
    静默漏注册 ⇒ 前端拿不到 `ui_behavior` ⇒ 只能显示「服务器错误」）。
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _msg_text(node: ast.expr | None) -> str:
    """取「消息」文本 —— **字面量**与 **f-string** 都认（评审 MINOR · M-3）。

    ⚠️ 此前只有 `PcsError` 分支处理 f-string（拼常量段 + `...` 占位插值）
    ⇒ ⇒ ⇒ `raise HTTPException(status_code=422, detail=f"请求体不合法: {…}")`
    这一支的 message 是**空串** ⇒ ⇒ ⇒ 词表里 `HTTP_422` 的文案是空的
    ⇒ ⇒ ⇒ 与 `PcsError` 分支**质量不一致** ⇒ ⇒ ⇒ 前端拿到空文案。

    ⇒ ⇒ ⇒ 两个分支**共用**本函数 ⇒ ⇒ ⇒ 同一套口径。
    """
    if node is None:
        return ""
    text = _const_str(node)
    if text:
        return text
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for x in node.values:
            parts.append(x.value if isinstance(x, ast.Constant) else "...")
        return "".join(parts)
    return ""


def _pick_message(messages: list[str]) -> str:
    """同码多处的 message **确定性**选择（评审 MINOR · M-4 · Important ③ 修订）。

    ## 规则（按顺序）

    1. **非空优先** —— 全是空串时返回空串，否则在非空的那些里挑；
    2. **最长优先** —— 只在**最长**的那些里挑（= 最可能是**通用/代表性**文案）；
    3. **众数优先** —— 最长组里出现次数最多的那条；
    4. **同频取字典序最小** —— 保证与扫描顺序（`glob` 的文件系统顺序）**无关**。

    ## 为什么「最长」排在「众数」前面（评审 Important ③ · 2026-12-15）

    纯「众数」规则把通用码 `HTTP_400` 选成了「空文件」——
    因为「空文件」这个**窄场景**短句在源码里**重复了两次**
    ⇒ ⇒ ⇒ 而 `v1 和 v2 不能相同`（更通用、只出现一次）被挤掉
    ⇒ ⇒ ⇒ **复制粘贴一处 raise（改个文案）就能翻转已发布的词表** ⇒ 脆弱。

    ⇒ ⇒ ⇒ 「最长」是**对复制粘贴免疫**的那条规则（复制不改长度）
    ⇒ ⇒ ⇒ 「众数」降级成**最长组内部**的 tie-break。

    ⚠️ 同理，`HTTP_403` 三处文案**互不相同** ⇒ 长度相同 ⇒ 落到字典序最小
    ⇒ ⇒ ⇒ `listing other users' workspaces requires SYSTEM_ADMIN`。
    """
    if not messages:
        return ""
    pool = [m for m in messages if m] or messages
    longest = max(len(m) for m in pool)
    pool = [m for m in pool if len(m) == longest]
    counts: dict[str, int] = {}
    for m in pool:
        counts[m] = counts.get(m, 0) + 1
    # 众数最多 ⇒ 同频取字典序最小 ⇒ 与扫描顺序无关
    return min(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]


def _pick_status(statuses: list[int]) -> int:
    """同码多处的 HTTP 状态码**确定性**选择（众数优先 · 同频取最小）。

    ## 为什么

    此前 `http` 取的是「**先扫到的**那个」⇒ ⇒ ⇒ **依赖 `glob` 的文件系统
    顺序** ⇒ ⇒ ⇒ 换台机器 / 目录顺序变了 ⇒ ⇒ ⇒ **同一份代码导出两份词表**
    ⇒ ⇒ ⇒ 前端按 `http` 分流（401 跳登录 / 403 禁用 / 422 行内报错）⇒ ⇒ ⇒
    分流口径会**静默漂移**。

    ⇒ ⇒ ⇒ 与 `message` 的 `_pick_message` 同款处理：**众数优先**（多数 raise
    点的状态码 = 常态）· **同频取最小**（⇒ 与扫描顺序无关）。

    ⚠️ `ui_behavior` 由**选中的状态码**派生 ⇒ ⇒ ⇒ 两者永远自洽。
    """
    if not statuses:
        return 400
    counts: dict[int, int] = {}
    for s in statuses:
        counts[s] = counts.get(s, 0) + 1
    # 众数最多 ⇒ 同频取最小 ⇒ 与扫描顺序无关
    return min(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]


def _const_int(node: ast.expr | None) -> int | None:
    """取字面量整数（**属性形态也算** —— `status.HTTP_429_TOO_MANY_REQUESTS`）。

    ⚠️ **属性形态**（评审 Important · I-4 · 2026-12-14）：
    `raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, …)`
    ⇒ ⇒ ⇒ 此前只认 `ast.Constant` ⇒ ⇒ ⇒ `HTTP_429` **静默漏出词表**
    ⇒ ⇒ ⇒ 而运行期全局 handler 会产出它 ⇒ ⇒ ⇒ 前端按词表分流**无分支可走**。

    ⇒ ⇒ ⇒ 用 `fastapi.status` 的**真值表**解析（**不手抄映射表** ⇒ 不漂移）。
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    if isinstance(node, ast.Attribute) and node.attr.startswith("HTTP_"):
        value = getattr(http_status, node.attr, None)
        if isinstance(value, int):
            return value
    return None


#: **显式登记**的域码（**从真相源 import** ⇒ 不手抄字面量）。
#:
#: ⚠️ 这些码**不出现在 `raise` 语句里** ⇒ ⇒ ⇒ AST 扫描器看不见它们
#: ⇒ ⇒ ⇒ 批量层的失败项码（`SOURCE_RECORD_NOT_FOUND`）就落在词表之外
#: ⇒ ⇒ ⇒ 前端按 `/meta/error-codes` 分流时**无分支可走**
#: ⇒ ⇒ ⇒ 与「词表是唯一真相源 ⇒ 码必须进词表」自相矛盾（评审 Important · I-3）。
#:
#: ⚠️ 每项 = `(模块路径, 码常量名, 消息常量名, HTTP 状态)`
#: ⇒ ⇒ ⇒ **值**从模块里取 ⇒ ⇒ ⇒ 改常量即改词表 ⇒ ⇒ ⇒ 不会漂移。
_DECLARED_DOMAIN_CODES: tuple[tuple[str, str, str, int], ...] = (
    (
        "app.services.equip_list.persist_service",
        "SOURCE_RECORD_NOT_FOUND",
        "SOURCE_RECORD_NOT_FOUND_MESSAGE",
        404,
    ),
)


def _kwarg(call: ast.Call, name: str) -> ast.expr | None:
    """取 `Call` 的关键字实参节点。"""
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


def _error_response_call(node: ast.expr) -> ast.Call | None:
    """从 `content=` 的表达式里找出 `ErrorResponse(...)` 调用。

    形状有两种（全局 handler 都用第二种）：
    - `content=ErrorResponse(code="X", ...)`;
    - `content=ErrorResponse(code="X", ...).model_dump()`。
    """
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "ErrorResponse":
            return node
        if isinstance(node.func, ast.Attribute) and node.func.attr == "model_dump":
            inner = node.func.value
            if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name):
                if inner.func.id == "ErrorResponse":
                    return inner
    return None


def _scan_error_codes(files: list[str] | None = None) -> list[dict[str, Any]]:
    """AST 扫 app/ 全仓的**错误码**（三类来源 · 全部**派生**）。

    | 来源 | 产出 | 为什么 |
    |---|---|---|
    | `raise PcsError(code="X", …)` | `X` | 业务域码（**主**来源）|
    | `raise HTTPException(status_code=N)` | `HTTP_<N>` | 全局 HTTP handler 的信封码 |
    | `JSONResponse(status_code=N, content=ErrorResponse(code="X"))` | `X` | 全局 handler 的信封码 |

    ⚠️ 后两类此前**扫不到** ⇒ ⇒ ⇒ `HTTP_403` / `VALIDATION_ERROR` /
    `INTERNAL_ERROR` **不在词表里** ⇒ ⇒ ⇒ 前端按 `/meta/error-codes` 分流时
    **无分支可走** ⇒ ⇒ ⇒ 403 与 500 在前端长得一样（TODO-291 #10）。

    ⇒ 全部**从源码派生**（不手工名单）⇒ ⇒ ⇒ 改了 handler ⇒ 词表自动跟着走。

    ⚠️ `files` 参数（**仅测试用**）⇒ ⇒ ⇒ 让「扫描顺序无关」这件事**可测**
    ⇒ ⇒ ⇒ 否则只能靠「换台机器看看词表变没变」来验。
    """
    codes: dict[str, dict[str, Any]] = {}
    #: 同码的**候选文案**（评审 MINOR · M-4 ⇒ 选哪条必须是**确定性**的）
    candidates: dict[str, list[str]] = {}
    #: 同码的**候选状态码**（TODO-300 #5 ⇒ 取哪个也必须是**确定性**的）
    statuses: dict[str, list[int]] = {}

    def _put(code: str, status: int, msg: str, *, authoritative: bool = False) -> None:
        """登记一个码（同码多处 ⇒ **候选**文案/状态码，最后统一**确定性**地选）。

        ⚠️ `authoritative=True`（**显式登记的域码**）⇒ 那条文案是**权威的**
        ⇒ ⇒ ⇒ 直接覆盖其它候选（不参与众数竞争）。
        """
        if code not in codes:
            codes[code] = {
                "code": code,
                "http": status,
                "message": msg,
                "ui_behavior": _UI_BEHAVIORS.get(status, "block_toast"),
            }
            candidates[code] = []
        statuses.setdefault(code, []).append(status)
        if authoritative:
            codes[code]["message"] = msg
            candidates[code] = [msg]
            return
        candidates[code].append(msg)

    for fn in files if files is not None else glob.glob("app/**/*.py", recursive=True):
        if "test_" in fn or "/migrations/" in fn:
            continue
        with open(fn) as f:
            try:
                tree = ast.parse(f.read())
            except SyntaxError:
                continue
        for node in ast.walk(tree):
            # ① raise PcsError(code="X", message=…, status=N)
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                exc = node.exc
                if isinstance(exc.func, ast.Name) and exc.func.id == "PcsError":
                    code = _const_str(_kwarg(exc, "code"))
                    if code:
                        msg_node = _kwarg(exc, "message")
                        if msg_node is None and exc.args:
                            msg_node = exc.args[0]
                        msg = _msg_text(msg_node)
                        status = _const_int(_kwarg(exc, "status"))
                        _put(code, status if status is not None else 400, msg)
                    continue
                # ② raise HTTPException(status_code=N, detail=…) ⇒ HTTP_<N>
                if isinstance(exc.func, ast.Name) and exc.func.id == "HTTPException":
                    status = _const_int(_kwarg(exc, "status_code"))
                    if status is not None:
                        _put(f"HTTP_{status}", status, _msg_text(_kwarg(exc, "detail")))
                    continue
            # ③ JSONResponse(status_code=N, content=ErrorResponse(code="X"))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id != "JSONResponse":
                    continue
                status = _const_int(_kwarg(node, "status_code"))
                if status is None:
                    continue
                err_call = _error_response_call(_kwarg(node, "content"))
                if err_call is None:
                    continue
                code = _const_str(_kwarg(err_call, "code"))
                if code:
                    _put(code, status, _const_str(_kwarg(err_call, "message")))
    # ⚠️ **显式登记的域码**（评审 Important · I-3）—— 这些码**不在 `raise` 里**
    # ⇒ ⇒ ⇒ AST 扫描看不见 ⇒ ⇒ ⇒ 逐个从**真相源** import 进来并入词表。
    # ⇒ ⇒ ⇒ 它们的文案是**权威的**（从真相源常量取）⇒ ⇒ ⇒ `authoritative=True`
    # ⇒ ⇒ ⇒ 不参与众数竞争（否则另一处的措辞可能盖掉真相源文案）。
    for module_path, code_attr, message_attr, http in _DECLARED_DOMAIN_CODES:
        module = importlib.import_module(module_path)
        _put(
            getattr(module, code_attr),
            http,
            getattr(module, message_attr),
            authoritative=True,
        )
    # ⚠️ **同码多处的文案** ⇒ **确定性**地选一条（评审 MINOR · M-4）
    # ⇒ ⇒ ⇒ 规则见 `_pick_message`（众数优先 · 同频取字典序最小 ⇒ 与扫描顺序无关）。
    # ⚠️ **同码多处的状态码** ⇒ 同样**确定性**地选（TODO-300 #5）
    # ⇒ ⇒ ⇒ 规则见 `_pick_status`（众数优先 · 同频取最小 ⇒ 与扫描顺序无关）。
    # ⇒ ⇒ ⇒ `ui_behavior` 由**选中的状态码**派生 ⇒ ⇒ ⇒ 两者永远自洽。
    for code, entry in codes.items():
        entry["message"] = _pick_message(candidates.get(code, []))
        status = _pick_status(statuses.get(code, []))
        entry["http"] = status
        entry["ui_behavior"] = _UI_BEHAVIORS.get(status, "block_toast")
    return sorted(codes.values(), key=lambda e: e["code"])


def get_error_codes() -> list[dict[str, Any]]:
    """错误码全集（全仓 AST 派生）。"""
    return _scan_error_codes()