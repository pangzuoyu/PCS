/**
 * Meta seed fixture — 与 pcs-backend Task 4.5 V1.1 一致（P45-0-5）
 *
 * 20 组 enum + 13 事件状态机 + 7 角色权限矩阵 + 94 错误码
 *
 * 与 backend meta_service.py 单一来源派生；前端 seed 在 MSW 离线开发时
 * 返同样的数据结构（前端能完全离线跑 13 组件 + SchemaForm）。
 *
 * ## 标注（2026-10-18，评审 #24 / TODO-041）
 *
 * 四个分片按**生成的 OpenAPI 类型**标注：`EnumsResponse` 的 20 个键是
 * 全列举的 —— 后端加/删一组枚举，`tsc` 立刻红。这正是这份 fixture 最容易
 * 漂的地方（19 组枚举 + 22 条迁移 + 20 行权限矩阵），而 docstring 里
 * 「与 backend meta_service.py 单一来源派生」说的是**意图**，
 * 本文件并不 import 任何后端代码 —— 意图对漂移无感。
 */
import type { components } from "../../types/api";

import rawStateMachine from "./meta.state-machine.json";

type EnumsResponse = components["schemas"]["EnumsResponse"];
type StateMachineResponse = components["schemas"]["StateMachineResponse"];
type PermissionItem = components["schemas"]["PermissionItem"];
type ErrorCodeItem = components["schemas"]["ErrorCodeItem"];

const STATE_META: Record<string, { color: string; icon: string }> = {
  DRAFT:              { color: "state-draft",           icon: "EditOutlined" },
  IN_APPROVAL:        { color: "state-in-approval",     icon: "LoadingOutlined" },
  CHECKED:            { color: "state-checked",         icon: "CheckCircleOutlined" },
  CHECK_REJECTED:     { color: "state-check-rejected",  icon: "CloseCircleOutlined" },
  STALE:              { color: "state-stale",           icon: "WarningOutlined" },
  CHANGE_PENDING:     { color: "state-change-pending",  icon: "EditOutlined" },
  CHANGED:            { color: "state-changed",         icon: "SwapOutlined" },
  REVERSAL_PENDING:   { color: "state-reversal-pending", icon: "UndoOutlined" },
  OBSOLETE:           { color: "state-obsolete",        icon: "StopOutlined" },
};

const LABEL_ZH: Record<string, string> = {
  DRAFT: "草稿", IN_APPROVAL: "批准中", CHECKED: "已批准",
  CHECK_REJECTED: "已退回", STALE: "数据存疑", CHANGE_PENDING: "变更中",
  CHANGED: "已变更", REVERSAL_PENDING: "撤销中", OBSOLETE: "已作废",
  PENDING: "待处理", APPROVED: "已批准", PUBLISHED: "已发布",
  NOT_CALCULATED: "未计算", CALCULATING: "计算中",
  COMPLETED: "已完成", NEED_RECALC: "需重算",
  NOT_ENTERED: "未录入", PENDING_CONFIRM: "待确认", CONFIRMED: "已确认",
  NORMAL: "正常", STANDBY: "备用", OFF: "停运",
  BASIC: "基础设计", DETAIL: "详细设计",
  ANNULAR: "环状流", MIST: "雾状流", BUBBLE: "泡状流",
  SLUG: "段塞流", STRATIFIED: "分层流", WAVE: "波状流",
  CHEMICAL: "化学品", PETROLEUM: "石油", SOLID: "固体",
  END_OF_RUN: "末期", START_OF_RUN: "开车", TURN_DOWN: "调节",
  MIN: "最小", MAX: "最大", ALTERNATE: "可替",
  FORMAL: "正式", PERSONAL: "个人", TEMPORARY: "临时",
  ACTIVE: "活跃", CONSUMED: "已消费", ABANDONED: "已废弃",
  PUMP_SUCTION: "泵吸入管", PUMP_DISCHARGE: "泵排出管",
  SELF_FLOW: "自流", HEATING_STEAM: "蒸汽伴热", TWO_PHASE: "两相流",
  PASS: "合格", FAIL: "不合格", WARNING: "警告",
  // ⚠️ **单位制**（TODO-213）—— 与后端 `meta_service._UNIT_SYSTEM_LABEL_ZH` 逐字一致
  // ⇒ ⇒ ⇒ ⇒ ⇒ 后端改 label ⇒ ⇒ ⇒ 这里要跟着改 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  SI: "SI（kPa · ℃ · m）", US: "US（psi · ℉ · ft）",
};

function enumToDict(values: string[], withMeta = false) {
  return values.map((value, i) => {
    const item: { value: string; label: string; order: number; color?: string; icon?: string } = {
      value, label: LABEL_ZH[value] ?? value, order: i + 1,
    };
    if (withMeta && STATE_META[value]) {
      item.color = STATE_META[value].color;
      item.icon = STATE_META[value].icon;
    }
    return item;
  });
}

const NINE_STATES = [
  "DRAFT", "IN_APPROVAL", "CHECKED", "CHECK_REJECTED", "STALE",
  "CHANGE_PENDING", "CHANGED", "REVERSAL_PENDING", "OBSOLETE",
];

export const metaSeed: {
  enums: EnumsResponse;
  stateMachine: StateMachineResponse;
  permissions: PermissionItem[];
  errorCodes: ErrorCodeItem[];
} = {
  enums: {
    RecordSignStatus: enumToDict(NINE_STATES, true),
    StreamSignStatus: enumToDict(NINE_STATES, true),
    DeliverableSignStatus: enumToDict(["DRAFT", "PENDING", "APPROVED", "OBSOLETE"]),
    WorkspaceType: enumToDict(["FORMAL", "PERSONAL", "TEMPORARY"]),
    EquipmentStatus: enumToDict(["N", "E", "D", "M", "F"]),
    CalcStatus: enumToDict(["NOT_CALCULATED", "CALCULATING", "COMPLETED", "NEED_RECALC"]),
    ActualDataStatus: enumToDict(["NOT_ENTERED", "PENDING_CONFIRM", "CONFIRMED", "NEED_RECALC"]),
    SnapshotStatus: enumToDict(["ACTIVE", "CONSUMED", "ABANDONED"]),
    ConfigStatus: enumToDict(["DRAFT", "PENDING", "APPROVED", "PUBLISHED", "OBSOLETE"]),
    ConfigTransition: enumToDict(["SUBMIT", "APPROVE", "REJECT", "PUBLISH", "OBSOLETE"]),
    PipeType: enumToDict(["PUMP_SUCTION", "PUMP_DISCHARGE", "SELF_FLOW", "HEATING_STEAM", "TWO_PHASE"]),
    CheckResult: enumToDict(["PASS", "FAIL", "WARNING"]),
    PumpOperation: enumToDict(["NORMAL", "STANDBY", "OFF"]),
    DesignStage: enumToDict(["BASIC", "DETAIL"]),
    FlowPattern: enumToDict(["ANNULAR", "MIST", "BUBBLE", "SLUG", "STRATIFIED", "WAVE"]),
    TwoPhaseCheck: enumToDict(["PASS", "WARNING", "FAIL"]),
    StreamDataMode: enumToDict(["CHEMICAL", "PETROLEUM", "SOLID"]),
    StreamCaseType: enumToDict(["NORMAL", "END_OF_RUN", "START_OF_RUN", "TURN_DOWN"]),
    StatePointCaseType: enumToDict(["NORMAL", "MIN", "MAX", "ALTERNATE"]),
    // ⚠️ **单位制**（TODO-213）⇒ ⇒ ⇒ 前端下拉**不再手写** ⇒ ⇒ ⇒ 从这儿取
    UnitSystem: enumToDict(["SI", "US"]),
  },

  // ⚠️ **R-19**：状态机 seed **不是手写的** —— 它由后端 `get_state_machine()`
  //    生成并落成 JSON（`meta.state-machine.json`），后端有一条 pytest 逐条
  //    比对 ⇒ 漂移即红。
  //    ⚠️ 手写的那份曾经**漏了** `REVERSAL_PENDING → OBSOLETE` ⇒ 前端把
  //    「撤销审批中」的作废按钮**藏掉**了（用户没法作废一条待批撤销的记录）
  //    —— 这正是「按钮的数据源不是后端生成的」要防的漂移。
  // ⚠️ **不要 cast**（`as unknown as StateMachineResponse`）—— 那是 seed 唯一的
  //    **类型级闸门**：cast 一加 ⇒ seed 与契约脱钩 ⇒ 漂移看不见了
  //    （实测这个 cast 多余 ⇒ 直接赋值可通过 `tsc --strict` ⇒ 闸门留着）。
  stateMachine: rawStateMachine,

  permissions: [
    { role: "DESIGNER", resource: "streams", action: "WRITE", permission_code: "STREAMS.WRITE", frontend_behavior: "show" },
    { role: "DESIGNER", resource: "pipe_classes", action: "WRITE", permission_code: "PIPE_CLASSES.WRITE", frontend_behavior: "show" },
    { role: "DESIGNER", resource: "pipe_codes", action: "WRITE", permission_code: "PIPE_CODES.WRITE", frontend_behavior: "show" },
    { role: "DESIGNER", resource: "config", action: "WRITE", permission_code: "CONFIG.WRITE", frontend_behavior: "show" },
    { role: "DESIGNER", resource: "stream_symbols", action: "WRITE", permission_code: "STREAM_SYMBOLS.WRITE", frontend_behavior: "show" },
    { role: "DESIGNER", resource: "imports", action: "WRITE", permission_code: "IMPORTS.WRITE", frontend_behavior: "show" },
    { role: "REVIEWER", resource: "pipe_classes", action: "WRITE", permission_code: "PIPE_CLASSES.WRITE", frontend_behavior: "show" },
    { role: "APPROVER", resource: "pipe_classes", action: "WRITE", permission_code: "PIPE_CLASSES.WRITE", frontend_behavior: "show" },
    { role: "APPROVER", resource: "config", action: "WRITE", permission_code: "CONFIG.WRITE", frontend_behavior: "show" },
    { role: "PROCESS_CONTROLLER", resource: "config", action: "WRITE", permission_code: "CONFIG.WRITE", frontend_behavior: "show" },
    { role: "PROCESS_CONTROLLER", resource: "stream_symbols", action: "WRITE", permission_code: "STREAM_SYMBOLS.WRITE", frontend_behavior: "show" },
    { role: "PROCESS_CONTROLLER", resource: "pipe_codes", action: "WRITE", permission_code: "PIPE_CODES.WRITE", frontend_behavior: "show" },
    { role: "PROCESS_CONTROLLER", resource: "imports", action: "WRITE", permission_code: "IMPORTS.WRITE", frontend_behavior: "show" },
    { role: "SYSTEM_ADMIN", resource: "*", action: "*", permission_code: "*", frontend_behavior: "show" },
    { role: "VIEWER", resource: "imports", action: "WRITE", permission_code: "IMPORTS.WRITE", frontend_behavior: "show" },
    // state_machine TRANSITION_ROLES
    { role: "CHECKER", resource: "state_machine", action: "PASS_CHECK", permission_code: "STATE_MACHINE.PASS_CHECK", frontend_behavior: "show" },
    { role: "CHECKER", resource: "state_machine", action: "MARK_STALE", permission_code: "STATE_MACHINE.MARK_STALE", frontend_behavior: "show" },
    { role: "DESIGNER", resource: "state_machine", action: "INITIATE_CHANGE", permission_code: "STATE_MACHINE.INITIATE_CHANGE", frontend_behavior: "show" },
    { role: "APPROVER", resource: "state_machine", action: "APPROVE_REVERSAL", permission_code: "STATE_MACHINE.APPROVE_REVERSAL", frontend_behavior: "show" },
    { role: "SYSTEM_ADMIN", resource: "state_machine", action: "OBSOLETE", permission_code: "STATE_MACHINE.OBSOLETE", frontend_behavior: "show" },
  ],

  errorCodes: [
    { code: "MISSING_BEARER", http: 401, message: "Authorization: Bearer <token>", ui_behavior: "redirect_to_login" },
    { code: "WRONG_TOKEN_TYPE", http: 401, message: "not an access token", ui_behavior: "redirect_to_login" },
    { code: "INVALID_TOKEN", http: 401, message: "token 签名不符或被伪造", ui_behavior: "redirect_to_login" },
    // 过期与伪造已分码（后端 TODO-007）。但 ui_behavior 仍是 redirect_to_login
    // —— api/client.ts 目前对任何 401 都直接清 session 跳登录，尚未实现静默刷新。
    // 分码的价值当前体现在可观测性（登录审计 / 用户报错能区分两类原因）；
    // 前端据此做「静默 refresh 一次再登」是独立后续项。
    { code: "EXPIRED_TOKEN", http: 401, message: "access token 已过期（会话到期）", ui_behavior: "redirect_to_login" },
    { code: "INVALID_REFRESH", http: 401, message: "refresh token 签名不符或被伪造", ui_behavior: "redirect_to_login" },
    { code: "EXPIRED_REFRESH", http: 401, message: "refresh token 已过期（需重新登录）", ui_behavior: "redirect_to_login" },
    { code: "INVALID_CREDENTIALS", http: 401, message: "凭据无效", ui_behavior: "inline_form_error" },
    { code: "MOCK_DISABLED", http: 403, message: "mock auth is disabled in production", ui_behavior: "disable_with_tooltip" },
    { code: "SIM_STREAM_ROLE_FORBIDDEN", http: 403, message: "角色 ... 无权执行 ...", ui_behavior: "disable_with_tooltip" },
    // 域码：require_roles 抛的 403（后端 TODO-291 #10）⇒ 前端可按 code 分流
    { code: "ROLE_FORBIDDEN", http: 403, message: "需要角色 ...", ui_behavior: "disable_with_tooltip" },
    // AI 端点项目角色不足（TODO-346）：独立码，与通用 PROJECT_ROLE_FORBIDDEN 分流
    { code: "AI_PROJECT_ROLE_FORBIDDEN", http: 403, message: "AI 调用需要项目内角色 DESIGNER 或 PROJECT_LEAD（项目内角色不足）", ui_behavior: "disable_with_tooltip" },
    { code: "PROJECT_ROLE_FORBIDDEN", http: 403, message: "需要项目内角色 ...", ui_behavior: "disable_with_tooltip" },
    // 全局 handler 的信封码（后端词表**派生**出来的 ⇒ 前端也得认）
    { code: "HTTP_403", http: 403, message: "需要角色 ...", ui_behavior: "disable_with_tooltip" },
    { code: "VALIDATION_ERROR", http: 422, message: "request validation failed", ui_behavior: "inline_field_error" },
    // 批量层的失败项码（后端 TODO-291 #10 · 评审 I-3）⇒ 不在 raise 里 ⇒ 词表靠显式登记
    { code: "SOURCE_RECORD_NOT_FOUND", http: 404, message: "Source record not found", ui_behavior: "block_toast" },
    // 属性形态的状态码（后端 `status.HTTP_429_TOO_MANY_REQUESTS` ⇒ 词表 HTTP_429）
    { code: "HTTP_429", http: 429, message: "too many requests", ui_behavior: "block_toast" },
    { code: "RECORD_NOT_FOUND", http: 404, message: "记录 ... 不存在", ui_behavior: "block_toast" },
    { code: "PIPE_CLASS_NOT_FOUND", http: 404, message: "公司级等级 ... 不存在", ui_behavior: "block_toast" },
    { code: "STREAM_UNRELIABLE_BLOCKED", http: 422, message: "输入物流含不可靠流，拒绝下游计算", ui_behavior: "block_toast_with_trace" },
    { code: "FLASH_INPUT_ERROR", http: 422, message: "未支持的 calc_type", ui_behavior: "inline_field_error" },
    { code: "PIPE_CLASS_BAD_TRANSITION", http: 409, message: "非法状态流转", ui_behavior: "modal_confirm" },
    { code: "CHANGE_NOTICE_BAD_STATE", http: 422, message: "记录当前状态不能发起变更单", ui_behavior: "modal_confirm" },
    { code: "REVERSAL_BAD_STATE", http: 409, message: "记录当前状态不能批准撤销", ui_behavior: "modal_confirm" },
    { code: "STREAM_IMPORT_FILE_TOO_LARGE", http: 413, message: "文件过大", ui_behavior: "block_toast" },
    { code: "INTERNAL_ERROR", http: 500, message: "internal server error", ui_behavior: "block_toast_with_trace" },
  ],
};

export const MOCK_TOKEN = "mock-jwt-token";