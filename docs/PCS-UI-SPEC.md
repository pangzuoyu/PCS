PCS-UI-SPEC.md
yaml
文件标识: PCS-UI-SPEC-2026-002
当前版本: V2.28
发布日期: 2026-12-13
适用对象: 前端开发（Claude Code）、UI 走查、测试
依据文档:
  - PCS-REQ-2026-002-SPEC-P0 V1.2
  - PCS-REQ-2026-002-SPEC-P1 V1.2
  - PCS-REQ-2026-002-SPEC-P2 V1.4
  - PCS-REQ-2026-002-SPEC-P3 V1.6
  - PCS-REQ-2026-002-SPEC-P4 V1.5
  - HT-REQ-2026-002 V2.2
  - HT-REQ-2026-002-SUP-001~010
  - HT-REQ-2026-DICT-001 / DICT-002
状态: 冻结，无 TBD
0. 文档目的
本文档是 PCS 前端编码的唯一依据。所有页面、组件、状态、权限、门禁、表单字段、数值格式均以本文档为准。字段类型、接口结构、枚举取值以 OpenAPI 3.1 + Pydantic JSON Schema 为准。本文档与 OpenAPI 冲突时，以 OpenAPI 为准，并在本文档修订记录中登记。

Claude Code 不得自行发明字段、状态、颜色、文案。

1. 设计语言
1.1 定位
PCS 是工艺工程计算工具，不是消费级产品、不是 BI 看板、不是 SaaS 营销页。

设计定位：

工业仪表盘 + 精密仪器面板 + 工程计算软件

三个关键词：

关键词	含义	反例
精密	数值、单位、有效数字、哈希全部精确呈现	四舍五入模糊显示、单位省略
克制	颜色只用于语义，不用于装饰	渐变按钮、彩色卡片、装饰插画
高密度	单屏承载尽可能多的工程数据	大留白、大圆角、大图标
科技感来自：深色底、等宽数字、细网格、状态色、哈希锚定、实时进度，不来自霓虹、玻璃拟态、粒子动效。

1.2 设计原则
数据优先：任何像素让位于数据可读性。

状态可见：任何记录的 9 态门禁、批准进度、哈希、假设标记必须一屏可见。

门禁前置：不可执行的操作直接禁用并给出原因，不做“点击后报错”。

单一事实源：字段、枚举、状态、权限全部来自 Schema，不硬编码。

工程留痕：哈希、版本、Rev、签署人、时间戳在详情页始终可见。

无装饰动效：动效只用于状态变化提示，时长 ≤ 200ms。

1.3 主题
默认深色主题，亮色主题为可选项（P0 不实现，预留令牌）。

深色主题是工程工具的标准形态：长时间盯屏、低亮度环境、数据密度高。

2. 设计令牌（Design Tokens）
所有令牌定义于 src/styles/tokens.css，通过 CSS 变量暴露。禁止在组件中硬编码色值。

2.1 色彩
2.1.1 背景层
令牌	值	用途
--bg-canvas	#0B0F14	应用最底层背景
--bg-panel	#111820	面板、卡片
--bg-elevated	#18222C	弹层、抽屉、下拉
--bg-inset	#0D1319	输入框、代码块、表格斑马纹
--bg-hover	#1C2833	行悬浮
--bg-active	#22303D	选中行
--bg-overlay	rgba(0,0,0,0.6)	模态遮罩
2.1.2 边框
令牌	值	用途
--border-subtle	#1A232D	分隔线
--border-default	#243040	卡片、面板边框
--border-strong	#33455A	输入框聚焦前、表头
--border-focus	#00B4D8	聚焦态
2.1.3 文字
令牌	值	用途
--text-primary	#E6EDF3	主文字
--text-secondary	#8B98A5	次要文字、标签
--text-tertiary	#5A6773	占位、禁用
--text-mono	#C9D1D9	等宽数值、哈希、位号
--text-inverse	#0B0F14	反色文字（按钮）
2.1.4 主色（Accent）
令牌	值	用途
--accent-primary	#00B4D8	主操作、聚焦、链接
--accent-hover	#22C7E8	悬浮
--accent-active	#0093B0	按下
--accent-subtle	rgba(0,180,216,0.12)	选中背景、标签底
主色为工程青，与深色底对比度高但不刺眼。

2.1.5 状态色（记录层 9 态）
状态	令牌	值	用途
DRAFT	--state-draft	#6B7681	灰
IN_APPROVAL	--state-in-approval	#2F81F7	蓝
CHECKED	--state-checked	#2EA043	绿
CHECK_REJECTED	--state-check-rejected	#F85149	红
STALE	--state-stale	#D29922	橙
CHANGE_PENDING	--state-change-pending	#A371F7	紫
CHANGED	--state-changed	#39C5CF	青
REVERSAL_PENDING	--state-reversal-pending	#E3B341	黄
OBSOLETE	--state-obsolete	#484F58	深灰
每个状态色配 -subtle 变体（rgba(...,0.15)）用于标签底色。

2.1.6 语义色
语义	令牌	值
成功	--semantic-success	#2EA043
警告	--semantic-warning	#D29922
危险	--semantic-danger	#F85149
信息	--semantic-info	#2F81F7
假设	--semantic-assumed	#D29922
冲突-BLOCK	--conflict-block	#F85149
冲突-WARN	--conflict-warn	#D29922
冲突-INFO	--conflict-info	#2F81F7
2.1.7 输入项状态色（P1 输入清单）
状态	值
NOT_STARTED	#5A6773
IN_PROGRESS	#E3B341
VERIFIED	#2EA043
ASSUMED	#D29922
NOT_APPLICABLE	#484F58（斜体）
2.2 字体
用途	字体栈
UI	Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif
等宽	"JetBrains Mono", "SFMono-Regular", Consolas, monospace
中文	"Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif
强制规则：

所有数值、单位、位号、哈希、管道号、设备位号、Rev、doc_no 使用等宽字体。

所有中文正文使用中文栈。

禁止使用衬线字体。

字号：

层级	字号/行高	字重	用途
Display	20/28	600	页面主标题
H1	16/24	600	面板标题
H2	14/20	600	分组标题
Body	13/20	400	正文、表单
Table	12/18	400	表格、列表
Caption	11/16	400	标注、单位、时间
Mono	12/18	400	数值、位号、哈希
2.3 间距
基准 4px。

令牌	值
--space-1	4px
--space-2	8px
--space-3	12px
--space-4	16px
--space-5	24px
--space-6	32px
--space-7	48px
2.4 圆角
工程工具偏直角。

令牌	值	用途
--radius-sm	2px	标签、按钮、输入框
--radius-md	4px	卡片、面板
--radius-lg	6px	弹层（慎用）
--radius-full	999px	仅状态点、头像
2.5 阴影
深色主题下阴影弱化，主要靠边框区分层级。

令牌	值
--shadow-panel	0 1px 0 rgba(255,255,255,0.03) inset
--shadow-elevated	0 8px 24px rgba(0,0,0,0.5)
--shadow-focus	0 0 0 2px rgba(0,180,216,0.4)
2.6 网格
页面背景可选 8px 网格线（--grid-line: rgba(255,255,255,0.02)），仅在计算模块工作区启用，作为“工程制图”氛围，不影响可读性。

表格行高 32px（紧凑）/ 40px（标准）/ 48px（宽松），默认紧凑。

表头高度 36px，固定。

2.7 图标
使用 @ant-design/icons。

尺寸：14px（表格内）/ 16px（按钮）/ 20px（导航）。

状态图标固定映射见 §4.1。

禁止使用装饰性图标、表情符号。

2.8 动效
场景	时长	缓动
悬浮/聚焦	120ms	ease-out
抽屉/弹层	200ms	cubic-bezier(0.4,0,0.2,1)
状态变化高亮	400ms	一次性脉冲
计算进度	持续	线性
禁止：视差、粒子、渐变流动、霓虹发光。

3. 布局与导航
3.1 应用骨架
text
┌──────────────────────────────────────────────────────────────────────┐
│  TopBar (48px)                                                       │
│  [Logo] [项目切换▾] [工作区▾] [单位制▾] [搜索] [通知•] [AI] [用户▾]  │
├────────────┬─────────────────────────────────────────────────────────┤
│            │  PageHeader (56px)                                       │
│  SideNav   │  [面包屑] 页面标题          [状态徽章] [操作区]          │
│  (240px    ├─────────────────────────────────────────────────────────┤
│   可折叠   │                                                          │
│   至 56px) │  Content                                                 │
│            │                                                          │
│            │                                                          │
│            ├─────────────────────────────────────────────────────────┤
│            │  StatusBar (28px)                                        │
│            │  [记录哈希] [版本] [保存状态] [最后更新] [连接状态]      │
└────────────┴─────────────────────────────────────────────────────────┘
3.2 TopBar
元素	行为
Logo	点击回项目总览
项目切换	下拉，显示最近项目 + 搜索
工作区切换	FORMAL 绿标 / PERSONAL 灰标 / TEMPORARY 灰斜体；切换后全局刷新。⚠️ **候选口径（批 A3 · V2.26）**：= **项目自带的正式工作区**（`GET /projects/{id}` 的 `workspace_id`）∪ **我自己拥有且挂该项目下的工作区**（`GET /workspaces` · 只列 `ACTIVE`）⇒ ⇒ ⇒ **非 admin 也能拿到别人建的项目的工作区**（`GET /workspaces` 对非 admin 只列自己拥有的）⇒ ⇒ ⇒ **别人的 PERSONAL / TEMPORARY 不列**（口径，不是缺陷）⇒ ⇒ ⇒ **无候选 ⇒ 不渲染该下拉**（不是渲染空框）⇒ ⇒ ⇒ 切换后**所有按 `workspace_id` 发请求的页面立即改用新值**（不重启、不定格）
单位制	显示当前单位制，只读（在 PMS 中修改）
全局搜索	位号 / 物流号 / 管道号 / 设备位号；结果分组
通知	未读数红点；点击打开通知中心抽屉
AI	打开 AI 助手抽屉（P10 预留，先禁用并提示）
用户	用户名 + 角色标签；菜单：个人设置 / 切换主题 / 登出
门禁：非 FORMAL 工作区时，TopBar 显示橙色横幅“试算工作区 · 数据不可签署”。
编辑锁：Redis 不可用时（锁接口返回 degraded=true），TopBar 显示橙色横幅，
文案**取后端 message 原文**，前端不改写、不自行拼接（见 §6.21 P9A-LCK-004）。

3.3 SideNav
按 P 阶段分组，可折叠。默认展开当前模块所属分组。

text
▾ 项目中心
   总览
   输入清单
   BEDD
▾ 基础数据
   物流 (SIM)
   物性库 (COMMON)
   管道等级 (PIPE_CLASS)
▾ 计算模块
   闪蒸 (FLASH)
   管道 (PIPE)
   管网 (PIPE_NET)
   机泵 (PUMP)
   容器 (VESSEL)
   分离设备 (SEP_EQUIP)
   安全阀 (PSV)
   换热器 (HEAT)
   调节阀 (CV)
   节流装置 (RESTRICTION)
   火炬系统 (FLARE_SYS)
   冷却塔 (COOL_TOWER)
   湿空气 (PSYCHRO)
   明渠 (OPEN_CHANNEL)
▾ 集成
   设备表 (EQUIP_LIST)
   公用工程 (UTIL)
   复用设备库 (EQUIP_LIB)
   供应商数据
▾ 交付物
   交付物
   变更单
   报表
   报表构建器
▾ 配置 (CONFIG)
   项目模板
   公式
   经验系数
   模板文件
   标准数据库
   复用设备库
▾ 系统
   用户管理
   建项目
   角色权限
   审计日志
   AI 配置
   系统参数
权限：菜单项按权限隐藏；无权限分组整个隐藏。

徽章：模块名后显示待办数（如 管道 (PIPE) •3）。

3.4 PageHeader
左侧：面包屑 + 页面标题 + 状态徽章。
右侧：操作区，按优先级从右到左排列。

操作按钮规范：

主操作：实心，--accent-primary

次操作：描边

危险操作：红色描边，二次确认

门禁操作：禁用 + Tooltip 说明原因

3.5 StatusBar
固定在内容区底部，等宽字体，显示当前记录上下文：

text
record_hash: a3f9...c21e │ Rev: B │ 保存: 已保存 14:32:08 │ 公式版本: F-REV-2026-03 │ 连接: 正常
点击哈希复制完整值；点击公式版本跳转 CONFIG 对应版本。

3.6 响应式
目标分辨率 ≥ 1920×1080。

最低支持 1366×768：SideNav 自动折叠，表格允许横向滚动。

不支持移动端。

4. 路由表
text
/login
/workspaces
/projects
/projects/:projectId/overview
/projects/:projectId/checklist
/projects/:projectId/pms/bedd
/projects/:projectId/sim/streams
/projects/:projectId/sim/streams/:streamId
/projects/:projectId/sim/import
/projects/:projectId/common/materials
/projects/:projectId/pipe-classes
/projects/:projectId/pipes
/projects/:projectId/pipes/:pipeId
/projects/:projectId/pipe-net
/projects/:projectId/pipe-net/:netId
/projects/:projectId/pumps
/projects/:projectId/pumps/:pumpId
/projects/:projectId/vessels
/projects/:projectId/vessels/:vesselId
/projects/:projectId/sep-equip
/projects/:projectId/psv
/projects/:projectId/psv/:psvId
/projects/:projectId/heat
/projects/:projectId/heat/:heatId
/projects/:projectId/cv
/projects/:projectId/cv/:cvId
/projects/:projectId/restriction
/projects/:projectId/flare
/projects/:projectId/cool-tower
/projects/:projectId/psychro
/projects/:projectId/open-channel
/projects/:projectId/flash
/projects/:projectId/flash/:flashId
/projects/:projectId/equip-list
/projects/:projectId/equip-list/:equipId
/projects/:projectId/util
/projects/:projectId/equip-lib
/projects/:projectId/supplier-data
/projects/:projectId/deliverables
/projects/:projectId/deliverables/:deliverableId
/projects/:projectId/change-notices
/projects/:projectId/change-notices/:noticeId
/projects/:projectId/lineage
/projects/:projectId/notifications
/config/assets
/config/project-templates
/config/formulas
/config/formulas/:formulaId
/config/coefficients
/config/templates
/config/standard-db
/config/pipe-classes
/config/equip-lib
/admin/users
/admin/roles
/admin/audit
/admin/ai
/admin/settings
/reports
/reports/builder
/reports/builder/:reportDefId
/ai/assistant
路由守卫：

未登录 → /login

无项目权限 → 项目选择页

无模块权限 → 403 页

非 FORMAL + 访问交付物/变更单路由 → 403 页并提示“试算工作区不支持”

5. 权限与门禁
5.1 权限组件
tsx
<Can permission="PIPE.CALCULATE">
  <Button>计算</Button>
</Can>
无权限时：

场景	表现
主操作按钮	禁用 + Tooltip 原因
菜单项	隐藏
页面	403 页
表格列	隐藏
权限码从 OpenAPI x-permission 读取，前端不硬编码。

5.2 状态门禁
记录编辑权限由 sign_status 决定：

状态	可编辑	可批注	可签署	可弃用
DRAFT	设计	全部	—	设计
IN_APPROVAL	否	当前步骤	当前步骤	—
CHECKED	否	全部	—	设计/项目负责人
CHECK_REJECTED	设计	全部	—	—
STALE	否（只读）	全部	—	—
CHANGE_PENDING	设计	全部	批准链	—
CHANGED	否	全部	撤销链	—
REVERSAL_PENDING	否	全部	撤销批准链	—
OBSOLETE	否	查看	—	—
STALE 状态下整个表单只读，顶部橙色横幅：

text
⚠ 上游数据已变更，当前结果可能失效。请确认重算后再提交。
5.3 工作区门禁
操作	FORMAL	PERSONAL	TEMPORARY
编辑数据	✅	✅	✅
提交批准	✅	❌ 403	❌ 403
创建交付物	✅	❌ 403	❌ 403
创建变更单	✅	❌ 403	❌ 403
签署	✅	❌	❌
导入正式项目	—	✅	✅
非 FORMAL 时，PageHeader 操作区仅保留“保存”“导入正式项目”。

5.4 物流引用门禁
引用物流时：

物流状态	前端表现
DRAFT	下拉中置灰，Tooltip“物流未校对”
IN_APPROVAL	下拉中置灰，Tooltip“物流校对中”
CHECKED	可选
OBSOLETE	置灰
后端 403 为兜底。

5.5 参与人员门禁
项目下的每一块工作（工作集）有指定的参与人员与签署职责。参与人员在项目开始前由
项目负责人指定，只有被指定的人员才能在该工作集上创建、审阅、签署相关内容。
依据：ADR-0050。

5.5.1 两种角色口径（前端不要混用）
全局角色	组织职务，多个。例：DESIGNER / CHECKER / REVIEWER / APPROVER / PROCESS_CONTROLLER / SYSTEM_ADMIN / VIEWER / DATA_ADMIN。用于菜单、页面级权限（§5.1）。
签署职责	工作集内具体要干的职能。形如 Project- 前缀 + 全局角色名（Project-DESIGNER / Project-REVIEWER / …）。用于本节门禁。
两者的关系	每个全局角色有「可被授予的签署职责」集合（资格集），可配置。前端从接口读，不要在前端硬编码任何一张清单。
⚠️ 前端不得自行推导「某角色能不能审阅」—— 能力（可创建 / 可审阅）是后端配置项，由接口下发。

5.5.2 门禁三条
工作集	门	判定
任一	可创建	该用户在此项目此工作集被授予的职责，其对应的全局角色具备「可创建」能力
任一	可审阅	同上，「可审阅」能力
任一	可签署	该用户在此项目此工作集被授予的签署职责，等于该步骤要求的职责
未指定参与人员	全部	该项目此工作集尚无任何参与人员 → 一律不可创建 / 审阅 / 签署

5.5.3 未参与时的前端表现
沿用 §5.1 的形态：

场景	表现
主操作按钮（计算 / 保存 / 提交批准 / 签署）	禁用 + Tooltip 说明原因
列表页	仍可读（可见性由项目访问权决定，与参与人员无关）
页面直达	403 页
原因文案	「你不是本项目「管径核算」工作集的参与人员」/「本项目「管径核算」尚未指定参与人员」
后端 403 为兜底。

⚠️ 与 §5.2 状态门禁的叠加：§5.2 判的是记录态（DRAFT / IN_APPROVAL / …），
本节判的是项目内分工。两道门**同时**满足才放行 —— 前端不得用其中一个的结论代替另一个。

5.5.4 项目两态
项目状态	含义	前端表现
DRAFT	准备中：正在指定参与人员，尚未开工	可进入项目、可查看；创建 / 审阅 / 签署按钮禁用 + Tooltip「项目尚未开始」；参与人员指定入口可用
ACTIVE	进行中	正常
项目负责人可见「指定参与人员」入口（仅此角色）。该工作集一旦有产出，人员指定即锁定 —— UI 置灰 + Tooltip「该工作集已有产出，人员不可再调整」。

5.5.5 错误码
错误码	HTTP	含义	前端
PROJECT_TASK_NOT_ASSIGNED	403	该项目此工作集尚未指定参与人员	禁用 + Tooltip
PARTICIPANT_NOT_ASSIGNED	403	你不是该工作集的参与人员	禁用 + Tooltip
PROJECT_NOT_STARTED	409	项目处于 DRAFT，尚未开始	禁用 + Tooltip
PARTICIPANTS_LOCKED	409	该工作集已有产出，人员指定已锁定	置灰 + Tooltip
QUALIFICATION_NOT_MET	403	所授职责超出该用户的全局角色资格上限	提示（通常只出现在指定端点的错误里）
ERROR	后端 403 为兜底，前端按 code 分支，不解析 message 文本。

6. 跨模块核心组件
6.1 StateBadge
用途：显示记录/交付物状态。

Props：

ts
interface StateBadgeProps {
  status: RecordSignStatus | DeliverableStatus | StreamSignStatus;
  size?: 'sm' | 'md';
  showIcon?: boolean;   // default true
  showStep?: boolean;   // IN_APPROVAL 时显示 Step n/N
  step?: number;
  depth?: number;
}
渲染：

text
[● CHECKED]                    // sm
[● IN_APPROVAL · Step 2/3]     // md, showStep
样式：

高度：sm 20px / md 24px

圆角：--radius-sm

背景：状态色 -subtle

文字：状态色

左侧 6px 圆点：状态色实心

状态字典（9 态）：

value	label	icon	color
DRAFT	草稿	EditOutlined	state-draft
IN_APPROVAL	批准中	LoadingOutlined	state-in-approval
CHECKED	已批准	CheckCircleOutlined	state-checked
CHECK_REJECTED	已退回	CloseCircleOutlined	state-check-rejected
STALE	数据存疑	WarningOutlined	state-stale
CHANGE_PENDING	变更中	EditOutlined	state-change-pending
CHANGED	已变更	SwapOutlined	state-changed
REVERSAL_PENDING	撤销中	UndoOutlined	state-reversal-pending
OBSOLETE	已作废	StopOutlined	state-obsolete
模块激活子集：

P3 模块（SIM）：DRAFT / IN_APPROVAL / CHECKED / OBSOLETE

P4+ 模块：9 态全集

未激活状态不出现在下拉、过滤器、迁移按钮中。

6.2 ApprovalStepBar
用途：显示批准链进度。

Props：

ts
interface ApprovalStepBarProps {
  currentStep: number;
  totalSteps: number;
  role: string;
  steps: Array<{
    step: number;
    role: string;
    roleLabel: string;
    approver?: string;
    approvedAt?: string;
    decision?: 'APPROVED' | 'REJECTED';
  }>;
}
渲染：

text
①校核 ✓ ── ②审核 ● ── ③审定 ○
当前步骤脉冲高亮；已完成绿色；未开始灰色；退回红色。

6.3 操作按钮组 RecordActions
按状态渲染：

状态	按钮
DRAFT	提交批准 / 保存 / 弃用
IN_APPROVAL	通过 / 退回（当前步骤角色）
CHECKED	变更申请 / 弃用 / 创建交付物
CHECK_REJECTED	修改 / 重新提交
STALE	确认并重算 / 手动调整 / 查看变更详情
CHANGE_PENDING	保存 / 提交变更批准 / 放弃变更
CHANGED	发起撤销 / 关闭凭证
REVERSAL_PENDING	撤销批准 / 撤销驳回
OBSOLETE	只读
按钮权限由 Can 包裹。

⚠️ **2026-10-26 修订登记（P9A-DLV-011 · 2026-10-26 二次更正）**：
本表的**三个按钮与后端三个端点是**一一对应**的，实现照此落地：

| UI-SPEC 按钮 | 状态 | 后端端点 | 状态迁移 |
|---|---|---|---|
| 变更申请 | CHECKED | `POST /records/{module}/{id}/initiate-change` | CHECKED → CHANGE_PENDING |
| 提交变更批准 | CHANGE_PENDING | `POST /records/{module}/{id}/apply-change` | CHANGE_PENDING → CHANGED |
| 关闭凭证 | CHANGED | `POST /records/{module}/{id}/change-notice` | 建变更单（3 级矩阵签署） |

⚠️ **二次更正的缘由**：本登记**第一次**写成「『变更申请』按钮应挂到 CHANGED
态」—— **那是错的**（把「变更申请 = 建变更单」搞混了）。真相是：
「变更申请」= **发起变更**（CHECKED 态，本表本来就对），而**建变更单**对应
本表 CHANGED 行已有的「**关闭凭证**」⇒ **本表不需要改**。
⚠️ 唯一真需要登记的是**名字**：`CHANGE_PENDING` 态的「提交变更批准」对应后端
`apply-change`（CHANGE_PENDING → CHANGED = 「校核完成，等变更单关闭」）
—— 「批准」二字易读成「批准变更」⇒ 前端实现改用后端语义命名
「**提交变更完成**」，UI-SPEC 的措辞留待下次修订。
⚠️ 另：`CHANGED` 态的「发起撤销」对应 `POST /records/{module}/{id}/request-reversal`
（CHANGED → REVERSAL_PENDING）—— 已有端点，本次未做前端入口。

⚠️ **2026-10-27 修订登记（变更单的「作废」入口 · TODO-085 之后的前端接线项）**：
`CHANGED` 态的行**只给一个**按钮（沿用本表「按状态渲染」的口径）⇒ 但**弹窗**
按「这张记录当前有没有**开着**的变更单」分成两种：

| 情形 | 弹窗 | 后端 |
|---|---|---|
| 没有开着的变更单 | 「创建变更单」表单（变更类型 + 原因） | `POST /records/{module}/{id}/change-notice` |
| **已有**开着的变更单 | 「**作废**变更单」表单（作废理由必填）+ 提示已有单号 | `POST /records/{module}/{id}/change-notice/cancel` |

⚠️ **为什么需要先查一次**：记录状态**看不出来**有没有开着的变更单（两种情况
记录都是 CHANGED）⇒ 弹窗打开时先 `GET /records/{module}/{id}/change-notice`
（**新增读口**，返回 `has_open_notice`）⇒ 查询**只在打开弹窗时**发（不是每行
渲染时发）⇒ 列表页不会有 N+1 请求。
⚠️ 「作废」= 作废**单据**（`sign_status = OBSOLETE`）⇒ **记录不动**（仍
CHANGED）⇒ 作废后可以另起一张。

⚠️ **2026-10-27 修订登记（P9B-2 · T2 · R-17 · TODO-054 ——「送审选角色」取消）**：
本节 `DRAFT` 行的「提交批准」**没有角色选择器** ⇒ 批准链由**后端**从**项目
绑定的 `module='RECORD'` 签署矩阵**推导 ⇒ `POST /records/{module}/{id}/submit-approval`
的请求体**只收** `{reason?}`（**不再收** `approval_role` / `approval_depth`）。

| 情形 | 前端表现 | 后端 |
|---|---|---|
| 项目**没绑** RECORD 矩阵 | 送审按钮**禁用** + Tooltip「项目未绑定记录级签署矩阵」 | **422** `RECORD_APPROVAL_MATRIX_NOT_BOUND` |
| 矩阵**任一步**的角色 == 当前用户 | 送审按钮**禁用** + Tooltip 写明原因 | **403** `APPROVAL_SELF_REVIEW_FORBIDDEN` |
| 正常 | 送审按钮可用，**无角色下拉** | 200 |

⚠️ **「IN_APPROVAL」行的「通过 / 退回（当前步骤角色）」**仍成立 ⇒ 但「当前步骤
角色」现在由**矩阵**给出 ⇒ 中间步骤批完后后端把 `approval_role` **推进到链上
下一步的角色** ⇒ 前端的按钮可用性**跟着 `record.approval_role` 走**。
⚠️ **`PASS_CHECK` / `REJECT_CHECK` 的角色集新增 REVIEWER**（后端
`TRANSITION_ROLES`）—— 内置记录级矩阵（CHECKER→REVIEWER→APPROVER）的第 2 步
是 REVIEWER，不加则第 2 步**谁也批不了**（前端 meta 驱动也会禁用按钮）。
⚠️ **§12.4 修订记录**同步登记了本次**契约破坏性变更**。

6.4 HashBadge
用途：显示 record_hash。

Props：

ts
interface HashBadgeProps {
  hash: string;
  label?: string;
  copyable?: boolean;  // default true
}
渲染：

text
hash: a3f9…c21e  [复制]
等宽字体

短哈希：前 4 + … + 后 4

悬浮显示完整 64 位

点击复制完整值

哈希不匹配时红色

6.5 SnapshotDrawer
用途：查看变更前快照。

内容：

快照时间

快照人

触发原因（STALE / CHANGE_PENDING）

快照数据（只读 JSON 树）

与当前值 diff 视图

按钮：恢复（仅撤销/放弃路径可用）

6.6 LineageGraph
用途：数据血缘可视化。

节点类型：

类型	形状	颜色
物流	圆角矩形	蓝
状态点	小圆	青
设备	六边形	紫
计算记录	矩形	绿
交付物	文档形	橙
假设节点	矩形 + 橙色描边	橙
边类型：

类型	样式
引用	实线
公式计算	虚线
手动覆盖	点线
估算	点划线
DEVICE_TRANSFORMATION	粗实线 + 设备标签
交互：

滚轮缩放

拖拽平移

点击节点：右侧详情面板

双击节点：跳转对应记录

工具栏：向上追溯 / 向下追溯 / 居中 / 导出 PNG

哈希不匹配边：红色高亮

图例：左上角固定。

6.7 ChangeImpactPanel
用途：变更影响分析。

布局：

text
┌─────────────────────────────────────────────┐
│ ⚠ 上游数据已变更                              │
│ 变更源: 物流 S-101 · 流量 50 → 60 m³/h        │
│ 变更人: 张三 · 2026-09-15 14:32              │
├─────────────────────────────────────────────┤
│ 受影响记录 (3)                               │
│ ┌─────────────────────────────────────────┐ │
│ │ ● PIPE  P-101  压降结果    [确认重算]    │ │
│ │ ● PUMP  PU-101 扬程结果    [确认重算]    │ │
│ │ ● UTIL  电耗汇总           [确认重算]    │ │
│ └─────────────────────────────────────────┘ │
├─────────────────────────────────────────────┤
│ [批量确认重算]  [全部暂不处理]                │
└─────────────────────────────────────────────┘
受影响行橙色左边框 + 警告图标。

6.7.1 变更影响的「确认」动作（P9A-CIA-001 / P9A-CIA-002）
STALE 记录（上游变更导致本记录结论待复核）有两种结法：

系统判定（默认）	POST /api/v1/change-impact/{record_type}/{record_id}/confirm
后端按哈希比对分流，两条分支一处都不许前端自己判：
结果不变	→ 记录回 CHECKED，**免凭证**（不必重新签署）
结果变化	→ 记录进 CHANGE_PENDING，**要求重新签署**
人工判定	POST /api/v1/change-impact/{record_type}/{record_id}/manual-adjust
body {decision: "NO_CHANGE"|"CHANGED", reason: "…"}
人工覆盖系统判定 ⇒ **限权**（NO_CHANGE 需 CHECKER/SYSTEM_ADMIN）+ **审计**（含 reason）。

⚠️ **两个端点不可合并**：confirm 是系统判定，manual-adjust 是人工判定。
⚠️ 人工判定的 reason **必填**（空 ⇒ 422）—— 人工判定必须有据可查。
⚠️ 按钮文案随响应的 decision 分流（NO_CHANGE ⇒「确认：结果未变」；
CHANGED ⇒「确认：结果已变」+ 提示「须重新签署」）。
⚠️ **不得自动重试**（会无限循环覆盖）。
⚠️ record_type 用 `RECORD_TYPE_REGISTRY` 的**键**（`PipingResult` / `CostEstResult` /
`CoolingTowerResult` / `PsychroResult` …）—— **与 /locks、/records 同一套**
（V2.0 归一，原来的「类名 vs 表名」分叉已消除，见 TODO-060）。
✅ **键 == 类名**（V2.0 补 · TODO-055 · 2026-12-12）：`RECORD_TYPE_REGISTRY` 的
22 个键**全部**等于对应 ORM 类的类名 ⇒ ⇒ ⇒ 前端**可以**用「类名」反推该传什么
⇒ ⇒ ⇒ 且那 5 个旧 snake_case 键（`cv_result` / `restriction_result` /
`flare_system_result` / `cooling_tower_result` / `psychro_result`）**已作废**
（**不留别名** ⇒ 传旧键 ⇒ 404）。
⚠️ OpenAPI 的 `{record_type}` 参数带 `enum`（`/locks` 三个端点已带）⇒ 取值以
生成的 `api.d.ts` 为准。

6.8 InputChecklistPanel
用途：输入清单仪表盘。

顶部统计：

text
完成 42/58  ████████████░░░░  72%
REQUIRED 38/40  CONDITIONAL 4/8  OPTIONAL 0/10
假设 3  未验证 5
列表列：

列	说明
模块	PMS/SIM/PIPE...
输入项	名称
分类	REQUIRED/CONDITIONAL/OPTIONAL
当前值	等宽
单位	
来源	SIM导入/标准库/手动/假设/默认值
状态	颜色标签
验证人	
操作	编辑/验证
筛选：按状态、模块、分类。

假设数据清单：可展开，列出所有 ASSUMED 项及理由。

6.9 WorkspaceSwitcher
下拉项：

text
● 正式项目 · 炼油项目 A          [FORMAL]
○ 我的工作区 · 张三               [PERSONAL]
○ 临时试算 · 2026-09-15           [TEMPORARY]
选择 PERSONAL/TEMPORARY 后：

TopBar 橙色横幅

交付物/变更单菜单隐藏

记录操作区仅保留保存

6.10 ConflictResolver
用途：SIM 物性冲突展示。

三级：

级别	颜色	行为
BLOCK	红	阻止保存，必须处理
WARN	黄	提示，可继续
INFO	蓝	提示
卡片：

text
[BLOCK] 分子量冲突
  用户输入: 58.12 kg/kmol
  计算值:   58.08 kg/kmol
  偏差: 0.07%
  [采用用户值] [采用计算值]
字段优先级：

用户值优先：物性类

计算值优先：molecular_weight / total_mass_flow / total_molar_flow

6.11 AssumedDataMarker
用途：假设数据标识。

渲染：字段旁橙色三角 △

Tooltip：

text
该结果基于假设输入：
年平均气温 = 17.2 °C
来源：默认值
签署确认：签署弹窗顶部显示假设数据清单，必须勾选“已知悉并接受上述假设数据”。

6.12 NumericCell
用途：数值单元格统一渲染。

Props：

ts
interface NumericCellProps {
  value: number | null;
  unit?: string;
  precision?: number;       // 有效数字，默认 6
  precisionType?: 'significant' | 'decimal';
  align?: 'left' | 'right'; // default right
  status?: 'normal' | 'assumed' | 'stale' | 'conflict';
  monospace?: boolean;      // default true
}
渲染：

text
  1.23457e+05  kPa
规则：

默认 6 位有效数字

货币 2 位小数

单位小一号，次要色

null 显示 —

假设：橙色三角

存疑：橙色文字

冲突：红色文字

6.13 UnitLabel
用途：单位展示。

小一号（11px）

次要色

不换行

与数值间距 4px

6.14 EmptyState
用途：空状态。

text
┌─────────────────────┐
│      [图标]         │
│   暂无管道记录       │
│  点击"新建"开始      │
│   [新建管道]        │
└─────────────────────┘
禁止使用插画，使用线性图标。

6.15 LoadingState
表格：骨架屏，3 行

面板：居中 Spin

计算：进度条 + 取消按钮

长任务：后台计算提示 + 可切换模块

6.16 ErrorState
text
┌─────────────────────────────┐
│  [错误图标]                  │
│  加载失败                    │
│  错误码: PCS-4031            │
│  物流未校对，不可引用         │
│  [重试]  [查看详情]          │
└─────────────────────────────┘
错误码必须显示，便于排障。

6.17 DiffViewer
用途：版本对比、快照对比。

左旧右新

字段级 diff

数值：变化高亮

公式：数学表达式 diff

表格：行列 diff

6.18 RevTimeline
用途：交付物 Rev 历史。

text
● Rev C  2026-09-15 14:30  ISSUED_FOR_CONSTRUCTION
│  签署: 校核 李四 ✓ · 审核 王五 ✓ · 审定 赵六 ✓
│  快照: a3f9…c21e  [查看]
● Rev B  2026-09-10 09:15  ISSUED_FOR_REVIEW  [AFFECTED]
│  ...
● Rev A  2026-09-01 10:00  ISSUED_FOR_DESIGN
AFFECTED 标记红色。

6.19 SignatureMatrix
用途：签署矩阵渲染。

列数随矩阵动态

每列显示角色 + 签署状态

已签署显示姓名 + 时间 + 哈希

代录显示“（代录：X）”

当前待签列脉冲高亮

6.20 NotificationCenter
抽屉，右侧滑出，宽 420px。

分组：待办 / 变更 / 系统 / 全部

消息结构：

text
[变更] 物流 S-101 流量已变更
       影响 3 条下游记录
       2026-09-15 14:32
       [查看]
未读左侧蓝点。

⚠️ **P9A-NOT-001/003/004（2026-10-21 补写，此前欠账）**：抽屉的数据**绑定契约**，
不绑定自造形状。
- 列表源 `GET /api/v1/notifications`（`after` = 断线前最后见到的时刻，
  `limit` ≤ 200）⇒ 响应 `{items: NotificationItemResponse[], unread_count: number}`。
- 单条字段（**逐字取契约**）：`notification_id` / `kind` / `title` / `body` /
  `created_at` / `read_at`（null = 未读）/ `detail`（`NotificationDetail`，可空；
  字段级 schema，**不是**自由 dict）。
- 未读判定 = **`read_at` 为 null**，不是自造的 `unread` 布尔。
- 铃铛红点数字 = 响应的 **`unread_count`**（**不是**前端自己数 `items` ——
  列表是分页的，数出来的不是未读总数）。
- `kind` 四值（`NotificationKind`）：`SIGN_COMPLETED` / `STEP_RETURNED` /
  `PROXY_RECORDED` / `CHANGE_NOTICE_APPROVED`。
  ⚠️ **不得**把 `kind` 映射成「变更 / 待办 / 系统」三档自造分类 ——
  后端只有这四值，分类是**前端呈现**，不是后端词表。
- 标已读 `PUT /api/v1/notifications/{notification_id}/read`（**幂等**）⇒
  标读后**重新拉列表**，不要就地改本地 `read_at`。
- 通知**只保留 30 天**（P9A-NOT-004，ARQ 清理）⇒ 前端**不得**承诺「历史全部可查」，
  也不得把「翻不到旧通知」当成 bug。
- 四个分组的**数据来源**（V1.0 只锁了分组名，没锁来源；P9A 交付了两个来源，
  此处补齐）：

| 分组 | 数据源 |
|---|---|
| 待办 | `GET /todos`（§6.22）—— **不是**通知 |
| 变更 | 通知中 `kind = CHANGE_NOTICE_APPROVED` |
| 系统 | 通知中其余三种 `kind`（签署完成 / 退回 / 代录已录） |
| 全部 | 全部**通知**（**不含**待办 —— 待办是另一种东西） |

⚠️ **四个分组的条数互不相加**：待办来自另一个来源 ⇒ 「全部」的计数**只是
通知数**，不是「通知 + 待办」。标签带条数：`待办（2）` / `变更（1）` /
`系统（4）` / `全部`（后者的红点数字 = 响应的 `unread_count`）。


6.21 EditLockIndicator
进入可编辑记录的详情页时取一把编辑锁。编辑锁是**体验层**：让人知道「谁在改」，
**不是**保存成功的保证（保存冲突由后端的 record_hash 比对裁定，见 P9A-4 D2 契约）。
本节对应 P9A-LCK-001~005（依据 ADR-0048）。

P9A-LCK-001 取锁
进入编辑态 ⇒ POST /api/v1/locks/{record_type}/{record_id}/acquire
（record_type = `RECORD_TYPE_REGISTRY` 的**键** = **类名**，如 `CostEstResult` /
`CoolingTowerResult` / `PsychroResult` —— **不是**表名 `cost_est_results`）。
⚠️ 未登记的取值 ⇒ **404**（V2.0 起 `/locks` 会校验；原先不校验 ⇒ 前端传错拼写会
200 成功、锁写进一个**没人读**的命名空间 ⇒ 两个人能同时编辑同一条记录）。

后端响应	前端表现
200 + success=true	拿到锁 ⇒ 表单可编辑
200 + degraded=true	Redis 不可用 ⇒ 按 P9A-LCK-004 处理（表单仍可编辑）
409 + success=false	**他人持锁** ⇒ 表单整体只读，顶部显示
「{holder.username 或 holder.user_id} 正在编辑（{holder.acquired_at 相对时间}）」，
禁用保存按钮，Tooltip 写同一句。⚠️ 后端返回 holder 原文，前端不猜、不缓存。

P9A-LCK-002 心跳
拿到锁后每 60s 调一次 POST /api/v1/locks/{record_type}/{record_id}/renew。

后端响应	前端表现
200 + success=true	继续编辑
409	锁已失效（被抢走或已过期）⇒ 表单转只读，提示「编辑锁已失效，请重新进入编辑」。
⚠️ **不得**自动重试续期（重试仍是 409，且会把失效事实掩盖成网络抖动）。
⚠️ 页面关闭**不**要求显式 release —— 30min TTL 会自动回收（ADR-0048 §③）。
正常离开页面可调 release（仅持有者成功）。

P9A-LCK-003 只读化的边界
他人持锁时**只**禁用保存，不阻断浏览、复制、查看哈希。
⚠️ 禁用原因写「谁在改」，**不写「无权限」** —— 这是并发提示，不是权限问题
（把两者混同会让用户去找管理员，而真正该做的是等一下）。

P9A-LCK-004 降级横幅
后端返回 degraded=true ⇒ TopBar 橙色横幅，文案**取后端 message 原文**：

text
锁服务不可用，保存时可能冲突；本次编辑无冲突检测

⚠️ 「；本次编辑无冲突检测」这半句由后端按**该表的保存路径是否已接上冲突检测**
决定（ADR-0048 §⑤）。前端**不得**自行拼接、不得降级成一句全局提示 ——
用户在无保护状态下编辑，**必须知道**。
⚠️ 横幅**不阻断**编辑（放行的是体验，拦住并发的是 DB 层）。

P9A-LCK-005 与保存冲突的分工
前端**不得**把「我拿到了锁」当作「保存一定成功」。
保存时后端可能返回 409（record_hash 比对出的真冲突），契约见 P9A-4 D2：
弹窗必须显示「谁在什么时候改了什么字段」（changed_fields），并提供
「放弃我的修改 / 查看对方版本」两个出口。

P9A-LCK-006 保存请求必须带并发基线
可编辑记录的 PATCH 请求体**必须**带 expected_hash（客户端看到的 record_hash，
16 hex）；无 record_hash 令牌时另带 expected_updated_at。

text
PATCH /api/v1/cool-tower/results/{id}
{
  "duty_kw": 35.0,
  "expected_hash": "a3f9c21d…",        ← 必填
  "expected_updated_at": "2026-10-20T10:22:31+08:00"   ← 可选（第二档基线）
}

⚠️ **不带基线 ⇒ 409**（code=RECORD_EDIT_CONFLICT，basis=no_baseline）。
服务端无法判定并发，放行等于「保护可以不存在」。

409 响应体（仓库统一错误信封）：

text
{
  "code": "RECORD_EDIT_CONFLICT",
  "message": "该记录无法安全保存，请刷新后重新编辑",
  "detail": {
    "conflict": {
      "record_type": "CoolingTowerResult",
      "record_id": "…uuid…",
      "your_expected_hash": "…16 hex…",
      "current_hash": "…16 hex…",
      "changed_by": "…uuid… 或 null…",
      "changed_at": "… 或 null…",
      "basis": "record_hash | updated_at | no_baseline"
    }
  },
  "trace_id": "…"
}

⚠️ **前端按 basis 分流**（文案不同，动作不同）：

basis	文案	动作
record_hash	「{changed_by} 于 {changed_at} 修改了这条记录」	「查看差异」/「放弃我的修改并刷新」
updated_at	同上（只知道行被改过，不知道改了哪）	同上
no_baseline	「无法校验这条记录是否被他人修改」	「刷新后重试」/「联系管理员」

⚠️ **不得自动重试**（会无限循环覆盖，ADR-0048 §⑦）。
⚠️ changed_by / changed_at 为 null 时**不得**用 updated_at 冒充（ADR-0048 §⑦）。
「查看差异」靠审计里的 changed_fields（**字段名列表**，不是值）。

6.22 TodoPanel
用途：我的待办 —— **当前该签什么**。

依据 P9A-NOT-002（ADR-0049 §②）。待办**不落库**，每次查询由
「签署矩阵的当前步骤 × 当前用户角色」**实时计算** ⇒
真值永远是当前矩阵，不是某张快照。

数据源 `GET /api/v1/todos` ⇒ `{items: TodoResponse[], total: number}`，
单条字段（逐字取契约）：`deliverable_id` / `version_id` / `project_id` /
`step_order` / `step_role` / `title`。

列表列：
列	说明
交付物	`deliverable_id`（可带出名称由页面自取）
版本	`version_id`
步骤	`step_order`（第几步）
签署职责	`step_role`（该步要求的角色）
标题	`title`
操作	[去签署]

⚠️ **`total` 与 `items.length` 可能不等**（分页/上限）⇒ 计数用 `total`。
⚠️ **待办为空 ≠ 没有待办** —— 也可能是「当前用户在该项目内无签署职责」。
空态文案**不得**写「你没有待办」以外任何断言；越权过滤在服务端完成，
前端**不得**自行按项目过滤（会把「无权限」显示成「无待办」）。
⚠️ 待办**不含**通知 —— 通知在 §6.20 抽屉，两者**不得**合并成一个列表。

6.23 RealtimeStatus
用途：通知实时推送的状态与降级。

依据 P9A-NOT-005/006（ADR-0049 §⑤⑥）。

- 推送通道 `WS /api/v1/ws/notifications`
  （握手鉴权用 `?token=` 或 `Authorization: Bearer`）。
  服务端下行帧（**逐字取实现**）：
  `notification_id` / `recipient_id` / `kind` / `title` / `body` /
  `created_at` / `detail`；另有 `{"type":"pong"}`（客户端发 `{"type":"ping"}` 探活）。
- **真值是 `notifications` 表**，WS 只是及时性通道 ⇒
  「WS 推送成功」**不得**当成「通知已送达」（ADR-0049 §⑤ 约束 ①）。
  断线期间的消息只存在于表里 ⇒ **重连后拉 `GET /notifications?after=<last_seen>` 补齐**。
- 降级状态读 `GET /api/v1/health` 的 `realtime`（`ok` / `degraded`）
  与 `realtime_reason`（`redis_unavailable` / `redis_timeout` / `pubsub_error` / null）。
  ⚠️ `realtime` 检测的是 **pub/sub 可达性**，**不是** Redis 整体健康
  —— 排障时不得把它当「Redis 挂了」的判据。
  ⚠️ `realtime` **不得**用于 liveness / readiness 判定（Redis 挂了会触发重启循环）。
  ⚠️ 读 `/health` **不得**阻塞页面主路径；`/health` 现在已同步查库。
- 降级时的前端表现：`degraded` ⇒ 顶部横幅，文案**取 `realtime_reason` 的中文映射**，
  并**自动切轮询**（`GET /notifications` 定时拉取）⇒ 通知**仍然可达**，只是不再即时。
  ⚠️ 横幅**不阻断**任何操作；⚠️ **不得**显示「通知已关闭」之类断言 ——
  降级的是**及时性**，不是**可达性**。
- ⚠️ **不得**把「WS 推送成功」记成「用户已收到」。

6.24 WorkflowProgressPanel
用途：一条工作流的步骤进度（签署 / 变更单 / 代录客户批准）。

依据 P9A-OBS-001~004（ADR-0047）。

数据源 `GET /api/v1/workflow-progress/{workflow_type}/{workflow_id}`
- `{workflow_type}` ∈ `SIGN` / `CHANGE_NOTICE` / `CUSTOMER_APPROVAL_PROXY`
- `{workflow_id}` 多态：`SIGN` → **版本 ID**；其余 → **交付物 ID**
  ⇒ 前端**不得**假设它一定是交付物 ID（传错 ⇒ 404）。

响应 `WorkflowProgressResponse`：
`workflow_type` / `workflow_id` / `project_id` / `total` / `pending` /
`in_progress` / `completed` / `skipped` / `failed` / `items[]`；
单条 `WorkflowProgressItemResponse`：
`progress_id` / `step_order` / `step_role` / `step_status` /
`started_at` / `completed_at` / `assignee` / `result_hash`。

展示：
- 顶部统计条：待办 / 进行中 / 完成 / 跳过 / 失败 五计数（取响应同名字段）。
- 节点条：横轴 = `items` 按 `step_order` 升序；每节点显示
  `step_role` + `step_status` + `started_at` / `completed_at` +
  `assignee` + `result_hash`（HashBadge）。

五态（`step_status`）配色：
PENDING 灰 · IN_PROGRESS 蓝（脉冲）· COMPLETED 绿 · SKIPPED 灰虚线 · FAILED 红

⚠️ **五态不得归并成三态**：PENDING 与 SKIPPED 都是「没完成」，但一个是**还没开始**、
一个是**被跳过** ⇒ 合并后用户无法区分「还没排到我」和「这一步被跳过」。
⚠️ **不得显示百分比**：`total` 是**节点数**不是工作量 ⇒ 百分比是编造的。
⚠️ `items` 为空 ⇒ 空态「该工作流暂无步骤记录」，**不是**「0 步已完成」。
⚠️ **超时告警**（P9A-OBS-003 的消费点）：非终态且 `started_at` 距今超阈值 ⇒
  该节点标橙。阈值取后端/配置，**前端不得自造**。
⚠️ 观测层**保证「流程进度可信」，不保证「通知已送达」**（ADR-0049 §后果）⇒
  进度条显示 COMPLETED 而通知未到，是**已知行为不是错误**。
⚠️ **CHANGE_NOTICE 的写入点当前不可达**（`change_notice_service` 抛
  `NotImplementedError`，待 P9A-DLV-007）⇒ 该类型的面板**现在恒为空**，
  前端**不得**把空面板显示成「流程异常」。

7. 模块 UI 规格
7.1 登录页
布局：居中卡片，宽 380px。

元素：

Logo

标题“工艺专用综合计算软件”

用户名输入

密码输入

登录按钮

错误提示

开发/测试环境：显示角色下拉（Mock 认证）。

禁止：注册、找回密码、第三方登录。

⚠️ **停用用户的会话**（P9B-4 T0-B 之后）：用户被**停用**（`users.status =
DISABLED`）⇒ 其**在手 access token 立即失效** ⇒ **下一次请求**返回
**401 `USER_DISABLED`**（不需要等 token 过期，也不需要等 refresh）。
⇒ 前端按**普通 401** 处理（跳登录页）。

⚠️⚠️ **停用的覆盖面 = 全部**（P9B-4 评审 #16 · 用户裁决 2026-11-12）：
`401 USER_DISABLED` **不是**只有 actor 层那一条路径 ⇒ **两个入口都判**：

| 入口 | 覆盖的端点 |
|---|---|
| `current_actor` | 物流面等**全部**业务端点 |
| `current_user` | `GET /auth/me` + 6 个 `GET /meta/*` |

⇒ **`GET /auth/me` 对停用用户返 401**（前端的自查会话接口 ⇒ 不再返回
「会话有效」）⇒ **不**再有「僵尸会话」。
⚠️ **仍然成立的边界**：**角色变更**（升/降级）**不会立即生效**（`access`
token 不带 `tv`）⇒ 见 ADR-0046 §⑤。
⚠️ **长连接例外已消除**：通知 WebSocket（`/ws/notifications`）在**投递前复检**
账号状态 ⇒ 停用用户的连接**关掉**、不再收到推送（评审 #6）。

7.2 工作区页
列表：卡片或表格。

列	说明
名称	
类型	FORMAL/PERSONAL/TEMPORARY
所有者	
项目	
最后活跃	
保留天数	
操作	进入/导入/删除
7.3 项目列表
列	说明
项目编号	等宽
项目名称	
业主	
地点	
类型	
设计阶段	
单位制	
状态	
创建时间	
操作	进入
操作：新建项目、复制、归档。

7.4 项目总览
卡片区：

项目信息摘要

输入清单进度

待办

最近变更

模块完成度

模块完成度：横向条形图，按模块显示记录数 / 已批准数。

7.5 PMS / BEDD

项目创建向导（**4 步** · 2026-11-25 人裁）：

| 步 | 内容 | 端点 |
|---|---|---|
| 1 | **建项目**（基本信息 + 工作区 + 单位制）⇒ ⇒ **`status='DRAFT'`** | `POST /projects` |
| 2 | **项目人员**（加授权 + 项目内角色）| `POST /user-projects/grant` |
| 3 | **选模板**（**必选** ⇒ 不选不能继续）| `GET /project-templates` + `POST /projects/{id}/apply-template` |
| 4 | **确认** ⇒ ⇒ **`status` → `ACTIVE`** + 摘要 + 「**去项目录 BEDD**」| `PATCH /projects/{id}/status` |

⚠️ **BEDD 必须在项目建完后录**（2026-11-24 人裁）⇒ ⇒ ⇒ BEDD 是**项目的基本
依据文件** ⇒ ⇒ ⇒ 它在第 4 步之后 ⇒ ⇒ ⇒ 第 4 步给「去项目录 BEDD」的入口
（**深链**到 BEDD 页）⇒ ⇒ ⇒ ⇒ **不嵌** BEDD 表单 ⇒ ⇒ ⇒ ⇒ 不动 BEDD 页本身。

⚠️ **中间态**：第 2/3 步失败 ⇒ ⇒ ⇒ **保留已建项目**（`DRAFT`）⇒ ⇒ ⇒ 明确
告知「项目已创建（编号 X），但第 N 步未完成」+ 两个出口（**去项目页** /
**留在本页重试**）⇒ ⇒ ⇒ ⇒ **不引入删除能力**（本仓没有删除项目的端点）
⇒ ⇒ ⇒ ⇒ `DRAFT` 让弃单项目**可被识别**（运维一句 `status='DRAFT'`）。

⚠️ **向导不可重入**：`/wizard` 是「**新建**项目向导」⇒ ⇒ ⇒ 已建的项目不再
走向导 ⇒ ⇒ ⇒ 续做走**项目页**（PMS 页对 `DRAFT` 项目给「完成配置并激活」）。

⚠️ **入口在 admin 组**：`/wizard` 限 **SYSTEM_ADMIN**（第 1/2/3 步全是管理
动作）⇒ ⇒ ⇒ 非管理员**看不到入口**（而不是「进去才发现没权限」）。

BEDD 编辑：分组 Tab。

Tab	内容
气象	温度（最高/最低/最冷月/最热月）/湿度（平均/月均最大/月均最小/最热月/最冷月/夏季与冬季空调干球温度+相对湿度）/气压（最大/最小）/风（风速/瞬时最大/风压/风向）/降雨（年/24h/1h）/雪（降雪/雪压/最大雪深）/蒸发/雷暴/雾/日照/太阳辐射/土壤/粉尘/海拔/冻土深度
水文地质	潮汐/河流/地质/地下水埋深
地震	设防烈度/加速度/分组/场地类别
公用工程	**公用工程物流规格表**（蒸汽/凝液/水/空气/氮气/燃料气/天然气/燃料油/氢气/碱液/MDEA/导热油/其他）、**电力规格定义表**、以及电压/频率/电机功率阈值等电力基础字段
排放限值	气体/焚烧/粉尘/废水/噪声/工作区空气/固体废物
设计准则	设计寿命/操作/运输/噪声/规范标准/生产曲线/可操作性/可维护性/备品备件/仪表控制/电信
安全消防	消防泵/消防车/泡沫/喷淋/探测/隔离阀/安全淋浴/消防/防火/泄压/防渗/绿化
火炬	背压/辐射
界面条件	进出界区条件表
表单：SchemaForm 驱动（见 §8）。

**导入与版本审批**（2026-12-24）：

- Header「导入」支持 `.pdf` / `.docx` / `.xlsx`（≤20 MB；扫描 PDF 由本机 PaddleOCR 兜底）。
- 导入先调 `POST /bedd/import/preview` 返回 `proposed_document` 与 `diff[]`，Modal 内按「分组/字段/变化/原值/新值」展示并**高亮变化行**（新增=绿、修改=黄、删除=红），列出解析 `warnings`；无变化时禁用确认。
- 确认导入与手工保存「保存」均创建**待审批版本**（`POST /bedd/revisions` / `PUT /bedd`）⇒ 返回 202，不直接改写生效文档。
- 有待处理版本（`IN_APPROVAL` / `CHECK_REJECTED`）时显示横幅（`StateBadge` + 变化数 + `RecordActions` 通过/退回/重提），并禁用保存与导入。
- 版本历史 Drawer（`GET /bedd/revisions`）列出状态/变化数/来源/文件/时间；点击行加载该版本 diff。
- 生效表单始终显示已批准文档；仅最终审批通过后版本才发布到 `projects.bedd_json`。
- **公用工程结构化**（2026-12-24）：蒸汽/水/空气/氮气/燃料气等不再写死为文本字段 ⇒ 由 `utilities.utility_streams` 维护规格（key/物流号/类别/相态/操作与设计条件/流量/组成/品质/扩展条件）；BEDD 最终批准时后端按物流号同步生成或更新项目 `Stream`（状态 `CHECKED`，来源 `BEDD:{revision_id}`），同一事务内完成；新版本移除的规格对应物流标记 `OBSOLETE`；与既有非 BEDD 同名物流冲突返回 409 `BEDD_UTILITY_STREAM_CONFLICT`。
- **电力规格结构化**：`utilities.electrical_specs` 维护电压/频率/相数/线制/接地/功率范围等定义；设备台账「动力配置」通过 `PATCH /equipment-list/{id}/power-reference` 引用生效 BEDD 中的电力规格 key，保存时把规格快照写入设备 `power_reference`（未找到规格返回 422 `BEDD_ELECTRICAL_SPEC_NOT_FOUND`）。

单位制切换：**顶部**下拉（`SI` / `US`）⇒ ⇒ 切换后**实时换算** ⇒ ⇒ 提示文案
**按实际量纲生成**（⚠️ **不再用**那句固定的「1 bar = 100 kPa」—— US 是 psi
不是 bar ⇒ ⇒ ⇒ 那句话在 US 模式下是**错的**）。

⚠️ **存储恒为 canonical（SI）** ⇒ ⇒ ⇒ 换算是**双向视图变换**
（读 `canonical→display` · 写 `display→canonical`）⇒ ⇒ ⇒ 后端**不因为**
显示单位制**改写任何已存的值** ⇒ ⇒ ⇒ 项目级 `unit_system` 只是「**这个项目
默认按哪套单位显示**」。

⚠️ **下拉默认取项目值**（`ProjectOut.unit_system`）⇒ ⇒ ⇒ 切换 = **页面临时
覆盖**（**不写项目**）⇒ ⇒ ⇒ 改项目默认 ⇒ ⇒ ⇒ 去**项目页**
（`PATCH /projects/{id}/unit-system`）。

⚠️ **只有 8 个字段能换算**（其余**标灰但仍可录入**、按原值显示 —— **不是禁用**）：

| 能换（8）| 不能换（10）| 无单位（35）|
|---|---|---|
| 气压 kPa→psi · 背压 kPa→psi · 气温 ℃→℉（**偏移型**）· 风速 m/s→ft/s · 海拔 m→ft · 降雨/雪/蒸发 mm/a→in/a | 噪声 dB ×2（**对数刻度**）· 湿度 % · 雷暴/雾 d/a · 日照 h/a · 太阳辐射 W/m² · 辐射 kW/m² · 加速度 g · 设计寿命 a | 蒸汽/水/空气/氮气/燃料气/…（**介质与类别**）|

⚠️ **换算因子由后端拥有**（随 ui-schema 下发 `UiSchemaField.unit_display`）
⇒ ⇒ ⇒ 前端**没有换算表** ⇒ ⇒ ⇒ ⚠️ 但这是**约定不是类型** ⇒ ⇒ ⇒ ⇒ 后端
新增带单位的字段却忘了填因子 ⇒ ⇒ ⇒ ⇒ 前端**标灰 + 提示**（**不是**静默不换）。

⚠️ **往返精度**：canonical → display → canonical 的相对误差上界 **≤ 1e-9**
⇒ ⇒ ⇒ ⚠️ 验收例子 **14.5 psi = 99.97 kPa**（**不是 100**）⇒ ⇒ ⇒ 断言带容差。

⚠️ **标签里不再写单位** ⇒ ⇒ ⇒ 渲染时用 `unit`（SI）或 `unit_display.display_unit`
（US）⇒ ⇒ ⇒ ⇒ 否则 US 模式下标签写 kPa、值是 psi ⇒ ⇒ ⇒ ⇒ **标签在骗人**。

7.6 输入清单
见 §6.8。

7.7 SIM 物流
7.7.1 物流列表
列	说明
物流号	⏳（契约无此字段 —— 物流没有位号，`tag_number` 已删；首列用「名称」当标识）
名称	
工况	case_type: 正常/末期/开车/调节
相态	
温度	NumericCell
压力	NumericCell
质量流量	NumericCell
状态	StateBadge
来源	source: MANUAL（手动）/ SIM_IMPORT（模拟软件：PRO/II·HYSYS·Aspen）/ EXCEL / LAB（化验报告 · 预留）
引用	📎×N（✅ P9B-4 · TODO-108）—— 口径 = **下游物流数 + 闪蒸结果数**（**只算同项目**）；**不含**状态点（那是物流自己的子表）与设备引用（JSONB · 延后）。0 ⇒ 显示「—」
操作	查看 / 校对（✅ 单条）/ 变更
筛选：工况、相态、状态、来源（四项均随选择重新请求后端，后端按 AND 组合过滤）。
工具栏：导入（✅）/ 新建物流（✅）/ 导出（✅）/ **批量提交校对（✅）**。

⚠️ **「引用 📎×N」的口径 ≠ 删除门禁的口径**（两个数字**不要**混用）：
- **本列**（`StreamResponse.reference_count`）= 下游物流数 + 闪蒸结果数
  ⇒ **只统计同项目**（别的项目的引用**不计入** —— Q7 裁决 ① · 2026-11-11）
  ⇒ **不含**状态点（物流自己的子表）、**不含**设备引用（JSONB 数组 · 无索引 · 延后）；
- **删除门禁**（`StreamService._collect_references`）**含**状态点
  ⇒ 状态点会**阻塞删除**（那是另一件事）。
⇒ 「引用 0」**不等于**「可以删」。

⚠️ **设备引用为什么不算**（Q8 裁决 ① · 2026-11-11 —— 维持现状）：
`sim_unit_op_results.feed_streams_json` 等 4 个 JSONB 列里装的是
**PRO/II 的 stream tag 字符串**（不是 UUID、无 FK、无索引）⇒
① 要落到 `streams` 上只能按 `stream_name` **字符串 join**（`stream_name` 的
唯一约束是 `(project_id, stream_name)` ⇒ 必须同时带项目条件）；
② 设备结果表**没有 `project_id`**（要绕 `import_id → sim_imports`）；
③ JSONB 数组展开**全表扫**（列表页每行每次请求都要算）；
④ 「进料 / 出料 / 塔侧线 / 计算器序列」各自的**口径尚未定义**。
⇒ 触发翻案的条件：**真有人问「这条物流被哪些设备用了」** —— 那时做成
**详情页「设备连接」Tab 的反查**（单条查询、允许慢、允许人工核对），
**不是**列表页的每行计数。

⚠️ **「导出」导出的是当前**筛选后**的行**（CSV，UTF-8 BOM + RFC 4180 转义）。
⚠️⚠️ **导出内容必须与屏幕所见一致**（P9B-4 评审 #27）⇒ **导出含「引用」列**
（表上渲染了 ⇒ 导出不含 ⇒ 导出件**静默缺列** ⇒ 用户拿它做统计会漏掉
「这条物流被引用」）⇒ 列序 = 表头顺序 + 「引用」在**末位**；
⚠️ 导出里「引用」用 **0**（不是表上的「—」）—— 导出是**给数据处理用**的 ⇒
「—」在 Excel 里是文本 ⇒ 求和直接失效。
⚠️ 行操作「校对」= **单条** `POST /streams/{id}/submit`；「变更」=
`POST /streams/{id}/initiate-change`（CHECKED → CHANGE_PENDING）。

⚠️ **「来源」是 `streams.source`（4 值 · 录入通道）** —— 与记录侧的
`streams.source_type`（13 值 · 产出方式）**不是同一列** ⇒ 前端**只消费
`source`** ⇒ 列表的「来源」列与筛选都**不得**出现 13 值的产出方式词表。

⚠️ **行操作的「校对」= 单条提交校对**（`POST /streams/{id}/submit`，
DRAFT → IN_APPROVAL）—— 与工具栏那条「批量提交校对」（✅）是**两件事**，
不矛盾。

⚠️ **「批量提交校对」= `POST /streams/batch-submit`（207 Multi-Status）** ——
与行操作那条「校对」（**单条** `POST /streams/{id}/submit`）**是两件事**：

- **多选**行 ⇒ 工具栏「批量提交校对」⇒ 一次请求 N 条（前端**不**循环）；
- 响应 `{batch_id, total, succeeded[], failed[], dry_run}` ⇒
  **成功与失败分两张清单**；每一条带**判别字段 `status`**（`succeeded` /
  `failed`）⇒ 前端与调用方都靠它分流；
- ⚠️⚠️ **整体状态码（2026-12-14 修订 · 人裁）** —— 批次里有
  **「不存在 / 跨项目」**条目（失败项 `reason=SIM_STREAM_NOT_FOUND`）⇒
  **整体状态码改 404**（与单对象端点**同一条规则**；**响应体不变** ⇒ 仍是
  批次结果）⇒ ⇒ ⇒ 跨项目与「真不存在」的失败项**逐字同形** ⇒ ⇒ ⇒
  枚举不出 id 是否存在（此前 207 让「整体是 2xx」成了漏点）。
  ⇒ ⇒ ⇒ **前端必须自己收 404**（axios 默认只收 2xx ⇒ 会抛异常 ⇒
  **失败清单整份丢失**）⇒ ⇒ ⇒ 调用方**从响应体**读清单，不看状态码；
  ⇒ 详见 `docs/PCS-NOTE-SPEC-batch-endpoint-404-2026-12-14.md`；
- **部分成功**：一条失败**不回滚**其它条（成功的那些状态真的变成 IN_APPROVAL）；
- **幂等**：批次内按 id 去重；**已 `IN_APPROVAL`** 记**成功**
  （`note=already_in_approval`）⇒ 重复提交不报错、也不重复写审计；
- **上限**：取系统参数 `stream.batch_submit_limit`（默认 100）⇒ 超出 ⇒
  **422** `SIM_STREAM_BATCH_LIMIT_EXCEEDED`（整批拒，**不**部分执行）；
  ⚠️ 上限**有两个**理由：性能护栏 ＋ **限制单次操作规模**（本端点与单条端点
  同口径，不校验物流所属项目 ⇒ 见 TODO-118；上限只**降低单次规模**，不修复授权）；
- **审计 N+1**：每条**真正转移**的物流 1 条 `RECORD_TRANSITION` + 批次 1 条
  `STREAM_BATCH_SUBMITTED`（`resource_type=STREAM_BATCH`）；
- **预演**：`dry_run=true` ⇒ 不改状态、**不写任何审计**，只返回每条的预判结果。

7.7.2 物流详情
Tab：

基本信息

组成

物性

状态点

设备连接

血缘

校核记录

基本信息：物流号、名称、描述、相态、工况、来源、状态。

组成：表格，组分名 / 分子式 / 摩尔分率 / 质量分率 / 体积分率；底部合计校验（100±0.5%）。

⚠️ **合计校验的口径**（前端与后端同口径）：
纯物质物流可以**无组成**（`composition_json = null`）⇒ **跳过**校验；
**空对象 `{}`** 视为**未填写** ⇒ **拒绝**提交校对；
有内容时校验 `|合计 − 100%| ≤ 0.5%` ⇒ 超出时在底部**标红**并阻断提交校对。

物性：分组表，来源标记（实验值/估算值/标准值），估算值标 estimated=true。

状态点：

列	说明
标签	
类型	NORMAL/MIN/MAX/ALTERNATE
温度	
压力	
相态	
汽化分率	
操作	查看/编辑
设备连接：上游物流 / 设备类型 / 设备 ID / change_type。

血缘：LineageGraph 局部视图。

⚠️ **血缘 Tab 的数据源 = `GET /lineage/streams/{id}/graph`**（**具名 schema**
`LineageGraphResponse` = `{root, upstream, downstream}` **三键**）⇒ 前端类型
**契约派生**（不再手写副本）。
⚠️ **物流在血缘行里从不作为 `record_type`**（它是 `source_ref_type='Stream'`
的**源引用**）⇒ 后端走「**按源引用查**」⇒ **root 是合成的**
（`data_lineage` 表里**没有**这一行；`lineage_id` 是**确定性** uuid5）。
⚠️ **两套词表**：「来源」列在血缘 Tab 里显示的是**计算来源**（`CALC` 等），
**不是**物流本身的来源；物流本身的来源（`MANUAL` / `SIM_IMPORT` / `EXCEL` /
`LAB`）在**基础信息** Tab 显示 ⇒ **根行**的来源带 Tooltip 标明是
「物流来源（录入通道）」，其余行不带。
⚠️ **`TwoPhaseResult` 不支持血缘查询**（该表无 `project_id` ⇒ 无项目归属可
守卫 ⇒ 端点对它 **404**，与「不存在」逐字同形）。
⚠️ **`max_depth` 在 `streams` 入口下是「下游条数上限」**（1..50，默认 10）——
本入口**没有遍历可限** ⇒ 用它当条数上限 ⇒ `data_lineage` **只增不删**
⇒ 不限则响应随重算次数**无界增长**。**最新的在前**（`occurred_at DESC`）
⇒ 超过上限时被截掉的是**最旧**的历史重算行。
⚠️ **未登记的 `record_type` ⇒ 404**（fail-closed，与「记录不存在」**逐字同形**
⇒ 不可枚举）。
⚠️⚠️ **一行一种表示**（P9B-4 评审 #4）—— 三个血缘端点
（`/graph` · `/upstream` · `/downstream`）**共用同一个具名 schema**
`LineageNode` ⇒ 同一条血缘行在**任何端点**上都是**逐字同形**
（含 `occurred_at` 的字符串格式）⇒ 客户端拿两个端点的数据**对得上**。
⚠️ **角色门**：血缘端点与物流端点**同一条白名单**
（DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN · 评审 #3 · 用户裁决
2026-11-12）⇒ 否则 `VIEWER` / `REVIEWER` / `CHECKER` 从
`GET /streams/{id}` 拿 403、却能从血缘端点读到物流自己的字段。

⚠️ **批量提交校对失败后，失败清单**常驻**工具栏下方 ⇒ 可「只重试失败项」
⇒ 关闭摘要弹窗**不丢**清单（**刷新页面才丢** —— 内存态，同本仓 auth store
的取舍）⇒ 失败清单条上如实提示这一点。

校核记录：数据来源 = `GET /streams/{id}/review-log`（**项目守卫**端点）
⇒ **后端已过滤**：只返回校对相关的三条（`SUBMIT_FOR_CHECK` / `PASS_CHECK` /
`REJECT_CHECK`）⇒ **其它 transition 不显示**。
⚠️ **过滤在后端**（最小暴露原则）⇒ 前端**不得**再过滤一遍（两处过滤 = 两个
口径 = 迟早漂移）⇒ 前端**没有**自己的 `REVIEW_TRANSITIONS`。
⚠️ **无记录 ⇒ 200 + `[]`**（不是 404）—— 端点存在，只是没记录。
⚠️ **跨项目 ⇒ 404**（与「不存在」**逐字同形**：`SIM_STREAM_NOT_FOUND`）。
⚠️ 响应是**具名 schema** `ReviewLogItem`（`transition` / `operator` /
`occurred_at` / `detail`）⇒ 前端类型**契约派生**。
⚠️ **不再用 `GET /audit-logs`**：那个端点限 SYSTEM_ADMIN（`audit_logs` 表**没有**
`project_id` ⇒ 无法按项目守卫）⇒ 设计师看不到自己物流的校核经过。
⚠️ **不设索引**（TODO-104）：表上已有的 GIN 索引（`jsonb_path_ops`）**覆盖不到**
本查询的写法（`->>`）⇒ 加表达式索引是**投机性优化** ⇒ 等生产出现性能问题
（或该类行数 > 10 万）再补。

7.7.3 导入向导
步骤：

选择格式（PRO/II / 手工 / Excel；HYSYS/Aspen/HTRI 置灰标“后置 P4”）

上传文件

解析预览

列映射（Excel · ⏳ 未实现）

校验结果

写入 DRAFT

提交校对

校验结果：

通过项绿色

警告项黄色

错误项红色

阻断项必须处理

⚠️ **「手工」分支 = 手动创建向导**（独立页面）—— 步骤裁剪版：
基本信息 → 组成 → 状态点 → 校验 → 写入 DRAFT → 物性估算 → 提交校对。

⚠️ **顺序固定**：校验 → 写入 → 估算 → 提交。
**物性估算失败不阻塞提交校对**（估算是增强，不是门禁）⇒ 失败时**提示**，
但「提交校对」仍可继续。

⚠️ **「校验」有阻断项（红）⇒ 「写入 DRAFT」按钮禁用**。

Excel 列映射：模板库下拉 + 手动映射 + 保存为模板（⏳ 未实现）。

7.8 COMMON 物性库
搜索：名称 / CAS / 分子式。

结果表：

列	说明
名称	
CAS	等宽
分子式	
分子量	
临界温度	
临界压力	
来源	实验值/估算值/标准值
许用应力查询：材料 + 温度 → 插值结果。

毒性/爆炸极限：分类 + 上下限。

7.9 PIPE_CLASS
7.9.1 公司级等级列表
列	说明
ClassID	等宽
ClassName	
MaterialStandard	
CorrosionAllowance	
DesignPressure	
DesignTemperature	
DN 范围	
Sch	
来源	COMPANY_STD/PROJECT
状态	5 态
操作	查看/编辑/作废
7.9.2 等级详情
字段分组：

基本信息

许用应力

DN 系列

Sch 系列

法兰/管件

支管表

版本

许用应力表：可覆盖 COMMON 值，覆盖需审计。

7.9.3 项目级等级
完全继承：引用公司级

基于公司级 fork：snapshot + override

项目新建：source_class_id = NULL

effective 值获取：调用 /effective 端点，不依赖 pipe_class 字段。

7.9.4 符号表管理
列	说明
符号	
描述	
介质	
来源	公司/项目
操作	
7.9.5 管道代码格式设计器
拖拽式段编辑器：

段类型：

类型	说明
enum	枚举段
stream_symbol	物流符号
auto_increment	自增序号
free_text	自由文本
constant	常量
delimiter	分隔符
预览：实时生成示例代码。

校验：9 条 FMT 规则实时提示。

7.10 CONFIG
7.10.1 资产列表
按 6 类分组，卡片或表格。

列	说明
名称	
类别	CATEGORY_1~6
当前版本	
状态	草稿/审批中/已发布/已作废
更新人	
更新时间	
操作	查看/编辑/审批/版本
7.10.2 公式编辑器
布局：左编辑右预览。

编辑区：

公式名

模块

表达式（代码编辑器，语法高亮）

参数表（名称/单位/描述/默认值）

preconditions 列表

标准来源

单元测试用例

预览区：

LaTeX 渲染

输入测试参数 → 实时结果

单元测试运行结果

preconditions 编辑：

变量来源：input.* / params.* / result

违反策略：REJECT（V1 固定）

溯源校验：params.* 必须可溯源到系数库

不支持：跨字段算术约束可视化编辑。

7.10.3 系数表编辑器
表格编辑

条件分行

批量修改

来源标注

版本对比

7.10.4 模板文件管理
上传 .dotx / .xltx

占位符自动解析

缺失映射提示

版本列表

7.10.5 标准数据库
Excel 导入向导

数据预览

来源标注

版本管理

7.10.6 项目模板
输入清单模板

默认单位制

默认管道等级

BEDD 默认结构

版本序列配置

签署矩阵绑定

记录批准深度

物流校对深度

编号模板

客户代录配置

撤销批准角色

⚠️ **这 11 项与「模板应用」的对应关系**（2026-11-25 实测登记 + **同日裁决**
+ **同日落地**）—— **11 项全已落**：

| # | 项 | 落点 | 状态 |
|---|---|---|---|
| 1 | 输入清单模板 | `project_input_checklist` 行（**按 `item_key` 幂等**）| ✅ 已落 |
| 2 | 默认单位制 | `projects.unit_system`（**有列**）+ `project_templates.unit_system`（模板的默认值）| ✅ 已落（D1 · 2026-11-25 落地 · 见下）|
| 3 | 默认管道等级 | `project_template_pipe_classes` 关联行 | ✅ 已落 |
| 4 | BEDD_JSON 默认结构 | `projects.bedd_json`（**有列**）+ `project_templates.bedd_defaults_json`（模板的预填值）| ✅ 已落（D3 · 2026-11-25 落地 · 见下）|
| 5 | 版本序列配置 | `projects.version_sequence_skip_alpha_versions` + `_allowed_purposes` | ✅ 已落 |
| 6 | 签署矩阵绑定 | `project_signature_matrix_bindings`（**唯一干净落点**）| ✅ 已落 |
| 7 | 记录批准深度 | `record_approval` 段 ⇒ ⇒ **条件化改绑**（只替自动绑的默认）| ✅ 已落 |
| 8 | 物流校对深度 | `projects.stream_approval_max_depth` | ✅ 已落 |
| 9 | 编号模板 | 项目管号配置 **fork**（带 `source_template_id` 溯源）| ✅ 已落 |
| 10 | 客户代录配置 | `projects.customer_approval_proxy_allowed` + `_attachment_required` | ✅ 已落 |
| 11 | 撤销批准角色 | `projects.reversal_role_reversal_approver_role` | ✅ 已落 |

⚠️ **「默认模块启用状态」已从本节划掉**（2026-11-25 裁决 D2）⇒ ⇒ ⇒ 「模块
启用」是 **license 级**的事（`license_configs.modules_json`）⇒ ⇒ ⇒ 且它今天
**全仓零读者** ⇒ ⇒ ⇒ 项目级再开一份 = **同一个概念两个真相源** ⇒ ⇒ ⇒ ⇒
本节**不承载**它 ⇒ ⇒ ⇒ 若将来要「项目级模块启用」（藏导航？拦端点？）⇒ ⇒ ⇒
那是**新功能 + 权限口径** ⇒ ⇒ ⇒ ⇒ 另开一批。

✅ **两条规则的落地（2026-11-25 人裁 · 同日落地 · TODO-210 批）**：

**D1 · 默认单位制 = 「默认值」** ⇒ ⇒ ⇒ **用户显式选过 ⇒ ⇒ ⇒ 不覆盖**

| 情形 | 结果 |
|---|---|
| 用户**没动**过单位制（仍是表单初值）⇒ ⇒ ⇒ 模板的默认单位制**生效** | `projects.unit_system` = 模板的值 |
| 用户**显式选过** ⇒ ⇒ ⇒ 以**用户**为准 ⇒ ⇒ ⇒ **不覆盖** | `projects.unit_system` = 用户选的值 |
| 两者不一致 ⇒ ⇒ ⇒ 向导**明确告知**「模板的单位制是 X，你选的是 Y ⇒ ⇒ ⇒ 以你的为准」 | 不静默 |

⚠️ **「用户动没动过」由前端判定**（向导持有表单状态 ⇒ antd Form 的
`onValuesChange` 能知道哪个字段被碰过）⇒ ⇒ ⇒ **前端传「单位制由谁决定」**
⇒ ⇒ ⇒ 后端**不猜** ⇒ ⇒ ⇒ 契约：`POST /projects/{id}/apply-template` 的 body
加 `unit_system_source: 'FORM' | 'TEMPLATE'`。

**D3 · BEDD_JSON 默认结构 = 「模板预填默认值」** ⇒ ⇒ ⇒ **只填空缺**

- 模板带一段 `bedd_defaults`（`分组.字段` → 值）；
- apply（第 3 步）⇒ ⇒ ⇒ **只填项目里还空着的字段** ⇒ ⇒ ⇒ 用户已填的**不动**；
- ⇒ ⇒ ⇒ 与「**输入清单**」**完全同款**（按 key 幂等）⇒ ⇒ ⇒ 重复 apply
  **不丢用户数据**；
- ⇒ ⇒ ⇒ 用户第 4 步录 BEDD 时看到的是「已按模板预填的初值」。

✅ **落点**（2026-11-25 · TODO-210 批）：

| 位置 | 内容 |
|---|---|
| `project_templates.unit_system` | 模板的**默认**单位制（`SI` / `US`）⇒ ⇒ ⇒ **可空** ⇒ ⇒ ⇒ 「没带默认」是合法的 ⇒ ⇒ ⇒ CHECK `ck_project_templates_unit_system`（与 `projects.unit_system` **同一个词表**）|
| `project_templates.bedd_defaults_json` | `{"分组.字段": 值}` ⇒ ⇒ ⇒ apply **只填空缺** ⇒ ⇒ ⇒ 字段路径**对着 `BEDD_FIELDS` 校验** ⇒ ⇒ ⇒ 不认识的路径 ⇒ ⇒ ⇒ **422 `TEMPLATE_BEDD_DEFAULTS_INVALID`**（不是静默丢弃）|
| `POST /projects/{id}/apply-template` 的 body | `unit_system_source: 'FORM' \| 'TEMPLATE'` ⇒ ⇒ ⇒ **默认 `FORM`**（保守：不动用户的值）⇒ ⇒ ⇒ 响应 `segments.unit_system` ∈ `applied:<X>` / `kept_form_value` / `skipped_no_template_default` |
| 向导第 4 步 | 两者不一致 ⇒ ⇒ ⇒ 出提示「模板的单位制是 X，你选的是 Y ⇒ ⇒ ⇒ 以**你的**为准」⇒ ⇒ ⇒ **不静默** |

⚠️ **两个模板默认值必须各占一列** ⇒ ⇒ ⇒ **不能塞进 `default_config_json`**
⇒ ⇒ ⇒ 那里只有 7 段的 pydantic 模型 ⇒ ⇒ ⇒ ⇒ 多出来的键会被**静默丢弃**
⇒ ⇒ ⇒ ⇒ （= bug-2210 同款）。

⚠️ **这两项都不需要改向导的 4 步顺序** ⇒ ⇒ ⇒ ⚠️ 初版 §十 写的「要补就得
让**模板选择前置于建项目**」**已作废**（用户质疑后复核：三项里两项**本来就有
落点**、第三项是**概念缺口**）⇒ ⇒ ⇒ ⇒ 真正待定的是**两条规则**（已裁）+
**一处落库**（已裁）⇒ ⇒ ⇒ ⇒ **三条已全部落地**（2026-11-25 · TODO-210 批）。

⚠️ **`record_approval` ↔ `signature_matrix` 互斥** ⇒ ⇒ ⇒ **一条模板填不满
11 项** ⇒ ⇒ ⇒ ⇒ 种子种**两条**（签署矩阵型 / 审批深度型）⇒ ⇒ ⇒ ⇒
11 项在**集合层面**全覆盖。

7.10.7 审批面板
待审批列表

版本对比

审批意见

双重审批标记（公式）

7.11 P4 计算模块
7.11.1 FLASH
输入：

物流选择（仅 CHECKED）

热力学方法（PR/SRK/NRTL/IAPWS-IF97）

计算类型（PT/PH/PS/泡点/露点）

T/P 或 H/S

结果：

汽化分率

气液相组成

焓熵

K 值表

操作：写回状态点 / 保存 / 提交批准。

不收敛时：红色警告 + 建议切换方法。

7.11.2 PIPE
输入表单：

分组	字段
物流	物流选择、状态点
管道	管道号、长度、起点、终点、PID 引用
管件	管件类型 / 数量 / 尺寸
设计条件	设计压力、设计温度、腐蚀裕量
等级	管道等级（来自项目绑定）
绝热	绝热代号、厚度、伴热
其他	粗糙度、允许压降
计算结果 Tab：

管径

壁厚

压降

流速/流型

两相流（如有）

管道一览表

管道一览表列（完整）：

序号 / 管道号 / 尺寸 / 材料等级 / 介质代号 / 介质名称 / 相态 / 流体分类 / 毒性级别 / 管道级别 / 绝热代号 / 绝热厚度 / 涂漆代号 / 伴管类型 / 维持温度 / PID 图号 / 起点 / 终点 / 正常操作压力 / 最大操作压力 / 正常操作温度 / 最大操作温度 / 备用工况 / 设计压力 / 真空 / 设计温度 / 设计最小温度 / 压力管道类别 / 试验介质 / 试验压力 / NDT 方法 / NDT 比例 / NDT 技术等级 / 泄漏试验介质 / 泄漏试验压力 / 检查等级 / 清洗方法 / 应力分析级别 / 备注。

design_stage：

BASIC：≤30 列简化

DETAIL：完整列

默认 BASIC，切换器在工具栏。

出口物流：计算完成提示“已创建出口物流 S-102（DRAFT，待校对）”。

7.11.3 PIPE_NET
拓扑编辑器：

画布

节点（设备/分支）

管段（管道号/管径/管长/管件）

从 EQUIP_LIST 自动生成

结果：

收敛日志

流量分配

各管段压降

迭代次数

不收敛：红色 + 最后迭代状态。

7.11.4 PUMP
输入：

吸入侧：容器压力、液位、管径、管件

排出侧：容器压力、排出液位标高、管道长度、管件/设备/流量元件压降
（静扬程、管径 DN、调节阀压降为计算值，只读展示）

物性：来自 SIM

流量：正常/最小/设计

效率：泵效率、电机效率

排出管径 DN：按设计流量与目标流速（默认 3.0 m/s）由后端选型
调节阀压降：不输入；按出口系统动态压降的阀权度 S≈1/3 自动分配
（ΔPv = S/(1-S)·ΔP_other = 0.5 × 其他出口动态压降）
净扬程：排出所需压力与吸入压力之差折算的液柱高度

结果区主视图按样本工程计算书结构展示：当量长度计算表、吸入/排出压降汇总、
编号计算链（NPSH、差压、净扬程/设计扬程、设计压力、功率）。

结果 Tab：

扬程

NPSH

功率

设计压力

控制阀

等效长度

压降明细

泵数据表

design_stage：

BASIC：≤30 列

DETAIL：完整（684 行 × 43 列）

出口物流：创建 PUMP_WORK 类型出口物流。

7.11.5 PSV

按 PCS-PLAN-P5-DEVICE-EQUIPMENT.md §265-417 + SUP-P5-PSV-001 V1.0 + ADR-0028 V1.1：

输入（POST /api/v1/psv/calculate）：

```text
source_stream_id (UUID, required)          — 输入流 UUID（必须 CHECKED，否则 403 STREAM_NOT_CHECKED）
relief_scenario (enum, required)            — FIRE / CLOSED_VALVE / REACTION_RUNAWAY / THERMAL_EXPANSION
scenario_params (object, required)          — 按 relief_scenario 路由 4 种 Input dataclass：
                                                FireCaseInput: D_m / H_m / liquid_level_fraction /
                                                  environment_factor_F / h_fg_j_per_kg
                                                ClosedValveInput: V_pipe_m3 / rho_L_kg_m3 / t_isolation_s
                                                ReactionRunawayInput: Q_rxn_w / fraction_to_valve
                                                ThermalExpansionInput: V_L_m3 / rho_L_kg_m3 /
                                                  beta_per_k / delta_T_k / t_heat_s
sizing_params (object, required)            — ReliefAreaInput:
                                                relief_mass_flow_kgs / phase (GAS/LIQUID/VAPOR/LIQUID_VAPOR_MIX) /
                                                P_back_pa / P_set_pa / T_k / M_kg_per_mol / Z /
                                                k_cp_ratio / rho_L_kg_m3 ...
standard_code (enum?, optional)              — API / GB / CUSTOM（缺省走项目默认 PSV profile）
standard_version (string?, optional)         — 7th / 2011 / 2024 / CUSTOM（缺省由 profile 推断）
blowdown_fraction (float, default 0.05)      — API 520 惯例 5%
inlet_size (string, default "4 inch")
outlet_size (string, default "6 inch")
```

输出：

```text
calc_id (UUID)              — PsvResult.psv_id
record_hash (string, 16 hex)
stream_id (UUID)            — 源流 UUID
lineage_ids (UUID[])         — DataLineage 行 ID 列表
outlet_stream_id (UUID)
outlet_stream_name (string)
result (object):
  relief_scenario            — 输入的 scenario
  set_pressure_pa            — 整定压力
  relief_capacity (kg/s)
  blowdown_fraction          — 5% 默认
  inlet_size / outlet_size
  aggregate:
    dominant_scenario        — API 521 §5.15.4 保守原则：max W_mass 主导
    case_count               — 输入 case 数（V1 dispatcher 单 case）
    max_relief_mass_flow_kgs
  relief_area:
    area_required_m2
    formula_ref              — standard / version / clause
  orifice:
    selected_size            — API 526 孔口 D~T
    actual_area_m2
  standard_refs_json         — 标准引用（API_521 / API_520 / API_526 或 GB_T_150.1-2024）
  formula_ref_json           — 公式溯源（fire_case_or_other / relief_area / orifice / dominant_scenario）
```

设计阶段 design_stage：

BASIC：≤25 列（标量 + aggregate + selected_size）
DETAIL：完整（formula_ref 三段 + standard_refs_json + lineage）

出口物流：创建 source_type=PSV_CALCULATED + upstream_equipment_type=PSV 出口流（sign_status=DRAFT）。

结果 Tab：

- 整定压力 / 泄放量
- 主导工况识别（API 521 §5.15.4 保守原则）
- 泄放面积 + 公式溯源
- 孔口选型（API 526 D~T + GB/T 12241 降级路径 orifice_table_status）
- 呼吸阀（API 2000，低压工况时启用；commit f380178）
- 标准引用（API 521 / API 520 / API 526 / GB/T 150.1-2024）
- 公式溯源 JSON（standard / version / clause 三段）
- 血缘（lineage_ids）
- 出口流（PSV_CALCULATED）
- 设备表同步（EQUIP_LIST 来源=PSV）

项目标准配置（GET/POST /api/v1/projects/{pid}/psv/standard-profile）：

```text
GET 响应：当前默认 profile（discipline=PSV, is_default=TRUE, effective_to=NULL）；无 → null
POST body:
  profile_code (enum: API / GB / CUSTOM, required)
  standard_refs_json (object, required)     — 子项：fire_case / relief_area / orifice
  approval_json (object?)                   — CUSTOM 必填（否则 422 PSV_INPUT_ERROR）
  approved_by (UUID?)                       — CUSTOM 必填
POST ACL: PROCESS_CONTROLLER / SYSTEM_ADMIN
GET ACL:  DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN
```

错误码：

- 422 PSV_INPUT_ERROR（scenario_params 非法 / 标准口径降级 / 面积超 API 526 T 孔）
- 422 PSV_PROFILE_CONFLICT（DB EXCLUDE USING gist 冲突）
- 422 PSV_STANDARD_NOT_CONFIGURED（D-02：项目未配置 → 禁止隐式回退）
- 403 STREAM_NOT_CHECKED
- 404 SIM_STREAM_NOT_FOUND

7.11.6 HEAT

按 PCS-PLAN-P5-DEVICE-EQUIPMENT.md §419-517 + ADR-0027 V1.0 + 后端 commit 96165e1。

设计阶段：单层（无 BASIC/DETAIL 分级；HTRI 导入本身即 DETAIL 级，HeatResult 模型不含 design_stage 字段，VESSEL/PSV/COLUMN 三表 design_stage 下沉不覆盖 HEAT — 详 pcs-backend/app/models/calc.py:456 HeatResult）。

输入（POST /api/v1/heat/import-htri，multipart/form-data）：

```text
file (UploadFile .txt, required)               — HTRI Xist v6.0 输出
project_id (UUID, required)
workspace_id (UUID, required)
equipment_no (string, required)                — 设备位号（如 E-201）
tag_number (string, required)                  — HeatResult.tag_number（NOT NULL 约束）
exchanger_category (enum, required)             — SHELL_TUBE / AIR_COOL / PLATE
equipment_name (string?, optional)             — 默认用 htri.case_name
source_stream_id (UUID?, optional)             — 提供则创建 HEAT_CALCULATED outlet stream
```

输出（ImportHtriResponse, 201）：

```text
calc_id (UUID)              — HeatResult.heat_exchanger_id
calc_type (string)          — 固定 "HEAT"
record_hash (string)        — 16 hex 数值规范化哈希（ADR-0031）
project_id (UUID)
equipment_no (string)
tag_number (string)
exchanger_category (enum)   — SHELL_TUBE / AIR_COOL / PLATE
duty_w (float | null)       — 热负荷 W（HTRI）
outlet_stream_id (UUID | null)        — 提供 source_stream_id 时存在
outlet_stream_name (string | null)    — HEAT_EXCHANGE 后缀
```

详情（GET /api/v1/heat/{heat_id}, 200 → HeatResultResponse）：

```text
calc_id (UUID)
calc_type (string)          — 固定 "HEAT"
project_id (UUID)
workspace_id (UUID)
tag_number (string)
equipment_no (string | null)
equipment_name (string | null)
exchanger_category (enum)
duty (float | null)         — 热负荷 W（P7 UTIL 综合能耗消费）
record_hash (string | null) — 16 hex
input_json (object)         — 原始 HTRI 字段（input_json 双轨）
output_json (object)        — 计算输出 + total_weight_kg（P7 UTIL 消费；重量估算后写入 3 字段 total_weight_kg / weight_segments / weight_formula_ref）
```

重量估算（POST /api/v1/heat/{heat_id}/weight-estimate, 200 → WeightEstimateResponse）：

请求体 22 字段 TEMA 9th 表单（必填 4 项 + 默认 18 项）：

```text
tema_type (BEM/AEM/AEL/NEN/BEM_FIXED/AEM_U_TUBE, required)
shell_id_m (float, required, gt=0)             — 壳体内径 m
shell_length_m (float, required, gt=0)         — 壳体长度 m
shell_thickness_m (float, required, gt=0)      — 壳体壁厚 m
material (carbon_steel/SS304/SS316/SS316L, default carbon_steel)
head_count (int, default 2, ge=0)
head_straight_m (float, default 0.025, ge=0)
flange_count (int, default 2, ge=0)
flange_class (string, default "300#")
flange_size_dn (int, default 600, gt=0)
nozzle_count (int, default 4, ge=0)
nozzle_size_dn (int, default 100, gt=0)
saddle_count (int, default 2, ge=0)
saddle_size_dn (int, default 600, gt=0)
tube_count (int, default 0, ge=0)
tube_od_m (float, default 0.0, ge=0)
tube_thickness_m (float, default 0.0, ge=0)
tube_length_m (float, default 0.0, ge=0)
baffle_count (int, default 0, ge=0)
baffle_diameter_m (float, default 0.0, ge=0)
baffle_thickness_m (float, default 0.0, ge=0)
```

响应：

```text
calc_id (UUID)
total_weight_kg (float)       — TEMA 9th 5 段壳体 + tube/baffle/channels
shell_total_kg (float)       — 壳体 5 段累加（cylinder/heads/flanges/nozzles/saddles）
segments (object, 9 项):
  shell_cylinder / shell_heads / shell_flanges / shell_nozzles / shell_saddles
  shell_total / tube / baffle / channels
  每项: { weight_kg: float, formula_ref: string }
formula_ref (object)         — 顶层（TEMA 版本 + 各段标准 + clause）
record_hash (string)         — 刷新后（output_json 变更 → 哈希重算）
```

出口物流：创建 source_type=HEAT_CALCULATED + change_type=HEAT_EXCHANGE + upstream_equipment_type=HEAT 出口流（sign_status=DRAFT；outlet_stream_name = {source}-{HEAT_EXCHANGE}-{uuid 短码} — pcs-backend/app/services/outlet_stream.py:138）。

结果 Tab：

- calc_id / record_hash（16 hex）
- 设备位号 / 业务 tag / 类别
- 热负荷 duty_w
- 出口流（HEAT_CALCULATED + HEAT_EXCHANGE）
- input_json / output_json 双轨
- TEMA 9th 总重 + 9 段 segments 表格（重量估算后）
- formula_ref（顶层 + 各段）

错误码：

- 422 HEAT_INPUT_ERROR — HTRI 解析失败（HtriParseError）
- 404 HEAT_NOT_FOUND — heat_id 不存在
- 422 HEAT_PROJECT_MISMATCH — 源流 project_id 与 heat 不一致
- 404 SIM_STREAM_NOT_FOUND — 源流 stream_id 不存在

ACL：DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN（与 PSV/VESSEL/SEP_EQUIP 一致）。

7.12 设备计算（P5/P6）
统一页面模式：

text
PageHeader: [状态徽章] [提交批准] [弃用]
├── 输入表单（SchemaForm）
├── 计算按钮
├── 结果卡片区
├── 结果表格
└── 血缘 / 同步设备表
各模块特有字段以 OpenAPI Schema 为准。

7.13 EQUIP_LIST
列表：

列	说明
位号	等宽
类型	TypeCode
描述	
包号	
单元	
来源	PUMP/VESSEL/HEAT/PSV/CV/MANUAL
计算状态	
签署状态	StateBadge
实际数据状态	
操作	
筛选：类型 / 来源 / 状态 / 包号 / 单元。

> **「状态」筛选与「设备状态」列的词表**（TODO-239）：取值 = 后端
> `EquipmentStatus` 的 **N / E / D / M / F** ⇒ 界面显示**中文标签**
> （新建 / 已有 / 删除 / 修改 / 预留）⇒ ⇒ ⇒ **不得**显示短码
> ⇒ ⇒ ⇒ 真相源 = `pcs-frontend/src/constants/equipmentStatus.json`
> （由后端守卫 `tests/architecture/test_equipment_status_vocabulary.py`
> 逐条比对后端枚举）⇒ ⇒ ⇒ **前端不得硬编码第二份词表**。

详情 Tab：

设计参数

采购

交付

安装

图纸

实际数据

血缘

同步按钮：从各模块同步。

沉淀按钮：提交到 EQUIP_LIB。

7.14 供应商数据
录入：手动 / Excel 批量。

比对结果：

列	说明
设备位号	
对比项	
设计值	
实际值	
偏差	
结论	合格/警告/不合格/**不可判**

> 第 4 档「不可判」（`UNVERDICTABLE`，灰）为 P7 Sprint 4 追加，见
> `docs/PCS-NOTE-SPEC-3.2.4(3)-结论档数修订-2026-10-06.md`。
> 触发场景：材质/厂家型号（序数比较，机器判不了）、转速/叶轮直径（无数值阈值带）、
> 设计值缺失（`PUMP_DESIGN` 只覆盖 17 个示例加氢泵位号）、参数无判定规则。
> **不可判不可确认**（fail-closed）—— 与「不合格」一并阻断「已确认」按钮，
> 且需在表内显示为需人工核对，而非静默当合格。
偏差报告：导出 PDF/Excel。

不合格：红色，禁止标记“已确认”。

校核流程：设计提交 → 校核通过 → 更新下游。

7.15 UTIL
Tab：

电耗汇总

热负荷汇总

公用工程平衡

综合能耗

冷却塔

排水

表格：按介质分组，设计值 / 实际值切换。

7.16 EQUIP_LIB
检索：

工艺条件模糊搜索

参数区间

相似度计算

结果：

列	说明
设备类型	
规格	
材质	
重量	
标准图号	
相似度	
原项目	
投用日期	
相似度 ≥90% 推荐，80~90% 需校核，<80% 仅展示。

limit ≤ 200，分页。

7.17 REPORT
生成：

选择模板

选择数据范围

预览

生成

下载

输出：

Word

Excel

PDF（含二维码）

假设数据声明页

签署页

7.18 REPORT_BUILDER
布局：三栏。

text
┌──────────┬──────────────┬──────────────┐
│ 数据源树  │ 已选字段      │ 过滤条件      │
│ + 字段    │ 拖拽排序      │ AND/OR 分组   │
│          │ 别名/显隐     │ 操作符选择    │
├──────────┴──────────────┴──────────────┤
│ 预览（前 N 条）                          │
├──────────────────────────────────────────┤
│ [保存] [发布] [导出]                      │
└──────────────────────────────────────────┘
操作符：EQ / NEQ / GT / GTE / LT / LTE / IN / NOT_IN / CONTAINS / STARTS_WITH / ENDS_WITH / IS_NULL / IS_NOT_NULL / BETWEEN / LIKE。

报表定义管理：列表 + 版本 + 共享范围。

7.18.1 待我审核（审核者视角） ✅
报表定义草稿的「**他人发布**」入口。

⚠️ **为什么需要这一页**：草稿**仅创建人可见**（§3.2.2(6)）⇒ ⇒ 审核者在
「报表定义」列表页**找不到**别人的草稿 ⇒ ⇒ 而创建人自己**不能发布**
（自审禁止）⇒ ⇒ ⇒ 「创建 ⇒ 交审核者 ⇒ 审核者发布」这条链在 UI 上**断在第二环**
⇒ ⇒ ⇒ 本页补上这一环。

页面：报表组 →「待我审核」（路由 `/report/review`）。数据源：
`GET /api/v1/report-builder/definitions/pending-review`。

- **只读队列**：只显示**元数据**（名称 / 分类 / 创建人 / 作用域 / 创建时间）
  ⇒ ⇒ **不带报表正文**（`definition_json`）⇒ ⇒ **没有**进入编辑器的入口
  ⇒ ⇒ 编辑器仍只对**创建人**开放。
- **三个动作**：

| 动作 | 行为 | 失败处置 |
|---|---|---|
| 发布 | `POST /report-builder/definitions/{def_id}/publish`（**不进编辑器**）| 403 / 404 各自给一句可读提示（**文案取后端 `message` 原文**，前端不改写）|
| **打回** | `POST /report-builder/definitions/{def_id}/reject`（body `{reason}`）⇒ ⇒ **状态不变**，只打「被退回」标记 | 403 / 404 / 409 各自给一句可读提示（文案取后端 `message` 原文）|
| 忽略 | 记在本机浏览器（`localStorage`）⇒ ⇒ **仅本机可见**，不写服务端 | —— |

  ⚠️ 「忽略」的键含 **`updated_at`** ⇒ ⇒ 草稿被改过 ⇒ ⇒ 「忽略」自动失效
  ⇒ ⇒ 它重新出现（忽略的是**那一版**，不是那个定义）。

- ⚠️ **「打回」不是新状态**（2026-11-24 人裁 · TODO-197b）⇒ ⇒ ⇒
  **状态仍是 `DRAFT`** ⇒ ⇒ ⇒ 「被退回」**只由三个字段**表达
  （`rejected_at` / `rejected_by` / `reject_reason`）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **9 态机一个字不改** ⇒ ⇒ ⇒ 可见性 / 执行资格 / 列表过滤**都不用改**。

  ⇒ ⇒ ⇒ **「待审」（DRAFT 且没被打回）与「待改」（DRAFT 且被打回）是两个态**
  ⇒ ⇒ ⇒ 队列**只装前者** ⇒ ⇒ ⇒ 打完回它**离开队列** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 等创建人改稿（**改稿 ⇒ ⇒ 标记被清** ⇒ ⇒ ⇒ 它自动回来）。

  ⇒ ⇒ ⇒ **打回要填原因**（不能为空）⇒ ⇒ ⇒ 创建人要看得懂**要改什么**
  ⇒ ⇒ ⇒ 且创建人会收到一条**站内通知**（复用 `STEP_RETURNED`「退回」）。

  ⇒ ⇒ ⇒ ⚠️ **被打回的草稿不能直接发布**（409 `REPORT_DEFINITION_ALREADY_REJECTED`）
  ⇒ ⇒ ⇒ ⇒ 「被打回」= **等创建人改** ⇒ ⇒ ⇒ 若此刻还能发布 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ 就是把**刚刚被自己打回的那一版**原样发出去 ⇒ ⇒ ⇒ ⇒ ⇒ 必须先改稿。

  ⇒ ⇒ ⇒ **可见性沿用 `visible_clause`**（创建人 ✓ · SYSTEM_ADMIN ✓ · 其余 ✘）
  ⇒ ⇒ ⇒ ⇒ 「被打回」**不新增可见性口径** ⇒ ⇒ ⇒ 队列口径与可见性口径继续**分离**。

- **队列口径**（与「**可见性**」**分离** —— 两套规则不得混用）：

| 草稿类型 | 可见条件 |
|---|---|
| 公司级（`project_id IS NULL`）| `REVIEWER+` |
| 项目级 | `REVIEWER+` ∧ 本人有该项目的授权 |
| 项目级 · 本人无授权 | ✘ |
| 本人创建的 | ✘（自审禁止 ⇒ 与 `publish()` 的 403 一致）|
| `CREATOR_ONLY`（仅创建人可见）| ✘（它**没有「发布」这个动作**）|

- ⚠️ **权限错误不渲染空表**：非审核角色看到的是「需要审核角色」的提示，
  **不是**一张空表（空表会被读成「没有待审的」⇒ ⇒ 真相被读反）。
- ⚠️ **`CREATOR_ONLY` 的定义不能由他人发布**（403 `REPORT_DEFINITION_NOT_SHAREABLE`）
  ⇒ ⇒ 且创建人自己也不能发布（自审禁止）⇒ ⇒ ⇒ **`CREATOR_ONLY` 的定义永远停在
  「草稿」态** ⇒ ⇒ ⇒ 它只对创建人可见 ⇒ ⇒ ⇒ 「共享范围 = 仅创建人」这一档
  **实际不可发布**。

7.18.2 公司级模板「执行时选项目」 ✅
报表定义**执行面板**（`/report-builder/executions/{def_id}`）在**公司级模板**
（`report_definitions.project_id IS NULL`）下必须选一个项目才能执行。

⚠️ **为什么**：公司级模板**不绑定项目** ⇒ ⇒ 若不选就执行 ⇒ ⇒ 执行不带
任何项目过滤 ⇒ ⇒ ⇒ **全库扫描** ⇒ ⇒ ⇒ 导出件里混着别的项目的数据 ⇒ ⇒ ⇒
**用户看不出来**。⇒ ⇒ ⇒ 这是「以为跑的是 A 其实是 B」类事故的**唯一闸门**。

- **scope 解析规则**（服务端裁决，前端只负责送对）：

| 定义的 `project_id` | 请求带 `project_id` | 结果 |
|---|---|---|
| 项目级 | 不带 | scope = **定义自带项目** ✅ |
| 项目级 | 带的**同一个** | scope = 定义自带项目 ✅ |
| 项目级 | 带的**别的** | **400** `REPORT_PROJECT_SCOPE_MISMATCH`（不静默忽略）|
| 公司级（NULL）| 带**有权**的项目 | scope = **请求指定的项目** ✅ |
| 公司级（NULL）| 带**无权**的项目 | **404** `PROJECT_NOT_FOUND`（与「不存在」同形）|
| 公司级（NULL）| **不带** | **400** `REPORT_PROJECT_SCOPE_REQUIRED` |

- ⚠️ **必选、无默认**（2026-11-24 人裁）：执行面板的「选项目」**不给默认值**
  ⇒ ⇒ ⇒ 也**不取**顶栏当前项目 ⇒ ⇒ ⇒ 用户**必须亲手选** ⇒ ⇒ ⇒ 理由：
  **少一层「以为跑的是 A 其实是 B」的推断** ⇒ ⇒ ⇒ 且「无默认」强制用户
  **看一眼**这次跑的是哪个项目。
  ⇒ ⇒ ⇒ **不设二次确认弹窗**（人裁）—— 项目在选择器里**看得见**，多一步
  操作换不到额外保证。
- ⚠️ **作用域要在选中之前就可见**：定义下拉的每项**标出作用域**
  （`名称（版本）· 公司级` / `· 项目级`）⇒ ⇒ ⇒ 否则用户选中公司级模板时
  ⇒ ⇒ ⇒ 界面**没有任何提示**说明它还要再选一个项目 ⇒ ⇒ ⇒ 突然冒出一个
  下拉会让人莫名其妙。
- ⚠️ **候选项目按角色分**（候选列表 = 「我能对它执行」的项目）：

| 角色 | 候选来源 | 理由 |
|---|---|---|
| 普通用户 | `GET /user-projects/me`（**自己的授权行**）| 授权被撤的项目**不得出现**⇒ ⇒ ⇒ 否则用户选了才吃 404 |
| `SYSTEM_ADMIN` | `GET /workspaces`（工作区挂的项目）| admin 靠**全局 bypass**、通常**没有授权行**⇒ ⇒ ⇒ 只用授权行 ⇒ ⇒ ⇒ admin 的列表会是**空的** |

  ⇒ ⇒ ⇒ ⚠️ **不复用顶栏 `useProjectScope` 的候选列表** —— 那条「工作区」的腿
  是按**所有权**过滤的 ⇒ ⇒ ⇒ 授权被撤的项目**仍在里面**。
  ⇒ ⇒ ⇒ **项目名**逐个 `GET /projects/{id}` 取（拿不到退回 id 前 8 位 · 不致命）。
- ⚠️ **执行面板的选择是局部状态** ⇒ ⇒ ⇒ **不写**全局顶栏项目作用域 ⇒ ⇒ ⇒
  （复用 `selectProject` 会顺手把顶栏切走 ⇒ ⇒ ⇒ 而本次执行与顶栏无关）。
- ⚠️ **没选项目 ⇒ ⇒ 执行按钮禁用** ⇒ ⇒ ⇒ 不给「点了才 400」的体验 ⇒ ⇒ ⇒
  同理：**定义详情未到达** ⇒ ⇒ ⇒ 按钮也禁用（那时还不知道作用域）。
- ⚠️ **错误按 `code` 分流**（后端 `message` 说「发生了什么」⇒ ⇒ 前端补
  「该干什么」⇒ ⇒ 两者一起显示）：

| `code` | 界面提示（补在 Alert 的 description）|
|---|---|
| `REPORT_PROJECT_SCOPE_REQUIRED` | 公司级模板执行时必须选一个项目 —— 请在上面的下拉里选一个。|
| `REPORT_PROJECT_SCOPE_MISMATCH` | 请求的项目与该定义绑定的项目不一致 ⇒ ⇒ 已拒绝执行（不静默忽略）。|
| `PROJECT_NOT_FOUND` | 所选项目不存在，或你没有它的访问权限。|
| `REPORT_DEFINITION_NOT_FOUND` | 该定义不存在，或你看不见它。|
| `REPORT_DATASOURCE_NOT_PROJECT_SCOPED` | 这条模板的主数据源不支持按项目隔离 ⇒ ⇒ 选哪个项目都跑不了。|

  ⇒ ⇒ ⇒ **文案取后端 `message` 原文**（前端不改写事实）⇒ ⇒ ⇒ 前端只**补**
  下一步动作。
- ⚠️ **建定义时拒「公司级 + 主数据源没有 `project_id` 列」** ⇒ ⇒ ⇒
  `DATALINEAGE` / `SUPPLIERS` / `CONFIG_ASSETS` 这 3 个源**没有项目列**
  ⇒ ⇒ ⇒ 选了项目也**无法按项目隔离** ⇒ ⇒ ⇒ 那是「批量生产永远跑不了的
  死路」⇒ ⇒ ⇒ 在**源头**拦住（400 `REPORT_DATASOURCE_NOT_PROJECT_SCOPED`）
  ⇒ ⇒ ⇒ 已存在的旧定义执行时给**同一个可区分的错误码**（不与「没选项目」
  混用 ⇒ ⇒ ⇒ 用户选了也没用 ⇒ ⇒ ⇒ 必须能区分）。

7.19 签署 / 变更 / 血缘
7.19.1 签署
记录层：见 §6.3

交付物层：RevTimeline + SignatureMatrix

代录客户批准：弹窗 + 附件 + 二次认证 + “（代录：X）”标注

批注面板：右侧抽屉

状态时间线：底部

待办：独立页

通知中心：见 §6.20

7.19.2 变更
受影响橙色高亮

变更清单

对比面板

确认与重算

7.19.3 血缘
见 §6.6。

7.20 ADMIN
用户管理（AD 同步）

建项目

角色分配（✅ 已实现，见 §7.20.2）

审计日志（查询 + 导出）

AI 开关（⏳ 未实现）

系统参数（✅ 已实现，见 §7.20.1）

Prompt 模板（⏳ 未实现）

7.20.1 系统参数
页面：`/admin/system-settings`（**SYSTEM_ADMIN 才可见**，与「用户管理」/
「建项目」同口径）。

数据源：`system_settings` 表（`setting_key` 主键 / `setting_value_json` JSONB /
`description` / `updated_at`）。

- 键值表：每行一个参数（键 + 值）。
- 值是 **JSONB** ⇒ 输入框给 **JSON 文本**，保存前 `JSON.parse`；
  解析失败**就地报错**（**不发请求** —— 解析失败不是后端的错）。
- **批量保存**：一次 `PUT` 提交**全部改动** ⇒ 事务内**全改或全不改**
  （硬约束：不做「每个键一个 PATCH」—— 那会让保存变成 N 个请求且中途失败留半改状态）。
- ⚠️ **已知限制**：系统参数**只能改已有键的值，不能新增键**
  ⇒ **键的集合由开发者控制，值由管理员控制**。
- 审计：每次写入一条 `audit_logs`（`action=SYSTEM_SETTINGS_UPDATED`，
  `detail` 含变更前后的键集合）。
- 错误码：403 `HTTP_403`（无 SYSTEM_ADMIN）/ 404 `SYSTEM_SETTING_NOT_FOUND`
  （改不存在的键时）。

7.20.2 角色分配（ADMIN 用户管理页内）
页面：`/admin/users`（**SYSTEM_ADMIN 才可见**）⇒ 在**用户列表**的行操作里
（「停用」旁边）⇒ 「**改角色**」。

数据源：`GET /admin/users`（列表）· 写：`PUT /admin/users/{user_id}/roles`
（请求体 `{"role": "<单值>"}` · 契约 `UserRolesIn`）。

- **单值**角色：下拉框选**一个**角色 ⇒ ⇒ ⇒ 不是多选（JWT 的 `role` claim 是
  单值 ⇒ 收列表会造出第二个真相源）。
- ⚠️ **词表**：前端清单 `src/constants/roles.json` ⇒ ⇒ ⇒ **后端
  `ALLOWED_ROLES` 是唯一真相源** ⇒ ⇒ ⇒ 两侧由后端架构守卫逐条比对
  （漂移即红）⇒ ⇒ ⇒ 词表是**裸字符串**（契约里派生不出来）。
- **二次确认**：⚠️ 改角色 ⇒ 后端 `token_version += 1` ⇒ ⇒ ⇒ **存量 refresh
  全部作废** ⇒ ⇒ ⇒ 那个用户**当场被踢下线** ⇒ ⇒ ⇒ 确认框要点名**谁**、
  **改成什么**、并说清后果。
- **禁改自己**：按钮对**当前登录者自己**禁用（后端 409
  `SELF_ROLE_CHANGE_FORBIDDEN` —— admin 能把自己降级 ⇒ 把自己关在门外）。
- **改完重新拉列表**（不乐观更新单行）⇒ `token_version` 必须显示**新值**
  （它是「存量 refresh 已作废」的凭据）。
- ⚠️ **覆盖语义**：这是「**临时纠错 / 临时授权**」—— 下次**真实登录**会按
  目录角色**覆盖**它（AD 同步在组映射不到角色时**保留**手工值）。
- 错误码：403 `HTTP_403`（无 SYSTEM_ADMIN）/ 409
  `SELF_ROLE_CHANGE_FORBIDDEN` / 422 `INVALID_ROLE`（不在 `ALLOWED_ROLES`）。

7.21 AI 助手
右下角悬浮入口

抽屉对话面板

意图识别 / 知识检索 / 相似设备 / 解释 / 文档解析

结果必须人工确认

审计留痕

P10 前禁用，Tooltip“AI 功能未启用”。

⚠️ **AI 开关与 Prompt 模板的状态**：

对象	状态
后端表 / API	❌ 未实现（随 AI 助手本体）
前端页	❌ 未实现（随 AI 助手本体）
消费者	无（AI 助手本身未实现）

待 AI 助手开工时，随其一并对齐最终形态（参数化 / 版本 / A-B / 模型绑定待定）。

7.22 系统状态（运维视角 · 只读） ✅
系统整体状态的**只读**视图。

页面：运维组 →「系统状态」（路由 `/status`）。数据源：`GET /api/v1/status`。

⚠️ **为什么不用 `/health`**：`/health` 是 **liveness probe**（§6.23）⇒ ⇒ 恒 200
且**故意**只探 DB ⇒ ⇒ 前端据此渲染会**误导**（Redis 挂了在 `/health` 里看不出来）
⇒ ⇒ ADR-0049 §⑥ 明写：往 `/health` 上叠阻塞依赖 ⇒ ⇒ Redis 抖动 ⇒ ⇒
**服务重启循环** ⇒ ⇒ `/status` 是**独立端点**。

- **恒 200**：组件挂了**页面也要打得开** ⇒ ⇒ 红了的是**组件字段**，不是 HTTP 码。
- ⚠️ **要登录**：端点吐的是**运维内部信息**（队列深度 / worker 心跳 /
  LDAP 主机 / DB 与 Redis 延迟）⇒ ⇒ 匿名可读 = 给外人一张**内部拓扑图**
  ⇒ ⇒ ⇒ ⇒ ⇒ **恒 200** 说的是「**组件**挂了仍 200」⇒ ⇒ ⇒ 不是「匿名也 200」。
- **五个组件**：数据库 / Redis / 任务队列 / LDAP + 总体状态 ⇒ ⇒ 各自
  `ok` / `degraded` / `down` / `unknown` ⇒ ⇒ 枚举固定 ⇒ ⇒ 前端可可靠判断。
- **队列**：待处理任务数 + worker 最近心跳 + worker 是否存活。
- ⚠️ **不含敏感值**：只报「通不通 / 有多深 / 什么时候心跳」⇒ ⇒ **不报**
  LDAP bind 密码 / DB 口令 / Redis URL。
- **只读**：无任何写操作 ⇒ ⇒ 无需**角色**闸（但**要登录**）。


8. 表单 Schema 驱动
8.1 事实来源
Pydantic Schema 为唯一事实来源。

DICT Markdown 仅为参考，不作为字段依据。

前端从 model_json_schema() 获取字段定义。

uiSchema 独立控制布局，不侵入业务模型。

8.2 组件
tsx
<SchemaForm
  schema={jsonSchema}
  uiSchema={uiSchema}
  value={value}
  onChange={setValue}
/>
8.3 控件映射
JSON Schema	控件
string	Input
string + format=date	DatePicker
string + format=date-time	DateTimePicker
string + enum	Select
number	InputNumber + 单位
integer	InputNumber
boolean	Switch
array	Table / List
object	Collapse / Card
object + x-json	JsonEditor
string + x-mono	Input（等宽）
8.4 uiSchema 扩展
json
{
  "field": {
    "ui:group": "设计条件",
    "ui:order": 10,
    "ui:widget": "select",
    "ui:unit": "MPaG",
    "ui:readonly": true,
    "ui:help": "来自 PMS"
  }
}
8.5 CI 硬性
表单 ↔ Pydantic Schema 静态对比

漂移即 fail

禁止硬编码字段名，除非 ≤3 且永不变化

9. API 契约与 Mock
9.1 必需资料
Claude Code 编码前必须拿到：

OpenAPI 3.1 完整文件（按模块拆分）

Pydantic JSON Schema + uiSchema

枚举字典 JSON（value/label/color/icon/order）

状态机迁移表（含权限、前置条件、副作用）

权限矩阵 CSV

统一错误码表

请求/响应示例

Mock Server + Seed 数据

文件上传/异步任务/通知规范

前端契约冻结清单

9.2 枚举字典格式
json
{
  "RecordSignStatus": [
    { "value": "DRAFT", "label": "草稿", "color": "#6B7681", "icon": "EditOutlined", "order": 1 },
    { "value": "IN_APPROVAL", "label": "批准中", "color": "#2F81F7", "icon": "LoadingOutlined", "order": 2 }
  ]
}
9.3 统一响应
json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "warnings": [],
  "request_id": "..."
}
9.4 错误结构
json
{
  "code": "PCS-4031",
  "message": "物流未校对，不可引用",
  "field": "stream_id",
  "request_id": "..."
}
9.5 分页
json
{
  "items": [],
  "total": 100,
  "page": 1,
  "page_size": 50
}
9.6 Mock 覆盖
每个状态至少一条样本：

项目、BEDD、物流、状态点

管道、泵、容器、换热器、安全阀

设备表、供应商数据、UTIL

配置资产、公式、系数、模板、管道等级、符号表、代码格式

用户、角色、签署矩阵、变更单、血缘图

10. 裁决结论（无 TBD）
项	结论	UI 落地
StreamSignStatus	9 态全集；P3 活跃 4 态；P4 起 9 态	StateBadge 统一字典，按模块过滤
case_type	双层不合并：streams 物流级；state_points 状态点级	列表按 streams.case_type；详情状态点 Tab 按 state_points.case_type
design_stage	BASIC/DETAIL，默认 BASIC	PUMP/VESSEL/PSV 表头切换
P4-OPEN-008	采纳 SUP-008 V1.1：piping_results +12、pump_results +4、two_phase_results 13	结果表新增列 + 两相流 Tab
P3-OPEN-005	采纳 Excel 导入，5 类 Sheet	导入向导 Excel 入口
preconditions	REJECT-only；不支持跨字段	公式编辑器 preconditions 区
INT-2 契约	pipe_class 恒 null 不作为依赖；改用 /effective	项目等级详情调 effective
equip-lib limit	≤200，分页	检索组件默认 50
假设数据	ASSUMED/NOT_STARTED 视为假设	橙色三角 + 签署确认
工作区门禁	非 FORMAL 隐藏批准/交付物/变更单	全局门禁
AI 结果	必须人工确认	确认填入按钮
P0-OPEN-003	静默刷新 + 失败弹窗	请求拦截器
P1-OPEN-001	统一二次认证弹窗	签署/代录
P1-OPEN-002	归档前 7 天提醒	通知中心
P1-OPEN-003	变更后 1 分钟内扫描	通知延迟
P2-OPEN-003	不支持会签	单人审批面板
P3-OPEN-001	P3 仅 PRO/II + 手工 + Excel；HYSYS/Aspen/HTRI 后置 P4	导入格式置灰
P3-OPEN-004	Pydantic Schema 为事实来源；uiSchema 用 x-rjsf-*	SchemaForm
P4-OPEN-002	HI 9.6.7-2015	PUMP 结果
P4-OPEN-003	Dukler I 首选，L-M 交叉验证	PIPE 两相流 Tab
P4-OPEN-004	粗糙度默认 0.046mm，CONFIG 可配	PIPE 默认值
11. 编码顺序与验收
11.1 阶段划分
阶段	内容	验收
S0	壳工程：布局、路由、主题、令牌、权限、错误页	页面可访问、路由正确、主题令牌生效
S1	跨模块组件：StateBadge、ApprovalStepBar、HashBadge、LineageGraph、ChangeImpactPanel、InputChecklistPanel、WorkspaceSwitcher、ConflictResolver、AssumedDataMarker、NumericCell、RevTimeline、SignatureMatrix、NotificationCenter	组件独立可测，Storybook 全覆盖
S2	PMS / BEDD / 输入清单	向导可用、SchemaForm 驱动
S3	SIM / COMMON	列表/详情/导入/校对可用
S4	PIPE_CLASS	等级/符号表/格式设计器
S5	CONFIG	六类资产 + 审批 + 版本 diff
S6	P4 计算模块	FLASH/PIPE/PIPE_NET/PUMP
S7	P5/P6 计算模块	设备计算
S8	EQUIP_LIST / UTIL / EQUIP_LIB / 供应商	集成
S9	REPORT / REPORT_BUILDER	报表
S10	签署 / 变更 / 血缘	工作流
S11	ADMIN / AI	系统
11.2 每阶段验收
页面可访问

权限正确

状态正确

Mock 数据完整

与 OpenAPI 类型一致

无硬编码字段

无硬编码色值（用令牌）

数值/单位/哈希等宽

门禁前置

空/加载/错误三态齐全

11.3 禁止事项
发明字段、状态、颜色、文案

硬编码字段名（除 ≤3 且永不变化）

硬编码色值

使用非令牌间距

使用装饰性图标、插画

使用渐变、玻璃拟态、粒子

自动提交 AI 结果

在非 FORMAL 工作区显示签署操作

12. 附录
12.1 状态图标映射
状态	图标
DRAFT	EditOutlined
IN_APPROVAL	LoadingOutlined
CHECKED	CheckCircleOutlined
CHECK_REJECTED	CloseCircleOutlined
STALE	WarningOutlined
CHANGE_PENDING	EditOutlined
CHANGED	SwapOutlined
REVERSAL_PENDING	UndoOutlined
OBSOLETE	StopOutlined
12.2 数值格式规则
类型	精度	示例
一般数值	6 位有效数字	1.23457e+05
货币	2 位小数	12345.67
温度	1 位小数	25.0
压力	3 位有效数字	1.01
流量	4 位有效数字	50.00
哈希	8 位短哈希	a3f9…c21e
位号	原样	P-101A
Rev	原样	B
doc_no	原样	3110.701.1
12.3 常用文案
场景	文案
未校对	物流未校对，不可引用
试算区	试算工作区 · 数据不可签署
STALE	上游数据已变更，当前结果可能失效
假设	该结果基于假设输入
门禁	当前状态不允许此操作
无权限	无权限执行此操作
AI 未启用	AI 功能未启用
12.4 修订记录
**状态标记约定**（本 SPEC 描述实现状态时使用；**不写批次概念** ——
本文件是需求规格说明书，不认识「本批」「某某批次」）：

- ✅ 已实现且可用
- ⏳ 未实现，已排期（附归属）
- ❌ 明确不做（附理由）
- （无标记）= 纯需求描述，未涉及实现状态

版本	日期	修改	编制
V1.0	2026-09-15	初始版本，冻结全部裁决	联合项目组
V1.1	2026-09-17	P5-1-4 VESSEL / P5-2-4 SEP_EQUIP / P5-3-6 PSV 设备计算 Page §7.11.3-5：①VESSEL CalculateRequest 由扁平工艺字段改为嵌套 sizing{SizingInputSchema} + hydraulics{HydraulicsInputSchema}（app/api/v1/vessel.py:46-78）；②SEP_EQUIP / PSV source_stream_id+device_type+params 扁平结构对齐后端 OpenAPI；③StateBadgeModule 扩展 +VESSEL/+SEP_EQUIP/+PSV（4 态子集）；④V1.0 SPEC §7.11.3-5 详细字段章节暂缺，本期仅落地导航与最小 Page 渲染，详细字段以 plan PCS-PLAN-P5-DEVICE-EQUIPMENT.md + 后端 OpenAPI 为准，SPEC 详细字段章节 P5-3 闭环后追加（TODO-2026-09-17-01）。	Claude Code
V1.2	2026-09-17	P5-3 闭环后追加 §7.11.5 PSV 详细字段章节（解决 TODO-2026-09-17-01）：输入字段（source_stream_id + relief_scenario + scenario_params 4 种 Input 路由 + sizing_params + standard_code/version + blowdown_fraction 5% + inlet/outlet_size）；输出字段（calc_id + record_hash + lineage_ids + outlet_stream_id + result 含 aggregate / relief_area / orifice / standard_refs_json / formula_ref_json）；设计阶段 BASIC ≤25 列 / DETAIL 完整；出口流 source_type=PSV_CALCULATED；项目标准配置 GET/POST 端点（GET ACL：DESIGNER+，POST ACL：PROCESS_CONTROLLER+，CUSTOM 必填 approval_json + approved_by）；错误码 PSV_INPUT_ERROR / PSV_PROFILE_CONFLICT / PSV_STANDARD_NOT_CONFIGURED / STREAM_NOT_CHECKED / SIM_STREAM_NOT_FOUND。	Claude Code
V1.3	2026-09-17	P5-4 闭环后追加 §7.11.6 HEAT 详细字段章节：①设计阶段单层（无 BASIC/DETAIL 分级；HeatResult 模型 pcs-backend/app/models/calc.py:456 不含 design_stage 字段，VESSEL/PSV/COLUMN 三表 design_stage 下沉不覆盖 HEAT）；②输入字段（POST /api/v1/heat/import-htri，multipart/form-data：file HTRI Xist v6.0 .txt + project_id + workspace_id + equipment_no + tag_number + exchanger_category ∈ SHELL_TUBE/AIR_COOL/PLATE + equipment_name? + source_stream_id? — 提供则创建 HEAT_CALCULATED outlet stream）；③输出 ImportHtriResponse 201（calc_id + record_hash 16 hex + project_id + equipment_no + tag_number + exchanger_category + duty_w HTRI 热负荷 W + outlet_stream_id + outlet_stream_name HEAT_EXCHANGE 后缀）；④详情 GET /api/v1/heat/{heat_id} 200 HeatResultResponse（calc_id + record_hash + tag_number + equipment_no/equipment_name + exchanger_category + duty P7 UTIL 消费 + input_json/output_json 双轨 + output_json.total_weight_kg 字段可读 P7 UTIL）；⑤重量估算 POST /api/v1/heat/{heat_id}/weight-estimate 200 WeightEstimateResponse（请求体 22 字段 TEMA 9th 几何参数，必填 4 项：tema_type/shell_id_m/shell_length_m/shell_thickness_m；默认 18 项：material/head_*/flange_*/nozzle_*/saddle_*/tube_*/baffle_*；响应 total_weight_kg + shell_total_kg + 9 段 segments 拆分：TEMA 9th 5 段壳体 cylinder/heads/flanges/nozzles/saddles + tube + baffle + channels + shell_total 累加 + formula_ref 顶层含 TEMA 版本 + 各段标准 + clause）；⑥出口流 source_type=HEAT_CALCULATED + change_type=HEAT_EXCHANGE + upstream_equipment_type=HEAT + sign_status=DRAFT + outlet_stream_name = {source}-{HEAT_EXCHANGE}-{uuid 短码}；⑦错误码 HEAT_INPUT_ERROR 422 / HEAT_NOT_FOUND 404 / HEAT_PROJECT_MISMATCH 422 / SIM_STREAM_NOT_FOUND 404；⑧ACL DESIGNER/PROCESS_CONTROLLER/SYSTEM_ADMIN（与 PSV/VESSEL/SEP_EQUIP 一致）。	Claude Code
V1.4	2026-09-17	P5-3 PSV 泄放工况多选 + SUP-P5-PSV-002 §5.1/5.2 安全阀选型前端部分：①泄放工况由单选 Select 改 mode="multiple"（FIRE/CLOSED_VALVE/REACTION_RUNAWAY/THERMAL_EXPANSION 任意组合勾选），onCalculate 对每个 scenario 并行 POST /api/v1/psv/calculate（Promise.all），取 orifice.actual_area_m2 最大者为主导工况；结果区新增"多工况对比表"（每 scenario 一行：工况/孔口/actual_area_m2/泄放面积/record_hash，max 行高亮"最大（主导）"金标）；②SUP-P5-PSV-002 §5.1 新增"安全阀选型"Collapse（位于"泄放工况"之上），6 字段 UI：阀体型式 Radio.Group（SPRING_LOADED 默认 / BALANCED_BELLOWS / PILOT_OPERATED / RUPTURE_DISC）+ 阀体材料 Select（CARBON_STEEL/SS304/SS316 默认/SS316L/ALLOY）+ 入口尺寸 Select + 出口尺寸 Select + 超压百分比 InputNumber（2%~10%）+ 孔口手动 override Select（API 526 D~T 顺序，可空 → 自动选型）；③§5.2 联动规则前端实现：阀体型式 ∈ {PILOT_OPERATED, RUPTURE_DISC} → 黄色 Alert 警告 + 提交按钮 disabled；blowdown_fraction 越界 → 前端阻止；orifice_override < 计算孔口（ORIFICE_ORDER 索引）→ 计算后阻止提交；④§4.2 G7/G8/G9 错误码前端解析（后端 extra='ignore' 静默兼容，等后端契约扩展后自动激活）：PSV_PILOT_OPERATED_NOT_SUPPORTED / PSV_RUPTURE_DISC_NOT_SUPPORTED / PSV_ORIFICE_OVERRIDE_TOO_SMALL；⑤types/psv.ts 新增 PsvValveType / PsvBodyMaterial 枚举 + 3 新字段（valve_type/body_material/orifice_override）扩展 PsvCalculateRequest；⑥SPEC SUP-P5-PSV-002 V1.0 状态：待评审（本批次仅落地前端部分，后端契约扩展待 SPEC 评审通过后启动）。	Claude Code
V1.5	2026-10-06	P7 Sprint 4 S4-2/S4-3 落地反馈（docs/PCS-NOTE-SPEC-3.2.4(3)-结论档数修订-2026-10-06.md）：①§7.14「结论」枚举由 3 档（合格/警告/不合格）扩为 4 档，追加「不可判」UNVERDICTABLE，语义为「判不了」而非「不合格」，且与不合格一并阻断确认门禁（fail-closed：把不可判并入合格会让 §3.2.4(4) 的确认门禁形同虚设，一个从未被测量的值能拿到「已确认」）；②同批登记 pcs-backend/app/api/v1/supplier.py 的 5 条端点实际发布在 `/api/v1/equipment/...` 而非本 SPEC 早期描述的 `/api/v1/equipment-list/...`（后者是另一个已挂载 router，按 SPEC 写的客户端会 404，且该 404 与「设备不存在」不可区分），登记见 `docs/PCS-NOTE-SPEC-3.2.4(3)-结论档数修订-2026-10-06.md` 关联的 SPEC-ADD-002；③Excel 批量导入端点（S4-1 裁决不实现）已在 SPEC 侧标注删除线。	Claude Code
V1.6	2026-10-20	P9A 新增 §5.5 参与人员门禁（依据 ADR-0050，用户 2026-10-20 裁决）：①§5.5 新增两种角色口径（全局角色 / 签署职责，后者为 `Project-` 前缀 + 全局角色名的机械派生）与三条门（可创建 / 可审阅 / 可签署）及未参与时的前端表现；②新增项目两态（DRAFT 准备中 / ACTIVE 进行中）与转态前置；③新增 5 个错误码（PROJECT_TASK_NOT_ASSIGNED / PARTICIPANT_NOT_ASSIGNED / PROJECT_NOT_STARTED / PARTICIPANTS_LOCKED / QUALIFICATION_NOT_MET）；④明确 §5.2 记录态门禁与 §5.5 项目内分工门禁**同时**满足才放行；⑤**连带修正**：文件头「当前版本」原为 V1.4，而 §12.4 修订记录已到 V1.5 —— 版本漂移，本次一并校正为 V1.6；⑥本版**不含** ADR-0047 / ADR-0049 承诺要写入的 P9A-OBS-001~004 / P9A-NOT-001~006 条款（至今未写，欠账登记在 ADR-0050「尚未解决」）。	Claude Code
V1.7	2026-10-20	P9A-4 D1 新增 §6.21 EditLockIndicator（依据 ADR-0048，编辑锁 = Redis 体验层 + DB 正确性层两层锁）：①新增 P9A-LCK-001~005 五条（取锁 / 60s 心跳 / 只读化边界 / 降级横幅 / 与保存冲突的分工）；②§3.2 TopBar 增「编辑锁降级横幅」一行（文案取后端 message 原文，前端不改写）；③明确「他人持锁」只禁用保存、不阻断浏览复制，禁用原因写「谁在改」而非「无权限」；④明确「我拿到锁」不等于「保存一定成功」（保存冲突由 record_hash 比对裁定）。本版不含 ADR-0047 / ADR-0049 承诺的 P9A-OBS-001~004 / P9A-NOT-001~006（仍欠账）。	Claude Code
V1.8	2026-10-20	P9A-4 D2 补 §6.21 P9A-LCK-006（保存请求的并发基线与 409 契约，依据 ADR-0048 §⑥§⑦）：①PATCH 请求体**必填** expected_hash（可选 expected_updated_at），**不带基线 ⇒ 409**（服务端无法判定并发 ⇒ 不得放行）；②给出 409 响应体全文（仓库统一错误信封 `{code, message, detail, trace_id}`，冲突对象在 `detail.conflict` —— ADR-0048 §⑦ 原文的顶层三字段已按仓库信封归一，ADR 已修订）；③前端按 basis 三值分流文案与动作（record_hash / updated_at / no_baseline），**不得自动重试**；④changed_by / changed_at 为 null 时不得用 updated_at 冒充；⑤「查看差异」靠审计里的 changed_fields（字段名列表）。	Claude Code
V1.9	2026-10-20	P9A-4 D3 补 §6.7.1 变更影响的「确认」动作（P9A-CIA-001/002，依据 ADR-0048 与 P9-Prep 交付面清单 §3）：①新增两个**不可合并**的端点 —— `confirm`（系统按哈希判定分流：结果不变 ⇒ 免凭证回 CHECKED；结果变化 ⇒ 进 CHANGE_PENDING 要求重新签署）与 `manual-adjust`（人工判定，reason 必填，限权 + 审计）；②明确按钮文案随响应的 decision 分流、不得自动重试；③登记 record_type 词表差（类名 vs 表名，TODO-060）。	Claude Code
V2.0	2026-10-20	P9A-5 Task A 归一 `record_type` 词表（TODO-060）：①**全仓只有一套词表** —— `RECORD_TYPE_REGISTRY` 的键，取代此前 `/change-impact`（键）与 `/locks`+`/results`（表名）的分叉；⚠️ 推翻了 V1.9 登记的「§6.7.1 用类名」—— 实测注册表 21 个键里 **5 个 ≠ 类名**（`cv_result`/`restriction_result`/`flare_system_result`/`cooling_tower_result`/`psychro_result`）⇒「类名」不是一套词表；②**破坏性变更**：`/locks/{record_type}` 三端点改为只接受注册表键、**并校验**（未登记 ⇒ 404）。原先完全不校验 ⇒ 传错拼写 200 成功、锁写进 `lock:edit:{错拼写}:{id}`，与正确拼写**互不可见** ⇒ 两个人能同时编辑同一条记录；且 `has_conflict_detection(错拼写)`=False 会让降级横幅**错误地**说「本次编辑无冲突检测」；③`{record_type}` 参数在 OpenAPI 里带 `enum`（前端不必再读 SPEC 源码才知道取值）；④SPEC §6.7.1 与 §6.21 的词表句同步修订。**风格不统一**（3 snake + 3 Pascal）是 `RECORD_TYPE_REGISTRY` 的历史遗留（TODO-055）⇒ 统一风格要动 `/change-impact` 与 `/records/{module}` 两个已发布契约 + 存量 DB 列，本版不做。	Claude Code
V2.1	2026-10-21	P9A Z 收口补写 **ADR-0047 §后果 / ADR-0049 §⑥ 承诺而至今 0 命中的 10 条 SPEC 条款**（P9A-OBS-001~004 / P9A-NOT-001~006，V1.6/V1.7 两版都登记为欠账）：①新增 **§6.22 TodoPanel**（P9A-NOT-002 待办实时计算 —— 待办**不落库**，真值是「签署矩阵当前步骤 × 当前用户角色」；`GET /todos` 逐字字段；`total` ≠ `items.length` 时计数用 `total`；待办为空不得断言「你没有待办」—— 也可能是无签署职责）；②新增 **§6.23 RealtimeStatus**（P9A-NOT-005/006 —— `WS /api/v1/ws/notifications` 的下行帧逐字取实现；**真值是 `notifications` 表**，WS 只是及时性通道，「WS 推送成功」≠「通知已送达」；重连走 `?after=<last_seen>` 补齐；降级读 `/health` 的 `realtime`/`realtime_reason`，`realtime` 只承诺 **pub/sub 可达性**、**不得**用于 liveness/readiness；降级 ⇒ 自动切轮询，通知**仍可达**，横幅**不阻断**）；③新增 **§6.24 WorkflowProgressPanel**（P9A-OBS-001~004 —— `GET /workflow-progress/{workflow_type}/{workflow_id}`；`{workflow_id}` **多态**（SIGN→版本 ID，其余→交付物 ID）；**五态不得归并成三态**（PENDING 与 SKIPPED 都是「没完成」但语义不同）；**不得显示百分比**（`total` 是节点数不是工作量）；观测层**保证「流程进度可信」不保证「通知已送达」**；CHANGE_NOTICE 写入点当前不可达 ⇒ 该类型面板恒为空，前端不得显示成「流程异常」）；④**扩写 §6.20**：通知条目**逐字绑定契约**（`kind`/`title`/`body`/`created_at`/`read_at`/`detail`）、未读判定 = `read_at` 为 null、铃铛红点 = 响应 `unread_count`（**不是**前端数 `items`）、`kind` 只有后端四值（**不得**映射成自造三档分类）、标已读后**重新拉列表**、通知**只保留 30 天**；⑤**补齐 §6.20 四个分组的数据来源**（V1.0 只锁了分组名没锁来源，P9A 交付了「通知」与「待办」两个来源）：待办 ← `GET /todos`（**不是**通知）、变更 ← `kind=CHANGE_NOTICE_APPROVED`、系统 ← 其余三种 kind、全部 ← 全部**通知**（不含待办）。	Claude Code
V2.2	2026-10-27	P9B-2 T2（TODO-054 · R-17）—— **契约破坏性变更**「送审选角色」取消：①§6.3 `DRAFT` 态的「提交批准」**没有角色选择器** ⇒ 批准链由**后端**从**项目绑定的 `module='RECORD'` 签署矩阵**推导 ⇒ `POST /records/{module}/{id}/submit-approval` 的请求体**只收** `{reason?}`（**不再收** `approval_role` / `approval_depth`，多传 ⇒ 422）；②项目**没绑** RECORD 矩阵 ⇒ 前端送审按钮**禁用** + Tooltip「项目未绑定记录级签署矩阵」，后端 **422** `RECORD_APPROVAL_MATRIX_NOT_BOUND`；③矩阵**第 1 步**角色 == 当前用户 ⇒ 送审按钮**禁用** + Tooltip（替代原「排除自己的角色」的选择器），后端 **403** `APPROVAL_SELF_REVIEW_FORBIDDEN`；④「通过 / 退回（当前步骤角色）」的「当前步骤角色」改由**矩阵**给出 ⇒ 中间步骤批完后后端把 `approval_role` **推进到链上下一步的角色**；⑤后端 `TRANSITION_ROLES[PASS_CHECK]` / `[REJECT_CHECK]` **新增 REVIEWER**（内置记录级矩阵 CHECKER→REVIEWER→APPROVER 的第 2 步是 REVIEWER，不加则第 2 步**谁也批不了**且前端 meta 驱动会禁用按钮）；⑥`approval_depth` 语义**不变** = 链的**总步数**（`approval_step` = 当前步）⇒ N 步链恰好批 N 次。	Claude Code
V2.3	2026-10-27	P9B-2 **最终整支评审的修复批**（R-12b / RF-2 / RF-16 / T4 Step 7 的欠账）：①**自审判据从「第 1 步」改成「任一步」** —— 后端 `APPROVAL_SELF_REVIEW_FORBIDDEN` 判的是「提交人自己的角色出现在批准链**任何一步**」（只挡第 1 步会留下「在第 2 步自己批自己」的洞）⇒ V2.2 的表写窄了 ⇒ 前端只挡第 1 步 ⇒ APPROVER 之类的角色点了必吃 403 ⇒ **前后端判据必须同口径**；②**项目没绑 RECORD 矩阵 ⇒ 前端禁用送审 + Tooltip「项目未绑定记录级签署矩阵」**（V2.2 ② 此前只是**承诺**，代码里没有这个分支 ⇒ 本批补齐；⚠️ 「拉取失败」与「没绑」必须**分开**：拉失败 ⇒ 前端不知道 ⇒ 不猜 ⇒ 不禁用，后端 422 兜底）；③**行内变更动作降级**（R-12b）—— `CHECKED → 变更申请` 与 `CHANGE_PENDING → 提交变更完成` 是**状态机事件** ⇒ 只在**详情抽屉**的 `RecordActions` 里出现 ⇒ 行内只留**两个非状态机动作**（`change-notice` 建单 / `change-notice/cancel` 作废，都发生在 CHANGED 态）⇒ 同一状态**不会有两个入口**；④**行内「建单」也加角色闸**（RF-1）：角色取 `meta/state-machine` 的 `INITIATE_CHANGE.allowed_roles`（**页面取一次**传下去 ⇒ 不是每行一次 ⇒ 无 N+1）⇒ 角色不够 ⇒ 禁用 + 写明原因；⑤**三个变更动作的理由必填**（后端 `ChangeActionRequest.reason` = `min_length=1` ⇒ 空理由直接 422 ⇒ 此前「放弃变更」在 UI 上**永远点不动**，且它是变更单唯一的退出路径 ⇒ 卡死）；⑥**§6.3 的状态→按钮表 vs `meta/state-machine` 的逐条比对**（T4 Step 7 的欠账，本批补登记）：`meta` 在 **IN_APPROVAL / CHECKED / STALE / CHANGE_PENDING / CHANGED / REVERSAL_PENDING** 六个态都含 **OBSOLETE**（后端允许**任意态**弃用）⇒ 本表这六行**漏了**「弃用」⇒ 以前端为准补上；反向地本表有「创建交付物 / 确认并重算 / 手动调整」三个按钮而后端**没有对应端点**（meta 里对应的是 `MARK_STALE` / `RESOLVE_STALE_NO_CHANGE` / `RESOLVE_STALE_CHANGED`）⇒ **按钮表以 `meta/state-machine` 为准**（它是后端从 `ALLOWED_TRANSITIONS` 生成的），本表的三处措辞留待下次修订；⑦本版**不含**交付物级签署写面（`DeliverableSignDialog`）与 ADMIN 两页的条款（它们在 §7.19 / §7.20 ⇒ 见对应章节）。	Claude Code
V2.4	2026-10-28	P9B-2 **延后的 minor 批**（Batch B~F）—— 前端行为补登记：①**§7.20 新增「建项目」页**（`/admin/projects`，**SYSTEM_ADMIN 才可见** —— 后端 `POST /projects` 同口径）：8 个必填字段（后端 `ProjectCreate`：project_no / project_name / owner_company / location / project_type / design_phase / unit_system / workspace_id）+ `product_category`（契约枚举 REFINING / ETHYLENE / OTHER，**电折标口径由它派生** —— 炼油 / 乙烯用**等价值** 0.21，其余用**当量值** 0.086 kg 标油/kWh）；**工作区只能选已存在的**（`projects.workspace_id` 是 FK ⇒ 后端不建孤儿项目 ⇒ 404；⚠️ **V2.5 起只收 FORMAL** ⇒ 非 FORMAL 工作区改 **422** `WORKSPACE_NOT_FORMAL`，404 只留给「工作区根本不存在」）；建完**明说**「已自动绑定记录级签署矩阵，可以提交批准了」（后端**同一事务**里绑 ACTIVE 的 RECORD 矩阵 ⇒ 不说 ⇒ 用户以为还要去矩阵页手动绑）；②**§3.3 菜单「系统」组**同步加「建项目」（与 §7.20 对齐）；③**审计日志页**：表格改**服务端分页**（页数由后端 `total` 决定 —— 此前前端分页 ⇒ 永远只有 50 行却写「共 N 条」）；导出用**已应用**的筛选条件（点「查询」时冻结，不是输入框实时值 —— 否则 CSV 与屏幕上的行对不上），输入框改了没点「查询」时**明说**；截断判据 =「结果集**比上限还大**」（恰好 5000 行**不是**截断）；导出**第一列是 `audit_id`（LogID）** —— 同一秒的多条记录靠时间戳分不开 ⇒ 没有 LogID 就**无法回指**原审计行；④**权限错误提示不可关闭**且**不渲染空表**（关掉退化成「共 0 条」的空表 ⇒ 读成「系统里什么都没有」⇒ 真相是「你没权限」）；⑤**ADMIN 用户列表**补 `email` / `department` / `last_login_at`（后端 `AdminUserOut` 本来就返回）；**停用要二次确认**（停用 ⇒ token_version 递增 ⇒ 在手 refresh 全失效 ⇒ 误点即误伤）；⑥**交付物进度页**：动作时间线被截断时**明说**「只显示最近 N 条（共 M 条）」。	Claude Code
V2.5	2026-11-02	P9B-2R **评审修复批**（P9B-2F）的契约面登记：①**「建项目」的工作区只列 FORMAL**（评审 #4）—— 后端 `POST /projects` 现在**只收 FORMAL 工作区**，非 FORMAL（PERSONAL / TEMPORARY）⇒ **422** `WORKSPACE_NOT_FORMAL`（**取代** V2.4 那一版的 404；404 仍保留给「工作区根本不存在」）—— 理由：非 FORMAL 项目**永远送不了审**（下游每个签署动作都过 `require_formal_project_workspace`）⇒ 收下它等于建一个半成品却回 201 + 「已自动绑矩阵，可以提交批准了」的**假承诺**；前端 `listWorkspaces` 在 **api 层**过滤掉非 FORMAL ⇒ 下拉里只给 FORMAL（⚠️ 过滤在 api 层 ⇒ 未来任何调用方拿到的都是子集，不只是本页）；②**`project_no` 全局唯一** ⇒ 重复编号 ⇒ **409** `PROJECT_NO_CONFLICT`（取代「500 = 服务器坏了」的读法 —— 表单超时重提 / 手输已有编号都会走到，这是**可操作的冲突**）；⚠️ 业务错误码在 OpenAPI 的 `responses=` 里**仍未逐个登记**（仓库级 TODO-096），⇒ 上面两个码目前靠**运行时响应**与本条 SPEC 表达，契约消费者按 TODO-096 那一族一并处理；③**交付物 `sign_status` 的词表进契约**（评审 #6）—— 后端 schema 声明成 `DeliverableSignStatus` 枚举 ⇒ OpenAPI 带 `enum` 4 值（DRAFT / PENDING / APPROVED / OBSOLETE）⇒ 前端的 union 改**契约派生**，不再手写（⚠️ 交付物是 **4 态**，**不是**记录侧的 9 态 `RecordSignStatus9` —— 两套词表长得像，复制粘贴最容易出错）；④**记录级批准链的快照语义进契约**（评审 #1 / #8）—— `submit-approval` / `approval-step` 的端点描述改写为「**submit 时冻结链 → 中间步骤只读快照 → 每一步都重断言提交人**」，并列出 403 `APPROVAL_SELF_REVIEW_FORBIDDEN` / 409 `APPROVAL_SUBMITTER_UNKNOWN` / 409 `APPROVAL_NOT_ACTIVE` 等错误码；⑤**存量行**（快照列落地前就在审批中）由后端从**审计流水**反推提交人并在**首次触达就冻结**一条链 ⇒ 自审保护对存量行同样生效（`APPROVAL_SUBMITTER_UNKNOWN` = 提交人无从反推 ⇒ 响亮拒绝推进，不放行）。	Claude Code

V2.6	2026-11-03	P9B-3 契约面登记（系统参数页 + SIM 物流前端）：①**§7.20.1 新增「系统参数」**（`/admin/system-settings`，SYSTEM_ADMIN 才可见）—— 键值表 + 值是 JSONB（输入框给 JSON 文本，保存前 `JSON.parse`，解析失败**就地报错不发请求**）+ **批量保存一次 PUT 提交全部改动**（事务内全改或全不改；不做逐键 PATCH）+ 审计 `SYSTEM_SETTINGS_UPDATED` + 错误码 `HTTP_403` / `SYSTEM_SETTING_NOT_FOUND` + **已知限制：只能改已有键的值，不能新增键**（键的集合由开发者控制，值由管理员控制）；②**§7.20 的「角色分配」/「AI 开关」/「Prompt 模板」标 ⏳**（未实现，附归属）+ **§7.21 补 AI 开关与 Prompt 模板的状态表**（后端表/API 与前端页均 ❌ 未实现，消费者无 —— AI 助手本身未实现 ⇒ 现在做要全部推翻）；③**§7.7.1 改写**（工具栏「批量提交校对」标 ⏳，行操作「校对」= **单条** `POST /streams/{id}/submit` —— 两者不矛盾；**「来源」= `streams.source` 的 4 值**（MANUAL / SIM_IMPORT / EXCEL / LAB）⇒ **不是**记录侧 `source_type` 的 13 值，前端**只消费 `source`**；筛选四项均随选择重新请求后端、按 AND 组合）；④**§7.7.2 补合计校验口径**（纯物质可无组成 `null` ⇒ 跳过；**空对象 `{}` 视为未填写 ⇒ 拒绝**；有内容校验 |合计−100%| ≤ 0.5% ⇒ 底部标红并阻断提交校对）+ **校核记录 Tab 的数据来源**（`GET /audit-logs?resource_type=streams&resource_id=<id>` ⇒ 按 `detail_json.transition` 过滤 `SUBMIT_FOR_CHECK` / `PASS_CHECK` / `REJECT_CHECK`，其它 transition 不显示；`detail_json` 是任意 object ⇒ 前端**防御性**读）；⑤**§7.7.3 补「手工」分支的步骤口径**（校验 → 写入 → 估算 → 提交；**物性估算失败不阻塞提交校对**（提示但可继续）；**校验有红项 ⇒ 「写入 DRAFT」禁用**）+ Excel 列映射标 ⏳；⑥**§12.4 加状态标记约定**（✅ / ⏳ / ❌ / 无标记）—— 本 SPEC **不写批次概念**。	Claude Code
V2.7	2026-11-03	P9B-3 §7.7.1 物流列表落地修订：①**「物流号」列标 ⏳** —— 契约里**没有**物流号（`tag_number` 随「物流没有位号」的裁决删除）⇒ 首列用「名称」当标识（沿用 2026-10-19 的裁决）；②**工具栏状态落到 SPEC**：「导入」✅ / 「新建物流」⏳（手动向导未实现）/「导出」✅（导出当前**筛选后**的行 · CSV · UTF-8 BOM · RFC 4180 转义）/「批量提交校对」⏳；③**行操作「变更」的口径**（`POST /streams/{id}/initiate-change`，CHECKED → CHANGE_PENDING）；④**「引用 📎×N」列仍 ⏳**（后端不返回该字段 · 口径未定）；⑤**「来源」只消费 `streams.source`（4 值）**，列表列与筛选都**不出现** 13 值的 `source_type`。	Claude Code
V2.8	2026-11-03	P9B-3 §7.7.3「手工」分支落地修订：①**§7.7.1 工具栏「新建物流」⏳ → ✅**（手动创建向导已落地：`/sim/streams/new`，**独立页面**，不塞进导入向导）；②**§7.7.3 的「手工」分支步骤口径确认落地**（基本信息 → 组成 → 状态点 → 校验 → 写入 DRAFT → 物性估算 → 提交校对；**顺序固定**为 校验 → 写入 → 估算 → 提交；**物性估算失败只提示、不阻塞提交校对**；**校验有红项 ⇒「写入 DRAFT」按钮禁用**）；③「来源」在向导里**不暴露**（手工新建 ⇒ 来源固定 `MANUAL`，由后端 `source` 缺省值兜住）；④**写入成功后留在向导**（后面还有估算 / 提交两步）⇒ 跳回物流列表发生在**提交校对成功**之后。	Claude Code
V2.9	2026-11-03	P9B-3 §7.7.2 物流详情落地修订：①**7 个 Tab 全部落地**（基本信息 / 组成 / 物性 / 状态点 / 设备连接 / 血缘 / 校核记录）⇒ 详情页改成 **Tab 宿主**，内容下沉到 7 个 Tab 组件（每个 ≤ 150 行）；②**「组成」Tab 底部合计校验**（100±0.5%，与后端送审门禁**同口径**：值域是 0~1 的小数 ⇒ `|合计 − 1| ≤ 0.005`；`null` 跳过 / `{}` 标红；**非数值组分不计入合计**并标出）；③**「校核记录」的数据源限 SYSTEM_ADMIN**（`audit_logs` 无 `project_id` ⇒ 无法按项目守卫）⇒ 非管理员看到「无权查看」而不是空白；④「设备连接」只显示**上游**（物流自身字段）⇒ 下游看「血缘」Tab；⑤「血缘」Tab 如实列出后端返回的 root/upstream/downstream（**不**套前端合成的 `{center,nodes,edges}` 形状）。	Claude Code
V2.10	2026-11-03	P9B-3b §7.7.1 批量「提交校对」落地修订：①**工具栏「批量提交校对」⏳ → ✅**（`POST /streams/batch-submit`，**207 Multi-Status**：成功与失败**分两张清单**；⚠️ 207 是 2xx ⇒ 客户端**不会**自动报错 ⇒ 必须自己看 `failed`；**部分成功** —— 一条失败**不回滚**其它条）；②**幂等**（批次内按 id 去重；已 `IN_APPROVAL` 记**成功** + `note=already_in_approval`，**不重复写审计**）；③**上限**取系统参数 `stream.batch_submit_limit`（默认 100，超出 ⇒ **422** `SIM_STREAM_BATCH_LIMIT_EXCEEDED`，整批拒）；④**审计 N+1**（每条真正转移 1 条 `RECORD_TRANSITION` + 批次 1 条 `STREAM_BATCH_SUBMITTED`）；⑤**预演** `dry_run=true`（不改状态、**不写任何审计**，只返回预判结果）。	Claude Code
V2.11	2026-11-09	P9B-4 紧急批次（物流面项目守卫 + review-log）落地修订：①**§7.7.2「校核记录」Tab 的数据源改写** —— 从 `GET /audit-logs`（限 SYSTEM_ADMIN ⇒ 非管理员「无权查看」）改成 **`GET /streams/{id}/review-log`**（**项目守卫**端点 ⇒ 设计师能读到**自己物流**的校核经过）；**过滤搬到后端**（只返回 SUBMIT_FOR_CHECK / PASS_CHECK / REJECT_CHECK 三条 ⇒ 前端**不得**再过滤一遍）；响应是**具名 schema** `ReviewLogItem`；**无记录 ⇒ 200 + []**；**跨项目 ⇒ 404**（与「不存在」逐字同形）；②**§5.4 物流引用门禁** —— 补上**项目级访问守卫**后，「无权」与「不存在」必须**逐字同形**（否则可枚举 UUID）⇒ 物流的 20 个端点/路径统一按 404 处理（⚠️ **2026-11-10 补充**：**批量端点** `POST /streams/batch-submit` 是例外 —— 它返 **207**，跨项目条目以**失败项** `reason=SIM_STREAM_NOT_FOUND` 表达 ⇒ 与「真不存在」的失败项**逐字同形**⇒ 枚举向量同样守住，只是**整体状态码**不是 404）。

V2.12	2026-11-10	P9B-4 T0-B（账号状态判定 · TODO-132）落地修订：①**§7.1 补「停用用户的会话」** —— 用户被停用（`users.status = DISABLED`）⇒ 其**在手 access token 立即失效** ⇒ **下一次请求**返 **401 `USER_DISABLED`**（不必等 token 过期，也不必等 refresh）⇒ 前端按**普通 401** 处理（跳登录页）；⚠️ **用户可见的行为变化**（此前「停用」只在**登录时**拦 ⇒ 在手 token 仍可用至多 30 分钟 ⇒ 「停用」形同虚设）；②**判定在 actor 层**（不是项目守卫层）⇒ 一处判定、全局生效（含 SYSTEM_ADMIN bypass）；③**`users` 表无该 `user_id` 的行 ⇒ 放行**（mock 登录不落 users 表 · ADR-0046 §③b ⇒ 判拒会让 dev/E2E 的 mock 登录全线挂掉）。**本版不含**任何页面布局/交互改动（纯会话语义）	Claude Code

V2.13	2026-11-11	P9B-4 T0-D（物流血缘 Tab · TODO-136）落地修订：①**§7.7.2「血缘」Tab 的数据源与形状** —— `GET /lineage/streams/{id}/graph` 返**具名 schema** `LineageGraphResponse` = `{root, upstream, downstream}` **三键**（⚠️ **不是** `{root, nodes}` —— 前端 `toRows` 依赖那三个键）⇒ 前端类型**契约派生**；②**「按源引用查」语义** —— 物流在血缘行里**从不作为 `record_type`** 存在（它是 `source_ref_type='Stream'` 的**源引用**）⇒ 后端走「按源引用查」⇒ **root 是合成的**（`data_lineage` 表里**没有**这一行；`lineage_id` = 确定性 uuid5 `lineage-root:streams:{id}`）；③**两套词表**（「来源」列）—— 血缘 Tab 的「来源」显示**计算来源**（`CALC` 等），物流本身的来源（`MANUAL` / `SIM_IMPORT` / `EXCEL` / `LAB`）在**基础信息** Tab ⇒ **根行**的来源带 Tooltip 标明「物流来源（录入通道）」；④**`TwoPhaseResult` 不支持血缘查询**（无 `project_id` ⇒ 无从守卫 ⇒ 404）；⑤**未登记的 `record_type` ⇒ 404**（fail-closed，与「记录不存在」逐字同形）。

V2.14	2026-11-11	P9B-4 T2（物流列表「引用 📎×N」 · TODO-108）落地修订：①**§7.7.1 的「引用」列 ⏳ → ✅** —— 口径**钉死** = **下游物流数**（`streams.upstream_stream_id`）+ **闪蒸结果数**（`flash_results.stream_id`）⇒ **不含**状态点（物流自己的子表）与设备引用（JSONB 数组 · 无索引 · 延后）⇒ 0 ⇒ 显示「—」；②**新增「口径 ≠ 删除门禁口径」的警示** —— 删除门禁（`_collect_references`）**含**状态点（状态点阻塞删除）⇒ 「引用 0」**不等于**「可以删」；③**后端** `StreamResponse.reference_count`（默认 0）+ `StreamService.reference_counts`（**两条聚合查询** ⇒ 整个列表 2 次往返 ⇒ **不是 N+1**）；④**不加**筛选、**不加**排序（§7.7.1 的四项筛选仍是工况/相态/状态/来源）。

V2.15	2026-11-11	**「引用 📎×N」的两条口径裁决**（Q7 / Q8 · 用户裁决 2026-11-11）：①**Q7 = ① 只算同项目** —— §7.7.1 的「引用」口径补上**项目隔离**：别的项目的引用**不计入**（后端 `StreamService.reference_counts` 的 `project_id` 是**必填关键字参数** ⇒ 忘传编译期就红 ⇒ 两条聚合各带一个 `project_id` 谓词）⇒ ⚠️ **今天数值不变**（`create_outlet_stream` 与 `flash_persist` 都强制同项目 ⇒ 跨项目引用**造不出来**）⇒ 这是**前瞻性保护**（DB 层**允许**跨项目：`streams.upstream_stream_id` 只是 FK、没有 project 约束 ⇒ 过滤必须落在**查询**上，不能指望写入方）；②**Q8 = ① 维持不计设备引用** —— §7.7.1 补上「设备引用为什么不算」（4 个 JSONB 列装的是 **PRO/II 的 stream tag 字符串**（非 UUID / 无 FK / 无索引）⇒ 只能按 `stream_name` **字符串 join** + 设备表**无 `project_id`** + JSONB 展开**全表扫** + 「进料/出料/塔侧线/计算器序列」**口径未定义**）⇒ 记录**触发翻案的条件** =「真有人问『这条物流被哪些设备用了』」⇒ 那时做成**详情页「设备连接」Tab 的反查**，**不是**列表页的每行计数；③**两条裁决都不改前端契约**（`reference_count` 字段与类型不变）⇒ 前端**零改动**。

V2.16	2026-11-12	**P9B-4 评审修复批**（ce-code-review 15 条 finding 的修复落地修订）：①**§7.1 补「停用的覆盖面 = 全部」**（评审 #16 · 用户裁决 2026-11-12）—— 停用判定**两个入口**都做：`current_actor`（业务端点）+ **`current_user`**（`GET /auth/me` + 6 个 `GET /meta/*`）⇒ **`GET /auth/me` 对停用用户返 401** ⇒ **不再有「僵尸会话」**；⚠️ **仍然成立的边界**：**角色变更不立即生效**（`access` token 不带 `tv`）；②**§7.1 补「长连接例外已消除」**（评审 #6）—— 通知 WebSocket 在**投递前复检**账号状态 ⇒ 停用用户的连接**关掉**、不再收到推送；③**§7.7.1 补「导出含「引用」列」**（评审 #27）—— 导出内容必须与屏幕所见一致（导出用 **0**、不用表上的「—」⇒ Excel 里能求和）；④**§7.7.2 补「一行一种表示」**（评审 #4）—— 三个血缘端点共用 `LineageNode` 具名 schema ⇒ 同一行在任何端点上逐字同形；⑤**§7.7.2 补血缘端点的角色门**（评审 #3）—— 与物流端点同一条白名单。**本版无任何页面布局/交互改动**（纯会话语义 + 导出口径 + 契约统一）	Claude Code
V2.17	2026-11-23	P10-I · T1 新增 **§7.18.1 待我审核**（审核者视角 · TODO-197）：①**为什么需要这一页** —— 草稿仅创建人可见（§3.2.2(6)）⇒ ⇒ 审核者在列表页找不到别人的草稿 ⇒ ⇒ 而创建人自己不能发布（自审禁止）⇒ ⇒ ⇒ 「创建 ⇒ 交审核者 ⇒ 审核者发布」这条链**在 UI 上断在第二环** ⇒ ⇒ ⇒ 本页补这一环（路由 `/report/review` · 数据源 `GET /api/v1/report-builder/definitions/pending-review`）；②**只读队列** —— 只显示元数据（名称/分类/创建人/作用域/创建时间）⇒ ⇒ **不带 `definition_json`** ⇒ ⇒ **没有**进编辑器的入口（编辑器仍只对创建人开放）；③**两个动作** —— 发布（`POST .../publish`，**不进编辑器**；403/404 各给一句可读提示，**文案取后端 `message` 原文**）/ 忽略（记**本机** `localStorage`，**不写服务端**）；⚠️「拒绝」不在本版（TODO-197b · P10-J）；⚠️ 忽略的键含 **`updated_at`** ⇒ ⇒ 草稿改过 ⇒ ⇒ 忽略自动失效 ⇒ ⇒ 它重新出现；④**队列口径与「可见性」分离**（两套规则不得混用）—— 公司级 = `REVIEWER+`；项目级 = `REVIEWER+` ∧ 本人有该项目授权；项目级无授权 = ✘；**本人创建的** = ✘（自审禁止 ⇒ 与 `publish()` 的 403 一致）；**`CREATOR_ONLY`** = ✘（它**没有「发布」这个动作**）；⑤⚠️ **权限错误不渲染空表** —— 非审核角色看到「需要审核角色」的提示而不是空表（空表会被读成「没有待审的」⇒ ⇒ 真相被读反）；⑥⚠️ **`CREATOR_ONLY` 的定义不能由他人发布**（403 `REPORT_DEFINITION_NOT_SHAREABLE`）⇒ ⇒ 且创建人自己也不能发布（自审禁止）⇒ ⇒ ⇒ **`CREATOR_ONLY` 的定义永远停在「草稿」态** ⇒ ⇒ ⇒ 「共享范围 = 仅创建人」这一档**实际不可发布**。本版**不含**「拒绝」动作（TODO-197b）与公司级模板执行（P10-J · TODO-177）。	Claude Code

V2.18	2026-11-24	P10-C · T1 新增 **§7.22 系统状态**（运维视角 · 只读 · 人裁 2026-11-24 的裁决 ②「后端聚合端点 + 前端页面」）：①**为什么不用 `/health`** —— `/health` 是 **liveness probe**（§6.23）⇒ ⇒ 恒 200 且**故意**只探 DB ⇒ ⇒ 前端据此渲染会**误导**（Redis 挂了在 `/health` 里看不出来）⇒ ⇒ 且 ADR-0049 §⑥ 明写：往 `/health` 上叠阻塞依赖 ⇒ ⇒ Redis 抖动 ⇒ ⇒ **服务重启循环** ⇒ ⇒ `/status` 是**独立端点**（`GET /api/v1/status` · 恒 200 · 五个组件的明细）；②**五组件** —— 数据库 / Redis / 任务队列 / LDAP + 总体状态 ⇒ ⇒ 枚举 `ok`/`degraded`/`down`/`unknown` 固定 ⇒ ⇒ 前端可可靠判断；③**恒 200** —— 组件挂了**页面也要打得开** ⇒ ⇒ 红了的是**组件字段**而不是 HTTP 码；③' **要登录** —— 端点吐的是**运维内部信息**（队列深度 / worker 心跳 / LDAP 主机 / DB 与 Redis 延迟）⇒ ⇒ 匿名可读 = 给外人一张**内部拓扑图** ⇒ ⇒ ⇒ ⇒ ⇒ 「恒 200」说的是「**组件**挂了仍 200」；④⚠️ **不含敏感值** —— 只报「通不通 / 有多深 / 什么时候心跳」⇒ ⇒ **不报** LDAP bind 密码 / DB 口令 / Redis URL；⑤**只读** —— 无写操作 ⇒ ⇒ 无需**角色**闸（但**要登录**）。本版**不含**监控栈（Prometheus/Grafana）与备份演练的**页面**（那两项是运维侧，不进 UI 契约）。	Claude Code

文档结束。

本文件为 PCS 前端编码的唯一 UI 依据。字段、类型、枚举、错误码以 OpenAPI + JSON Schema 为准。冲突时以 OpenAPI 为准，并登记修订。
V2.19	2026-11-24	P10-J · T2 新增 **§7.18.1「打回」动作**（TODO-197b · 2026-11-24 人裁四问全定）：①**状态模型 = 退回 DRAFT + 「被退回」标记** ⇒ ⇒ ⇒ **不新增 `REJECTED` 态** ⇒ ⇒ ⇒ 9 态机**一个字不改** ⇒ ⇒ ⇒ 「**待审**（DRAFT 且没被打回）vs **待改**（DRAFT 且被打回）是两个态」⇒ ⇒ ⇒ 队列**只装前者** ⇒ ⇒ ⇒ 打完回它**离开队列** ⇒ ⇒ ⇒ 创建人改稿（**改稿 ⇒ ⇒ 标记被清**）⇒ ⇒ ⇒ 它自动回来；②**可见性沿用 `visible_clause`**（创建人 ✓ · SYSTEM_ADMIN ✓ · 其余 ✘）⇒ ⇒ ⇒ **不新增可见性口径** ⇒ ⇒ ⇒ 队列口径与可见性口径继续**分离**；③**能改**（DRAFT 本就可编辑 ⇒ ⇒ 无需新动作） ⇒ ⇒ ⇒ ⚠️ 自审禁止不变（改完仍需审核者发布）；④**要通知**（复用 `STEP_RETURNED`「退回」 ⇒ ⇒ ⇒ `NotificationKind` 的**四值裁决清单不动**）；⑤⚠️ **打回要填原因**（创建人要看得懂要改什么） ⇒ ⇒ ⇒ 空原因 = 无信息 ⇒ ⇒ ⇒ 后端 400；⑥⚠️ **不写 `audit_logs`**（定义生命周期本来就不写） ⇒ ⇒ ⇒ **三个列 + 通知行**就是这次动作的痕迹 ⇒ ⇒ ⇒ 不动 `AuditAction` 那张**裁决过的**清单；⑦⚠️ **被打回的草稿不能直接发布**（409 `REPORT_DEFINITION_ALREADY_REJECTED`）⇒ ⇒ ⇒ 「被打回」= **等创建人改** ⇒ ⇒ ⇒ 若此刻还能发布 ⇒ ⇒ ⇒ 就是把**刚刚被自己打回的那一版**原样发出去 ⇒ ⇒ ⇒ ⇒ ⇒ 必须先改稿；⑧⚠️ **契约是增量**：定义响应多三个字段（`rejected_at` / `rejected_by` / `reject_reason`） + 一个端点（`POST /definitions/{def_id}/reject`）⇒ ⇒ ⇒ 前端类型已重生成。	Claude Code
V2.20	2026-11-25	新增 **§7.18.2 公司级模板「执行时选项目」**（TODO-177）：①**为什么**：公司级模板（`project_id IS NULL`）**不绑定项目** ⇒ ⇒ ⇒ 不选就执行 ⇒ ⇒ ⇒ **不带项目过滤的全库扫描** ⇒ ⇒ ⇒ 导出件混着别的项目的数据而**用户看不出来** ⇒ ⇒ ⇒ 这是「以为跑的是 A 其实是 B」类事故的**唯一闸门**；②**scope 解析规则**（服务端裁决）：项目级 + 不带 ⇒ ⇒ **定义自带项目**；项目级 + 带**别的** ⇒ ⇒ **400** `REPORT_PROJECT_SCOPE_MISMATCH`（**不静默忽略**）；公司级 + 带**有权**的项目 ⇒ ⇒ **请求指定的项目**；公司级 + 带**无权**的项目 ⇒ ⇒ **404** `PROJECT_NOT_FOUND`（与「不存在」同形）；公司级 + 不带 ⇒ ⇒ **400** `REPORT_PROJECT_SCOPE_REQUIRED`；③**必选、无默认**（2026-11-24 人裁）⇒ ⇒ ⇒ 也**不取**顶栏当前项目 ⇒ ⇒ ⇒ 用户**必须亲手选** ⇒ ⇒ ⇒ **不设二次确认弹窗**（人裁）；④⚠️ **作用域要在选中之前可见** ⇒ ⇒ ⇒ 定义下拉每项标「公司级 / 项目级」⇒ ⇒ ⇒ 否则用户选中公司级模板时界面**没有任何提示**说明它还要再选一个项目；⑤**候选按角色分**（普通用户 = `GET /user-projects/me` 的**自己的授权行** · `SYSTEM_ADMIN` = `GET /workspaces`）⇒ ⇒ ⇒ **不复用**顶栏 `useProjectScope` 的候选列表（那条「工作区」的腿按**所有权**过滤 ⇒ ⇒ ⇒ 授权被撤的项目仍在里面 ⇒ ⇒ ⇒ 用户选了才吃 404）；⑥**执行面板的选择是局部状态** ⇒ ⇒ ⇒ **不写**全局顶栏项目作用域；⑦**没选项目 ⇒ ⇒ 执行按钮禁用**（不给「点了才 400」）⇒ ⇒ ⇒ 同理**定义详情未到达**时也禁用；⑧⚠️ **错误按 `code` 分流**（`REPORT_PROJECT_SCOPE_REQUIRED` / `REPORT_PROJECT_SCOPE_MISMATCH` / `PROJECT_NOT_FOUND` / `REPORT_DEFINITION_NOT_FOUND` / `REPORT_DATASOURCE_NOT_PROJECT_SCOPED` 各一句「该干什么」）⇒ ⇒ ⇒ **文案取后端 `message` 原文**，前端只**补**下一步动作；⑨⚠️ **建定义时拒**「公司级 + 主数据源没有 `project_id` 列」（`DATALINEAGE` / `SUPPLIERS` / `CONFIG_ASSETS`）⇒ ⇒ ⇒ 那是「批量生产永远跑不了的死路」⇒ ⇒ ⇒ 在**源头**拦住（400 `REPORT_DATASOURCE_NOT_PROJECT_SCOPED`）⇒ ⇒ ⇒ 执行侧给**同一个可区分的错误码**（不与「没选项目」混用 ⇒ ⇒ ⇒ 用户选了也没用 ⇒ ⇒ ⇒ 必须能区分）；⑩**契约是增量**：`ReportExecuteRequest` 加**可选** `project_id`（`uuid`）⇒ ⇒ ⇒ 前端类型已重生成。	Claude Code
V2.21	2026-11-25	P10-K 新增 **§7.5 项目向导改 4 步 + 单位制换算口径** + **§7.10.6 的 12 项对应关系登记**（TODO-195 / TODO-203 / TODO-177b · 计划 `docs/superpowers/plans/2026-11-24-p10-k-spec75-project-wizard.md`）：①**4 步**（建项目 → 项目人员 → 选模板 → 确认）—— ⚠️ **BEDD 必须在项目建完后录**（2026-11-24 人裁：BEDD 是项目的基本依据文件）⇒ ⇒ ⇒ 第 4 步给「去项目录 BEDD」的**深链**入口 ⇒ ⇒ ⇒ **不嵌** BEDD 表单；②⚠️ **第 1 步建的项目一律 `status='DRAFT'`** ⇒ ⇒ ⇒ 中途弃单**可被识别**（运维一句 `status='DRAFT'`）⇒ ⇒ ⇒ 第 2/3 步失败 ⇒ ⇒ ⇒ **保留项目 + 明确告知 + 两个出口** ⇒ ⇒ ⇒ **不引入删除能力**（本仓没有删除项目的端点）；③⚠️ **向导不可重入** + **`/wizard` 挪进 admin 组**（第 1/2/3 步全是 SYSTEM_ADMIN 闸 ⇒ ⇒ ⇒ 非管理员**看不到入口**）；④**项目两态**（`DRAFT`/`ACTIVE`）—— 兑现 §12.4 V1.6 早就承诺过、但模型里一直没落地的旧承诺 ⇒ ⇒ ⇒ ⚠️ **它不是状态机**（今天**没有任何守卫读** `Project.status` ⇒ ⇒ ⇒ 零行为影响）⇒ ⇒ ⇒ 只**单向** `DRAFT → ACTIVE`；⑤**单位制切换**：**存储恒为 canonical（SI）** + 换算是**双向视图变换** + **下拉默认取项目值**、切换 = **页面临时覆盖**（不写项目）⇒ ⇒ ⇒ ⚠️ **只有 8 个字段能换算**（其余 10 个**标灰但仍可录入**、35 个无单位）⇒ ⇒ ⇒ ⚠️ **换算因子由后端拥有**（`UiSchemaField.unit_display`）⇒ ⇒ ⇒ 前端**没有换算表** ⇒ ⇒ ⇒ ⚠️ 但那是**约定不是类型** ⇒ ⇒ ⇒ ⇒ 后端漏填因子 ⇒ ⇒ ⇒ ⇒ 前端**标灰 + 提示**（不是静默不换）⇒ ⇒ ⇒ ⚠️ **提示文案按实际量纲生成**（不再用「1 bar = 100 kPa」那句 —— US 是 psi）⇒ ⇒ ⇒ ⚠️ **往返相对误差 ≤ 1e-9**（**14.5 psi = 99.97 kPa**，不是 100）⇒ ⇒ ⇒ ⚠️ **标签里不再写单位**（否则 US 模式下标签写 kPa、值是 psi）；⑥**§7.10.6 的 12 项对应关系登记**（**9 项已落 · 3 项待定**：默认单位制 / 默认模块启用状态 / BEDD_JSON 默认结构 ⇒ ⇒ ⇒ ⚠️ **2026-11-25 复核修正**：那三项**不是**「要求模板选择先于建项目」⇒ ⇒ ⇒ 「默认单位制」与「BEDD 默认结构」**都有落点**（`projects.unit_system` / `projects.bedd_json`）⇒ ⇒ ⇒ **不需要改 4 步顺序** ⇒ ⇒ ⇒ 「默认模块启用状态」是**概念缺口**（今天只在 **license 级**）⇒ ⇒ ⇒ ⇒ 待裁的是**三条规则**，不是顺序）⇒ ⇒ ⇒ ⚠️ **`record_approval` ↔ `signature_matrix` 互斥** ⇒ ⇒ ⇒ **一条模板填不满** ⇒ ⇒ ⇒ ⇒ 种子种**两条**；⑦**新错误码 / 端点**：`400 REPORT_TEMPLATE_MATRIX_NOT_FOUND` / `409 TEMPLATE_NOT_PUBLISHED` / `409 PROJECT_STATUS_TRANSITION_INVALID` / `409 PROJECT_STATUS_UNCHANGED` + `GET /project-templates` · `POST /projects/{id}/apply-template` · `PATCH /projects/{id}/unit-system` · `PATCH /projects/{id}/status`；⑧⚠️ **`UnitSystem`（SI/US）与 psychro 的 `METRIC/IMPERIAL` 是同一个轴、只是拼写不同** ⇒ ⇒ ⇒ **两套不要合并**（psychro 那套的 docstring 明写「不影响算法，仅标注」）⇒ ⇒ ⇒ 本 SPEC **登记**这层关系；⑨**契约是增量**：`ReportExecuteRequest` 之外的改动 = `ProjectOut` 加 `unit_system`/`status` + `UiSchemaField` 加 `unit_display` + 4 个新端点 ⇒ ⇒ ⇒ 前端类型已重生成。	Claude Code
V2.22	2026-11-25	**§7.10.6「项目模板」的 12 项 ⇒ ⇒ ⇒ 减到 11 项 + 两条规则落定**（同日人裁 D1/D2/D3）：①**D1 · 默认单位制 = 「默认值」** ⇒ ⇒ ⇒ **用户显式选过 ⇒ ⇒ ⇒ 不覆盖**（用户的显式选择优先）⇒ ⇒ ⇒ 「用户动没动过」**由前端判定**（向导持有表单状态）⇒ ⇒ ⇒ 前端传「**单位制由谁决定**」⇒ ⇒ ⇒ 后端**不猜** ⇒ ⇒ ⇒ 契约：`POST /projects/{id}/apply-template` 的 body 加 `unit_system_source: 'FORM' | 'TEMPLATE'`；②**D2 · 「默认模块启用状态」从本节划掉** ⇒ ⇒ ⇒ 「模块启用」是 **license 级**的事（`license_configs.modules_json`）⇒ ⇒ ⇒ 且它今天**全仓零读者** ⇒ ⇒ ⇒ 项目级再开一份 = **同一个概念两个真相源** ⇒ ⇒ ⇒ ⇒ 若将来要「项目级模块启用」（藏导航？拦端点？）⇒ ⇒ ⇒ 那是**新功能 + 权限口径** ⇒ ⇒ ⇒ ⇒ 另开一批；③**D3 · BEDD_JSON 默认结构 = 「模板预填默认值」** ⇒ ⇒ ⇒ 模板带 `bedd_defaults`（`分组.字段` → 值）⇒ ⇒ ⇒ apply **只填空缺**（用户已填的不动）⇒ ⇒ ⇒ 与「**输入清单**」**完全同款**（按 key 幂等）⇒ ⇒ ⇒ 重复 apply **不丢用户数据**；④⚠️ **修正了本 SPEC V2.21 与计划 §十 的一处推论** —— 那两处写的「那 3 项都是『模板给新项目预填』⇒ ⇒ ⇒ **要补就得让模板选择前置于建项目** ⇒ ⇒ ⇒ 与『项目先建』冲突」**已作废**（用户质疑后复核：三项里**两项本来就有落点**（`projects.unit_system` / `projects.bedd_json`）· 第三项是**概念缺口**）⇒ ⇒ ⇒ ⇒ **两项都不需要改向导的 4 步顺序**；⑤本版**只裁规则、不改实现** ⇒ ⇒ ⇒ D1/D3 的落库（契约增量 + `project_templates` 两个新列 + apply 逻辑 + 向导告知）⇒ ⇒ ⇒ 属**下一批**。	Claude Code
V2.23	2026-11-25	**§7.10.6 的 D1 / D3 两条规则落地**（TODO-210 批 · V2.22 的「属下一批」兑现）：①**§7.10.6 的 11 项 ⇒ ⇒ ⇒ 全部已落**（第 2 / 4 项从「规则已定 · 待实现」改成「✅ 已落」）；②**两个模板默认值各占一列** —— `project_templates.unit_system`（`VARCHAR(2)` · 可空 · CHECK `ck_project_templates_unit_system` 与 `projects.unit_system` **同一个词表**）+ `project_templates.bedd_defaults_json`（`JSONB` · 可空 · `{"分组.字段": 值}`）⇒ ⇒ ⇒ ⚠️ **不能塞进 `default_config_json`** ⇒ ⇒ ⇒ 那里只有 7 段的 pydantic 模型 ⇒ ⇒ ⇒ ⇒ 多出来的键会被**静默丢弃**（= bug-2210 同款）；③**契约增量** —— `POST /projects/{id}/apply-template` 的 body 加 `unit_system_source: 'FORM' | 'TEMPLATE'`（**默认 `FORM`** ⇒ ⇒ ⇒ 保守：不动用户的值）⇒ ⇒ ⇒ 响应 `segments.unit_system` ∈ `applied:<X>` / `kept_form_value` / `skipped_no_template_default`；④**D3 只填空缺** ⇒ ⇒ ⇒ 字段路径**对着 `BEDD_FIELDS` 校验** ⇒ ⇒ ⇒ 不认识的路径 ⇒ ⇒ ⇒ **422 `TEMPLATE_BEDD_DEFAULTS_INVALID`**（不是静默丢弃）⇒ ⇒ ⇒ 与「输入清单」**完全同款**（按 key 幂等）⇒ ⇒ ⇒ 重复 apply **不丢用户数据**；⑤**向导第 4 步的告知** —— 模板的默认单位制与用户选的不一致 ⇒ ⇒ ⇒ 出提示「模板的单位制是 X，你选的是 Y ⇒ ⇒ ⇒ 以**你的**为准」⇒ ⇒ ⇒ **不静默**；⑥**后端不猜** —— 「用户动没动过」**由前端判定**（向导持有表单状态 ⇒ antd Form 的 `onValuesChange`）⇒ ⇒ ⇒ 后端只认 `unit_system_source` ⇒ ⇒ ⇒ 猜错 = 静默推翻用户的显式选择。	Claude Code
V2.24	2026-12-11	**§7.20「角色分配」从「⏳ 未实现」改成「后端已实现 · 前端未实现」**（TODO-092 · 批 A1 裁决落地）· ① **后端端点** `PUT /api/v1/admin/users/{user_id}/roles`（**SYSTEM_ADMIN 才可见**，与本页其余 ADMIN 入口同口径）⇒ ⇒ ⇒ 请求体 `{ "role": "<单值>" }`（**不是 `roles` 列表** —— JWT 的 `role` claim 是单值 ⇒ 收 list 会造出第二个真相源）⇒ ⇒ ⇒ 响应 `{user_id, username, roles, token_version}`；②**两条守卫** —— **禁改自己**（409 `SELF_ROLE_CHANGE_FORBIDDEN` ⇒ 否则 admin 能把自己降级 ⇒ 把自己关在门外）· 非法角色 **422 `INVALID_ROLE`**（词表 = **`ALLOWED_ROLES`** ⇒ ⚠️ **`DATA_ADMIN` 不在其中**（它在 `ApprovalRole` 里）⇒ 收下它会让该用户下次 refresh 拿 403 ⇒ 前端**不得**把它放进下拉）；③⚠️ **改角色 ≠ 立刻改权限** —— `users.roles` **不参与请求期鉴权**（`current_actor` 读 JWT 的 `role` claim）⇒ ⇒ ⇒ 在手 access token **仍按旧角色**通过（ADR-0046 §④）⇒ ⇒ ⇒ 本端点让存量 refresh **全部 401**（`token_version += 1`）⇒ ⇒ ⇒ 用户**必须 refresh** ⇒ 而 refresh 已改成**查库取角色** ⇒ ⇒ ⇒ ⇒ 新 access 才是新角色 ⇒ ⇒ ⇒ ⇒ 前端提示**不能写「立即生效」**；④⚠️ **手工角色会被下次真实登录覆盖**（`token_issuer._write_real_role` ⇒ **无条件覆盖** `roles=[role]`）⇒ ⇒ ⇒ ⇒ 本端点是「**临时纠错 / 临时授权**」，**不是**永久角色来源 ⇒ ⇒ ⇒ ⇒ 前端该给一句提示；⑤**前端仍待做** —— `src/api/admin.ts` 加方法 + MSW handler + 角色分配 UI（`UserAdminPage.tsx` 的 roles 列现在**只展示**）⇒ ⇒ ⇒ **本版只登记后端**。	Claude Code

V2.25	2026-12-12	**§7.13 EQUIP_LIST 的「设备状态」词表落地**（TODO-239）· ① **词表 = 后端 `EquipmentStatus` 的 N/E/D/M/F**（新建/已有/删除/修改/预留）⇒ ⇒ ⇒ 此前前端写死的是 **A/B/C/D** ⇒ ⇒ ⇒ 那是**另一套词表** ⇒ ⇒ ⇒ 「按状态筛选」**永远筛不出东西**（mock 模式也筛不出 —— seed 与选项表**同源错** ⇒ ⇒ ⇒ **假绿**）⇒ ⇒ ⇒ 本版把词表落成 `src/constants/equipmentStatus.json` ⇒ ⇒ ⇒ 并由后端守卫 `tests/architecture/test_equipment_status_vocabulary.py` **逐条比对**后端枚举 ⇒ ⇒ ⇒ **两边漂移即红**；② **「设备状态」列显示中文标签**（不是短码）⇒ ⇒ ⇒ 未知码**回退显示原码**（不吞信息）⇒ ⇒ ⇒ 筛选下拉 = **5 个中文标签 + 「全部状态」**。	Claude Code
V2.26	2026-12-12	**§3.2 TopBar「工作区切换」补候选口径 + 批 A3 · T1 的作用域收口**（TODO-167）· ① **候选 = 项目自带的 FORMAL 工作区 ∪ 我自己拥有且挂该项目下的工作区**（数据源 `GET /projects/{id}` 的 `workspace_id` + `GET /workspaces` · 只列 `ACTIVE`）⇒ ⇒ ⇒ **非 admin 也能拿到别人建的项目的工作区**（此前 `GET /workspaces` 只列自己拥有的 ⇒ ⇒ ⇒ 前端只能发**占位 id** ⇒ ⇒ ⇒ 生产上必 404 / MISMATCH）；② ⚠️ **契约增量** —— `ProjectOut` 加**必填** `workspace_id`（uuid）⇒ ⇒ ⇒ 前端类型已重生成 ⇒ ⇒ ⇒ **OpenAPI 基线已滚**；③ **页面不再发占位 id** —— **12 个页面文件**（HEAT / CV / VESSEL / SEP_EQUIP / 交付物进度 / 签署矩阵 / 结果列表 / 冷却水子表 / 综合能耗 / SIM 物流一览 / SIM 物流向导 / 路由包装 `routeWrappers`）改为**读当前作用域** ⇒ ⇒ ⇒ **拿不到作用域 ⇒ 零请求 + 显示作用域说明**（不是发占位 id）；④ ⚠️ **工作区不拿 project id 顶上**（此前「同源占位」⇒ ⇒ ⇒ 生产上必错）⇒ ⇒ ⇒ 没有工作区 ⇒ **不发**要 `workspace_id` 的请求；⑤ **切换立即生效**（读 store 当前值 ⇒ ⇒ ⇒ 不在 mount 时定格）。	Claude Code
V2.27	2026-12-12	**`record_type` 词表的「键 == 类名」归一**（TODO-055 · TODO-062 · 清理计划 §1.3）· ① **注册表键全部改成类名** —— `RECORD_TYPE_REGISTRY` 的 22 个键**全部**等于对应 ORM 类的类名 ⇒ ⇒ 那 5 个 snake_case 键（`cv_result` / `restriction_result` / `flare_system_result` / `cooling_tower_result` / `psychro_result`）**已作废**（`CvResult` / `RestrictionResult` / `FlareSystemResult` / `CoolingTowerResult` / `PsychroResult`）⇒ ⇒ ⇒ **不留别名** ⇒ ⇒ ⇒ **传旧键一律 404**；② **§6.7.1 的「键不总是类名」那句被推翻** —— 前端**可以**用类名反推该传什么；③ **§6.21 P9A-LCK-001** 的取值举例同步改成类名；④ `cia_engine.REGISTRY` 的 3 个键（`config_asset` / `config_version` / `equipment_list`）**只改一侧**（改成 `ConfigAsset` / `ConfigVersion` / `EquipmentList`）⇒ ⇒ ⇒ CIA 的反向传播路由**终于匹配得上**`data_lineage.record_type` 里写的类名 ⇒ ⇒ ⇒ 那三类记录不再被**静默跳过**；⑤ **破坏性变更**（前后端**必须同批上线**）⇒ 数据由迁移 `p10_017` 回填；⑥ OpenAPI 的 `{record_type}` `enum` 自动跟随（`/locks` 三端点）⇒ 前端 `api.d.ts` **重新生成**。	Claude Code

V2.28	2026-12-13	**cv 计算支持气体相态**（TODO-274 · 清理计划 §1.4 · 重新框成**缺陷修复** · 工程评审裁决 D8-A）· ① **为什么** —— 引擎早有气相公式（`cv_engine._compute_Cv_gas`）⇒ 但**契约里只有 `Q_m3h`**（液体实流量）⇒ ⇒ ⇒ **GAS / TWO_PHASE 经 API 恒 422**（不是「不支持」，是**发不出去**）；② **契约（破坏性变更 · 前后端必须同批上线）** —— `CvCalculateRequest`：`Q_m3h` 由**必填**改**可选**（⇒ **仅 LIQUID 路径必填**）· 新增 `Q_Nm3h`（**标况体积流量** ⇒ **GAS / TWO_PHASE 路径必填**）· 响应新增 `approximation_note`（**仅 TWO_PHASE 非空**）；③ **按相态的必填参数表** —— `LIQUID` = `Q_m3h`+`SG`+`dP_bar`；`GAS`/`TWO_PHASE` = `Q_Nm3h`+`M`+`Z`+`gamma`+`dP_pa`（表在 `app/services/cv/cv_phase_rules.py` ⇒ **端点层**按相态点名缺哪个）⇒ ⇒ ⇒ 缺参数 ⇒ **422 `CV_INVALID_INPUT`**（**不是** `VALIDATION_ERROR` ⇒ ⇒ ⇒ 与 cv 族既有错误码一致）⇒ ⇒ ⇒ 校验**放端点不放 Pydantic `model_validator`**（放模型里会得到 `VALIDATION_ERROR` ⇒ ⇒ ⇒ 破坏既有测试钉住的码）；④ **`TWO_PHASE` 走气相分支**（引擎分流：非 LIQUID ⇒ 气相）⇒ ⇒ ⇒ 结果是**近似值** ⇒ ⇒ ⇒ **响应必须带 `approximation_note`** ⇒ ⇒ ⇒ **前端必须显示**（antd `Alert`）—— 否则用户把近似值当精确值用（**静默降级**）；⑤ **前端** —— GAS/TWO_PHASE 发 `Q_Nm3h`、不发 `Q_m3h`；LIQUID 反之（**两个流量各走各的相态** ⇒ 不该的那个**显式置 `null`**）；TWO_PHASE 的表单走**气相字段**（此前走液相 ⇒ 必 422）；⑥ **mock 与后端同口径** —— `src/mocks/handlers.ts` 的 `isLiquid` 此前把 `TWO_PHASE` 当液相 ⇒ ⇒ ⇒ mock 下「能算」而真后端 422 ⇒ ⇒ ⇒ 本次改正 + 补同一条 422 规则；⑦ **错误文案只列不合格的参数**（此前把**全部**参数都列进「必须为正数」清单 ⇒ 用户分不清哪个坏了）；⑧ **登记的剩余失真**（不在本批）：`rho` 与 `SG` 的「二选一」口径**不成立**（后端只认 `SG`）· `VAPOR` 相态引擎支持但**契约无此值** · 两相流详细法留 **P6+**；⑨ 详见 `docs/PCS-NOTE-SPEC-cv-气体相态-2026-12-13.md`。	Claude Code
V2.29	2026-12-13	**§7.7.3「导入向导」Excel 分支接上真链路**（TODO-243 · 清理计划 §243）· ① **为什么** —— `/sim/import` 此前是**纯骨架**（4 步 UI 占位 · **零网络调用**）⇒ ⇒ ⇒ 后端 Excel 模板第 4 个 sheet「模板信息」（`template_version`）与预览返回的 `warnings`（含 TODO-244 的**多余列点名**）在前端**完全看不见** ⇒ ⇒ ⇒ 用户不知道自己上传的是哪个版本的文件、也不知道丢了哪几列；② **三个端点**（全在契约里 · 前端**契约派生**类型 · 不手写副本）：`GET /projects/{id}/imports/excel/template`（模板下载）· `POST /projects/{id}/imports/excel/preview`（stateful 预览 ⇒ 返 `import_id`）· `POST /projects/{id}/imports/excel/commit`（stateful 提交）；③ **预览步骤显示**：**模板版本**（**未标注** ⇒ 显示「未标注」· **不猜**）· 待导入条数 · **`warnings` 全文**（含多余列点名）；④ **上传成功后直接跳到「预览」步**（中间的「字段映射」对用户无操作 ⇒ **列映射仍 ⏳ 未实现**）；⑤ **「下载模板」按钮** + **「确认导入」**（有 `import_id` 时才真提交）⇒ ⚠️ **步骤条仍是 4 步简化版** —— SPEC §7.7.3 的「校验结果 / 写入 DRAFT / 提交校对」三步**尚未拆出** ⇒ 登记为欠账（不阻塞本条）。
V2.31	2026-12-24	**§7.5 公用工程结构化 + 电力规格引用**（解析字段扩展与版本审批见 V2.30 之后同批提交）· ① **字段扩展** —— 气象补平均/月均最大/月均最小湿度、夏季/冬季空调干球温度与相对湿度、极端最高/最低气压等；② **公用工程结构化** —— `utilities.utility_streams`（蒸汽/水/空气/氮气/燃料气/天然气/燃料油/氢气/碱液/MDEA/导热油等）与 `utilities.electrical_specs`；前端用表格+Modal 编辑，旧粗粒度公用工程文本字段从 UI 隐藏；③ **审批联动** —— BEDD 最终批准同事务把公用工程规格同步为项目物流（`CHECKED` · `source_file=BEDD:{revision_id}`），移除的规格标记 `OBSOLETE`；同名非 BEDD 物流冲突 409 `BEDD_UTILITY_STREAM_CONFLICT`；④ **设备动力引用** —— 设备台账「动力配置」可引用 `electrical_specs` key，`PATCH /equipment-list/{id}/power-reference` 保存快照，未知 key 422 `BEDD_ELECTRICAL_SPEC_NOT_FOUND`；⑤ 导入差异预览在暗色主题下改用半透明变化底色 + 浅色文字，保证可读性。	Claude Code
V2.30	2026-12-14	**批量端点族「跨项目 / 不存在」条目 ⇒ 整体状态码改 404**（TODO-294 · 裁决实施批 A · **人裁** 2026-12-14 §5）· ① **为什么** —— 批量端点族此前按 207/200 返回（`POST /streams/batch-submit` 207 · `POST /equipment-list/bulk-sync` 200）⇒ ⇒ ⇒ 「整体是 2xx」让「无权」与「不存在」之间留着枚举缝 ⇒ ⇒ ⇒ 改为：批次里有**「不存在 / 跨项目」**条目 ⇒ **整体状态码 404**（**响应体不变** ⇒ 仍是批次结果 `succeeded[]/failed[]`）⇒ ⇒ ⇒ 与**单对象端点同一条规则**；②**失败项逐字同形** —— 跨项目与「真不存在」共用同一个码 + 同一句文案（物流 `reason=SIM_STREAM_NOT_FOUND` · 设备 `error_code=SOURCE_RECORD_NOT_FOUND`）⇒ ⇒ ⇒ 且**失败清单按请求顺序**排列 ⇒ ⇒ ⇒ 顺序不携带信息；③**前端必须自己收 404**（axios 默认只收 2xx ⇒ 抛异常 ⇒ 失败清单整份丢失）⇒ ⇒ ⇒ 调用方**从响应体**读清单；④**单对象端点同口径** —— `POST /equipment-list/{id}/sync` 的「源记录不存在」此前落兜底 500 ⇒ ⇒ ⇒ 改为 404（与「跨项目」逐字同形）。详见 `docs/PCS-NOTE-SPEC-batch-endpoint-404-2026-12-14.md`。	Claude Code

---

## §4.4 修订登记 — 工艺气体/氮气/仪表空气/低温热的折标口径 (2026-10-05)

**修订人**: PCS 实现自验　**依据**: GB 30251-2024 附录A 表A.1 序号 31/32/33/34

### 背景

§4.4 的 13 类公用工程映射写着「NITROGEN / INSTRUMENT_AIR / PLANT_AIR →
None（无 TOE 折算，纯 utility 计数）」。这与炼化强制国标 **GB 30251-2024**
冲突 —— 标准给了折标系数：

| 附录A 序号 | 项 | kg标油/单位 |
|---|---|---|
| 31 | 净化压缩空气 | 0.038 kg标油/m³ |
| 32 | 非净化压缩空气 | 0.028 kg标油/m³ |
| 33 | 氮气 | 0.15 kg标油/m³ |
| 34 | 低温热 | 0.012 kg标油/MJ |

净化空气与氮气差近 4 倍，「一律不折标」是**系统性低估**。
与「电用当量值 vs 等价值」属同一类口径错误。

### 修订内容

| 项 | 修订前 | 修订后 |
|---|---|---|
| 工艺气体 / 氮气 / 仪表空气 | 无 CONFIG 系数接线 | 新增 `utility_gas_media` 子表，按 `gas_medium` 分桶查 `ConfigEnergyConversionFactor` |
| 低温热 | `_compute_totals` 硬编码错误系数 0.0341（偏离 +184.2% 且量纲错） | 新增 `utility_low_temp_heat` 子表（GJ），系数 0.012 kg标油/MJ 走 CONFIG 查表 + fail-closed |

`gas_medium` → CONFIG 行映射（见 `app/core/enums.py::GasMedium`）：

| gas_medium | CONFIG energy_type | sub_type | kg标油/Nm³ |
|---|---|---|---|
| PROCESS_GAS | GAS | — | 0.85 |
| NITROGEN | NITROGEN | — | 0.15 |
| PURIFIED_AIR | INSTRUMENT_AIR | PURIFIED | 0.038 |
| NON_PURIFIED_AIR | INSTRUMENT_AIR | NON_PURIFIED | 0.028 |
| PLANT_AIR | INSTRUMENT_AIR | NON_PURIFIED | 0.028 |

### 刻意未改：`util_results` 13 类 legacy 路径

`app/services/util/category_map.py` 的 `TOE_FUEL_TYPE_BY_CATEGORY`
**保持 NITROGEN/INSTRUMENT_AIR/PLANT_AIR → None 不变**。

原因：该表只有 6 个 `fuel_type`，`OTHER` 的种子系数是 **1.0000 toe/单位**。
把氮气映射到 `OTHER` 会算成 1.0 toe/Nm³，而正确值是 0.00015 toe/Nm³ ——
**高估约 6700 倍，比「不计」更糟**。本表结构上无法表达「按介质取不同系数」。

现行口径走 5 表路径（`summarize_energy_year`），legacy `util_results` 路径
待 JSONB 退役后一并下线。回归测试
`test_category_map_keeps_legacy_none_mapping` 锁住这一点，防止后来者图省事改成 OTHER。

### 连带修正的量纲缺陷（bug-138）

低温热接线时发现两处量纲错（与 bug-135 同类）：

1. `h_toe` 单位是 **kg标油/MJ** 而输入是 **GJ** → 直接相乘**少乘 1000 倍**
2. `annual_total_energy` 全类统一是「折标后一次能源量」，而低温热 MJ 侧用
   `GJ × 1000`（原始投入热量）→ 与 toe 差 41.868 倍，`iso_self_consistency` 崩

两处均由 `tests/services/util/test_gas_media_and_low_temp_heat.py` 抓出并修正。



---

## §5.5 修订登记 — 签署职责 / 参与人员 / 项目生命周期 (2026-10-20)

**修订人**: PCS 实现自验　**依据**: ADR-0050（用户 2026-10-20 裁决）

### 背景

§5 此前只有四种门禁：权限组件（§5.1）、记录状态（§5.2）、工作区类型（§5.3）、
物流引用（§5.4）。**没有一道门管「项目内的分工」**。

实测发现三个互相咬合的问题（ADR-0050 背景，逐条带代码位置）：

1. **签署矩阵比的是「全局角色」**。`app/services/deliverable_service.py:533-538` 拿
   token 的 `role` claim 与 `steps_json[].sign_role` 直接比较，不匹配即 403
   `SIGN_STEP_ROLE_MISMATCH`；而项目侧（`app/api/v1/deliverables.py:74-92`）
   **只校验成员身份**。⇒ 「能签第 N 步」= 有项目授权 **且** 全局角色匹配。
2. **项目内角色至今零授权消费方**。`user_projects.role_in_project` 被存下来、
   在 `user_projects` 端点响应里显示，但 `check_user_project_access(required_role=...)`
   的比对分支**全仓 4 个调用点没有一个传它** ⇒ 签署链路**根本不读**项目内角色。
3. **「项目开始前」没有可挂靠的时点**。`ProjectStatus` 5-state 被刻意拆出
   （`app/core/enums.py:181-192`「待业务需求驱动落地」），`projects.status`
   只有 `ACTIVE` 默认，且**全仓没有项目创建端点**。

另有一处**词表漂移**（ADR-0050 背景 §①）：`current_actor._ALLOWED_ROLES`（含 `VIEWER`）、
`ApprovalRole`（含 `DATA_ADMIN`、无 `VIEWER`）、`VALID_PROJECT_ROLES` 三份清单
互有出入，**无任何契约测试互相对齐**。

### 修订内容

新增 **§5.5 参与人员门禁**（5 小节）：

| 小节 | 内容 |
|---|---|
| 5.5.1 | 两种角色口径：全局角色（组织职务，多个）/ 签署职责（`Project-` 前缀 + 全局角色名，机械派生）。**前端不得硬编码任何一张清单，也不得自行推导「某角色能不能审阅」** —— 能力是后端配置项 |
| 5.5.2 | 三条门：可创建 / 可审阅 / 可签署 + 「未指定参与人员」时一律不可 |
| 5.5.3 | 未参与时的前端表现（沿用 §5.1 形态：按钮禁用 + Tooltip / 页面 403） |
| 5.5.4 | 项目两态 DRAFT / ACTIVE + 参与人员指定入口（仅项目负责人）+ 锁定规则 |
| 5.5.5 | 5 个错误码 |

**关键定义（前端据此编码）**：

- **参与人员** = 在 (项目, 工作集) 上被授予了签署职责的人。**不另立「参与人员」概念**
  —— 那是同一件事的第二份清单。
- **工作集** = 项目下的单一工作集（用户口径：「任务」）。例：SIM / 管径核算 / 泵计算。
  **每个工作集各有各的签署流程**（矩阵按 (项目, 工作集) 绑定）。
- **资格上限**：可被授予的签署职责受全局角色的「资格集」约束，且**资格集可配置**。
  ⇒ 后端在授权时与使用时**各查一次**（后者防「全局角色降级后旧授权仍生效」）。
- **单一签署职责**：一个用户在一个项目的一个工作集上只有一个职责
  （`UNIQUE (user_id, project_id, work_set)`）⇒ 职责分离由结构保证。

### 刻意未改

- **§5.2 记录状态门禁不动。** 那一道判的是**记录态**（DRAFT / IN_APPROVAL / …），
  §5.5 判的是**项目内分工**。两道门**同时**满足才放行 —— §5.5.3 已写明
  「前端不得用其中一个的结论代替另一个」。
- **§5.3 工作区门禁不动。** FORMAL / PERSONAL / TEMPORARY 的区分与参与人员无关。
- **§5.1 权限组件形态不动。** §5.5 复用「按钮禁用 + Tooltip 原因 / 菜单项隐藏 / 页面 403」
  这套既有表现，不新造一套。
- **§7 各模块 UI 规格不动。** 本次只增门禁章节；各模块 Page 的具体接线属后续实现批次。
- **P9A-OBS-001~004 / P9A-NOT-001~006 仍未写。** ADR-0047 §后果 与 ADR-0049 §⑥
  承诺要写进 SPEC 的这两组条款**至今 0 命中**。本版**不补**（超出本轮范围），
  欠账登记在 ADR-0050「尚未解决」与 `TODOS.md`。
  ⚠️ **本条已于 V2.1（2026-10-21）补写**：§6.22 / §6.23 / §6.24 + §6.20 扩写。
  上面保留的是 V1.6 当时的**历史事实**，不改写。
