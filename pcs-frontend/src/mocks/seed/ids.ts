/**
 * mock seed 的 **id 常量**（批 S2l · TODO-276）。
 *
 * ## 为什么要有这个文件
 *
 * 契约里大量 id 字段声明了 `format: uuid`（`workspace_id` / `stream_id` /
 * `deliverable_id` / `matrix_id` / `user_id` …）⇒ ⇒ ⇒ mock 的响应体**必须**
 * 也是 uuid ⇒ ⇒ ⇒ 否则**真库会 422 / 404**（前端提交非 uuid 的 id ⇒ 后端
 * 的 pydantic 校验直接拒）⇒ ⇒ ⇒ **浏览器回归只证明 mock 通道，不证明真库**。
 *
 * ⚠️ 更糟的是：它**本来就能被自动发现**—— 契约里写了 `format: uuid`，
 * 但 ajv v8 core **静默忽略未注册的 format**（`unknown format "uuid" ignored`）
 * ⇒ ⇒ ⇒ 本仓**所有** uuid 违约都是隐形的 ⇒ ⇒ ⇒ 现在两个 ajv 实例都注册了
 * `uuid` 格式（零新依赖 ⇒ 不装 `ajv-formats`）⇒ ⇒ ⇒ 写错立刻红。
 *
 * ## 为什么**集中**在这里（而不是各 seed 各写各的）
 *
 * id 字面量原本**散落在 seed 之外**（handlers 的 `resource_id` /
 * `signatureMatrices` 的 bindings map / `signFlow` 的默认值 /
 * `routeWrappers` 的兜底 id）⇒ ⇒ ⇒ 只改 seed 会**静默打断按 id 驱动的逻辑**
 * （例如「记录 X 的三种冲突」是按 id 分派的）⇒ ⇒ ⇒ 改一处即断链。
 * ⇒ ⇒ ⇒ **每个 id 一个常量** ⇒ ⇒ ⇒ 引用点一律用常量 ⇒ ⇒ ⇒ 改值只改一处。
 *
 * ## 取值规则
 *
 * 统一前缀 `00000000-0000-0000-0000-` + **12 位十六进制** ⇒ ⇒ ⇒ 一眼能看出
 * 「哪一族」（段号）⇒ ⇒ ⇒ **每段只给一个实体类型 ⇒ 绝不重号**。
 */
/**
 * mock 通道的**项目 id**（⚠️ **不是真项目** —— 这是 mock 世界的那个项目）。
 *
 * ⚠️ **原名 `PROJECT_ID`（TODO-167）** —— 读起来像「这个项目」⇒ ⇒ ⇒ 于是
 * 被**当成真值**用（仪表盘拿它去取清单 ⇒ 两条 404）⇒ ⇒ ⇒ 名字必须**说清
 * 它是什么** ⇒ ⇒ ⇒ 改名 `MOCK_PROJECT_ID`（与 `seed/pms.ts` 旧名一致 ⇒
 * **两份定义合并成一份** ⇒ ⇒ ⇒ 同一个 mock 项目只有一个 id 来源）。
 */
export const MOCK_PROJECT_ID = '00000000-0000-0000-0000-000000000001';

/**
 * CONFIG 资产 id（`AssetResponse.asset_id` —— 契约声明 `format: uuid`）。
 *
 * ⚠️ **批末审计补漏**（批 S2l）：此前是 `'a-formula-001'` 这类**非 uuid** ⇒ ⇒ ⇒
 * 真库会 422（pydantic 拒）⇒ ⇒ ⇒ 而 `GET /api/v1/config/assets` 的响应体
 * **从来没被 ajv 校验过** ⇒ ⇒ ⇒ 违约对棘轮**隐形** ⇒ ⇒ ⇒ 现在补上校验
 * （`tests/mocks/contract_uuid_fields_s2l.test.ts`）+ 整改取值。
 */
export const ASSET_FORMULA = '00000000-0000-0000-0000-000000000011';
export const ASSET_COEFF = '00000000-0000-0000-0000-000000000012';
export const ASSET_TMPL = '00000000-0000-0000-0000-000000000013';
export const ASSET_PROJ = '00000000-0000-0000-0000-000000000014';
export const ASSET_STD = '00000000-0000-0000-0000-000000000015';
export const ASSET_PIPE_CODE = '00000000-0000-0000-0000-000000000016';

/**
 * 工作区 id（**项目 0001 绑定的 FORMAL 工作区**）。
 *
 * ⚠️ **与 `seed/results.ts` 里既有�� `WORKSPACE_ID` 统一**（用户 2026-12-10
 * 裁决：「id 取值 = 与已有 `WORKSPACE_ID` 统一」）⇒ ⇒ ⇒ 结果记录 seed 的
 * `workspace_id` 与工作区 seed 的 `workspace_id` **同一个值** ⇒ ⇒ ⇒
 * mock 数据自洽（此前两套 id 家族互不相干 ⇒ 前端按 id 关联时对不上）。
 */
export const WORKSPACE_ID = '00000000-0000-0000-0000-000000000002';

/**
 * **项目 0002 自带的 FORMAL 工作区**（批 A3 · T1-a）。
 *
 * ⚠️ `ProjectOut.workspace_id` 是**必填** ⇒ ⇒ ⇒ 两个 seed 项目都得有
 * ⇒ ⇒ ⇒ 项目 0001 用既有的 `WORKSPACE_ID`（= 0002）⇒ 项目 0002 用这个
 * （= 0003 ⇒ 与前两者**不重号**）。
 */
export const WORKSPACE_ID_P2 = '00000000-0000-0000-0000-000000000003';

/** 未占用的 FORMAL 工作区（模板向导用 —— 已挂项目的 FORMAL 必 409）。 */
export const WS_FORMAL_FREE = '00000000-0000-0000-0000-0000000000f1';
/** PERSONAL 工作区。 */
export const WS_PERSONAL = '00000000-0000-0000-0000-0000000000f2';
/** TEMPORARY 工作区。 */
export const WS_TEMPORARY = '00000000-0000-0000-0000-0000000000f3';

export const STREAM_101 = '00000000-0000-0000-0000-000000000101';
export const STREAM_102 = '00000000-0000-0000-0000-000000000102';
export const STREAM_103 = '00000000-0000-0000-0000-000000000103';
export const STREAM_104 = '00000000-0000-0000-0000-000000000104';
export const STREAM_105 = '00000000-0000-0000-0000-000000000105';

/** 物流状态点（`StreamStatePointResponse.state_point_id`）。 */
export const STATE_POINT_1 = '00000000-0000-0000-0000-000000000201';

export const CHECKLIST_001 = '00000000-0000-0000-0000-000000000301';
export const CHECKLIST_002 = '00000000-0000-0000-0000-000000000302';
export const CHECKLIST_003 = '00000000-0000-0000-0000-000000000303';
export const CHECKLIST_004 = '00000000-0000-0000-0000-000000000304';
export const CHECKLIST_005 = '00000000-0000-0000-0000-000000000305';
export const CHECKLIST_006 = '00000000-0000-0000-0000-000000000306';
export const CHECKLIST_007 = '00000000-0000-0000-0000-000000000307';
export const CHECKLIST_008 = '00000000-0000-0000-0000-000000000308';
export const CHECKLIST_009 = '00000000-0000-0000-0000-000000000309';
export const CHECKLIST_010 = '00000000-0000-0000-0000-00000000030a';

export const DELIVERABLE_1 = '00000000-0000-0000-0000-000000000401';
export const DELIVERABLE_2 = '00000000-0000-0000-0000-000000000402';

export const MATRIX_1 = '00000000-0000-0000-0000-000000000501';
export const MATRIX_2 = '00000000-0000-0000-0000-000000000502';

/** 交付物版本（SIGN 段的 `workflow_id` = **版本 id**）。 */
export const VERSION_2 = '00000000-0000-0000-0000-000000000601';
/** 交付物版本（第二个版本 —— 供「签发」响应体形状校验用）。 */
export const VERSION_3 = '00000000-0000-0000-0000-000000000602';

/** 客户批准附件（`CustomerApprovalProxyResponse.attachment_id`）。 */
export const ATTACHMENT_1 = '00000000-0000-0000-0000-000000000d01';

export const PROGRESS_1 = '00000000-0000-0000-0000-000000000701';
export const PROGRESS_2 = '00000000-0000-0000-0000-000000000702';

export const AUDIT_1 = '00000000-0000-0000-0000-000000000901';
export const COMMENT_1 = '00000000-0000-0000-0000-000000000a01';
export const RECORD_1 = '00000000-0000-0000-0000-000000000b01';

/**
 * 冷却塔结果的**场景 id**（浏览器 QA 可复现的五种场景）。
 *
 * ⚠️ 这些 id **也是契约里的 `CoolTowerResultResponse.id`** ⇒ ⇒ ⇒ 必须是 uuid
 * ⇒ ⇒ ⇒ 场景语义改由**常量名**承载（`SCENARIO.locked` …）⇒ ⇒ ⇒ handlers
 * 按 id 分派的逻辑**照旧**（比较的就是这些常量）。
 */
export const SCENARIO_LOCKED = '00000000-0000-0000-0000-000000000c01';
export const SCENARIO_DEGRADED = '00000000-0000-0000-0000-000000000c02';
export const SCENARIO_CONFLICT_HASH = '00000000-0000-0000-0000-000000000c03';
export const SCENARIO_CONFLICT_UPDATED_AT = '00000000-0000-0000-0000-000000000c04';
export const SCENARIO_CONFLICT_NO_BASELINE = '00000000-0000-0000-0000-000000000c05';

/**
 * mock 登录用户的派生 id（**与后端 `app/api/v1/mock_auth.py::MOCK_USERS`
 * 逐字一致** ⇒ dev 的 actor 上下文与真库一致）。
 *
 * ⚠️ **同一个用户的 id 在 ADMIN 用户列表里也用这一份** ⇒ ⇒ ⇒ `/auth/me`
 * 返的 `user_id` 与 `GET /admin/users` 里 alice 那行**是同一个值**
 * ⇒ ⇒ ⇒ mock 数据自洽。
 */
export const MOCK_USER_IDS: Record<string, string> = {
  alice: '00000000-0000-0000-0000-0000000a11ce',
  bob: '00000000-0000-0000-0000-0000000b0b01',
  carol: '00000000-0000-0000-0000-0000000ca201',
  dan: '00000000-0000-0000-0000-0000000da0001',
  erin: '00000000-0000-0000-0000-0000000e0001',
};

/** `GET /admin/users` 里 alice 的 id（= 派生 id ⇒ 与 `/auth/me` 同源）。 */
export const USER_ALICE = MOCK_USER_IDS.alice;
/** `GET /admin/users` 里 bob 的 id。 */
export const USER_BOB = MOCK_USER_IDS.bob;

/**
 * 运行期**新建**记录用的 id 前缀（`POST` 造出来的行也必须合规）。
 *
 * ⚠️ `POST /projects` / `POST /signature-matrices` / 批注 等在 mock 里是
 * **运行期生成** id ⇒ 此前是 `p-${Date.now()}` / `m-${counter}` /
 * `c-${n}` ⇒ ⇒ ⇒ 契约声明 uuid 的字段上**也是违约** ⇒ ⇒ ⇒ 现在统一走这里。
 *
 * ⚠️ **末段必须正好 12 位十六进制** ⇒ ⇒ ⇒ `prefix` 左侧补 0 到 **8 位**
 *    ⇒ 计数占末 4 位 ⇒ ⇒ ⇒ 合起来 12 位 ⇒ ⇒ ⇒ **是合法 uuid**
 *    （此前 `prefix` 直接拼在末段 ⇒ 只有 4+4=8 位 ⇒ ⇒ ⇒ ajv 的 uuid
 *    格式校验直接红 —— 正是本批要消灭的那类违约）。
 */
export function newMockUuid(prefix: string, n: number): string {
  const seg = `${prefix.padEnd(8, '0')}${String(n).padStart(4, '0').slice(-4)}`;
  return `00000000-0000-0000-0000-${seg}`;
}
