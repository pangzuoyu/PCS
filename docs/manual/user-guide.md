# PCS 用户手册

> **SPEC §3.2.5（P10-DOC-001）交付物 ①「用户手册」**
> ⇒ ⇒ ⇒ 读者 = **工艺工程师 / 最终用户**。
>
> ⚠️ **动作名逐字取自代码**（`src/api/*.ts` · 后端路由）⇒ ⇒ ⇒
> 页面上的按钮名若与本册不一致 ⇒ ⇒ ⇒ **以页面为准**，并提 issue 修本册。

---

## 一、系统简介

PCS = **工艺专用综合计算软件**。它把一条工艺装置的**数据**（物流 Stream）、
**设备**（泵 / 容器 / 换热器 / 安全阀 / 管道）、**计算**（闪蒸 / 湿空气 / 调节阀 …）、
**校核签署**（记录层 + 交付物 Rev 两层）和**报表**串成一条可追溯的链。

**一句话理解**：

```text
项目 ─┬─ 配置（管道等级 / 公式 / 系数 / 模板）──┐
       ├─ 物流 Stream（物料从哪来到哪去）──────┼─→ 计算结果 ─→ 记录（要签署的对象）
       ├─ 设备表（泵 / 容器 / 换热器 …）────────┤                    │
       └─ 签署矩阵（谁签哪一步）──────────────┘                    ↓
                                                            交付物 Rev ─→ 报表
```

- **项目（Project）** = 一切的容器 ⇒ ⇒ ⇒ **没有项目授权就什么都看不到**
  （症状是「处处 404」，见 [FAQ](faq.md)）。
- **记录（Record）** = 一条计算结果 ⇒ ⇒ ⇒ 它有 **9 态签署生命周期**。
- **交付物（Deliverable）** = 要发出去的文件 ⇒ ⇒ ⇒ 它有**版本（Rev）**，每个 Rev 单独签。

---

## 二、快速入门（第一次用照着做）

### 2.1 登录（<a id="route-/login"></a>）

1. 浏览器打开系统地址（开发环境 `http://localhost:5173`）。
2. 输账号密码 → 登录。
3. ⚠️ **登录后「什么都点不动」= 你没有这个项目的授权** ⇒ ⇒ ⇒
   现象是**一片 404**（不是「没有权限」的提示）⇒ ⇒ ⇒ 找管理员加授权
   （见 [管理员手册 · 用户管理](admin-guide.md#二用户管理)）。

### 2.2 认路（左侧菜单）

| 菜单 | 是什么 | 页面 |
|---|---|---|
| **仪表盘** | 概览 | <a id="route-/"></a>`/` |
| **配置** | 管道等级 / 系数 / 公式 / 模板 / 审批面板 / 资产清单 | `/config/*` |
| **物流** | Stream 列表 · 新建向导 · 导入向导 | `/sim/streams` |
| **设备** | 设备清单 | `/equipment-list` |
| **管道** | 管道等级 · 符号表 · 编码格式 · 管道 · 管线清单 · 管网 | `/pipe*` |
| **计算** | 闪蒸 · 泵 · 容器 · 分离设备 · 安全阀 · 换热 · 调节阀 · 湿空气 | `/flash` `/pump` `/vessel` … |
| **公用工程** | 冷却水 · 能量汇总 | `/util/*` |
| **报告** | 定义 · 执行 · 待我审核 · 样式 | `/report/*` |
| **交付物** | 签署矩阵 · 进度 | `/deliverables/*` |
| **结果** | 各模块的计算结果列表 | `/results/*` |
| **系统** | 状态页 · 审计日志 · 用户 · 项目 · 系统参数 | `/status` `/audit/logs` `/admin/*` |

### 2.3 第一个项目（推荐走向导）

<a id="route-/wizard"></a>`/wizard`（**项目向导**）会按步骤带你建项目、选模板、绑定签署矩阵、授权用户。
⇒ ⇒ ⇒ **第一次做项目请走向导**，不要手工拼步骤。

### 2.4 第一条记录

```text
建 Stream（/sim/streams/new 或 /sim/import）
  → 选设备 / 填参数
  → 算（结果落到「结果」页）
  → 生成记录（记录层）
  → 提交签署（见 §四）
```

---

## 三、各模块操作（**9 个**）

> ⚠️ **共同点**（每个模块都一样）：
> 1. **算完不自动变有效** ⇒ ⇒ ⇒ 要走**签署**才有法律效力（见 §四）。
> 2. **改动已签署的记录 ⇒ ⇒ ⇒ 记录会变 `STALE`（失效）** ⇒ ⇒ ⇒ 需要**变更单**流程。
> 3. **列表页右上角**一般有「新建 / 导入 / 导出」⇒ ⇒ ⇒ 批量数据优先用**导入**。

### 3.1 PMS 管道材料规格（<a id="route-/pms"></a>`/pms`）

- **是什么**：PMS = **P**ipe **M**aterial **S**pecification ⇒ ⇒ ⇒ 管子 / 管件 / 阀门的**材质与规格**清单。
- **典型操作**：新建一条材料规格 → 填代号、材质、规格 → 提交签署。
- ⚠️ 本模块**只**负责「建 / 改 / 列」⇒ ⇒ ⇒ **不碰签署状态**
  ⇒ ⇒ ⇒ 状态迁移一律走通用记录工作流（§四）⇒ ⇒ ⇒ ⇒ **不会有两处真相源**。

### 3.2 SIM 物流（<a id="route-/sim/streams"></a>`/sim/streams`）

- **是什么**：物流（**Stream**）= 物料从某设备到某设备的**一条流** ⇒ ⇒ ⇒ 系统的**数据骨架**。
- **页面**：列表 `/sim/streams` · 新建向导 <a id="route-/sim/streams/new"></a>`/sim/streams/new` · 导入向导 <a id="route-/sim/import"></a>`/sim/import` · 详情 <a id="route-/sim/streams/:id"></a>`/sim/streams/:id`。
- **典型操作**：
  1. **手工建一条** ⇒ 走新建向导（分步 ⇒ ⇒ ⇒ 比表单省错）。
  2. **批量建** ⇒ 走导入向导（Excel 模板）⇒ ⇒ ⇒ ⚠️ 导入**先校验再落库**，报错的行会单独列出。
  3. **批量提交校对** ⇒ ⇒ ⇒ 列表页的批量提交会**逐条**给结果
     ⇒ ⇒ ⇒ ⇒ **部分失败不影响其他条目** ⇒ ⇒ ⇒ ⇒ 失败项的 `reason` 会写清楚为什么。
- ⚠️ **物流面有项目级守卫** ⇒ ⇒ ⇒ 没授权 ⇒ ⇒ ⇒ 列表页也是空的（404）。

### 3.3 PIPE 管道（<a id="route-/pipe"></a>`/pipe` <a id="route-/pipe/line-list"></a>`/pipe/line-list` <a id="route-/pipe-net"></a>`/pipe-net`）

- **三个页面，别搞混**：

  | 页面 | 管什么 |
  |---|---|
  | <a id="route-/pipe-class"></a>`/pipe-class` | **管道等级**（Pipe Class）= 管径 × 压力等级 × 材质 ⇒ ⇒ ⇒ 报价与采购的基准 |
  | `/pipe/line-list` | **管线清单**（Line List）= 一条条具体的管线 |
  | `/pipe-net` | **管网**（Pipe Network）= 管线的连接关系 |

- **关联页面**：<a id="route-/pipe-class/symbols"></a>`/pipe-class/symbols`（符号表）· <a id="route-/pipe-class/code-format"></a>`/pipe-class/code-format`（**编号格式**）
  ⇒ ⇒ ⇒ 编号是**自动生成**的 ⇒ ⇒ ⇒ **不要手工改编号**。

### 3.4 PUMP 泵（<a id="route-/pump"></a>`/pump`）

- **典型操作**：填流量、扬程、介质 → 选曲线/效率 → 算 → 落结果记录 → 签署。
- ⚠️ **泵与电机的匹配**要看**曲线交点**（不是单独看任一条曲线）⇒ ⇒ ⇒
  页面上会给交点结果 ⇒ ⇒ ⇒ 若没有交点 ⇒ ⇒ ⇒ 说明选型不成立。

### 3.5 PSV 安全阀（<a id="route-/psv"></a>`/psv` <a id="route-/psv/standard-profile"></a>`/psv/standard-profile`）

- **是什么**：安全阀泄放能力计算 ⇒ ⇒ ⇒ 直接关系**合规**。
- **两个页面**：计算页 `/psv` · **标准廓线** `/psv/standard-profile`（标准规格的泄放能力表）。
- ⚠️ **标准廓线**是查表（不是算）⇒ ⇒ ⇒ 标准外的口径要选**自定义** ⇒ ⇒ ⇒ ⚠️ 别把两者混用。

### 3.6 VESSEL 容器（<a id="route-/vessel"></a>`/vessel`）

- **典型操作**：填直径/高度/材质/设计参数 → 算容积与壁厚 → 落结果 → 签署。
- ⚠️ 容器与**安全阀**的结果要**一起看** ⇒ ⇒ ⇒ 泄放量与容器存量对不上 ⇒ ⇒ ⇒
  设计上不成立（这是审图时的常见驳回点）。

### 3.7 HEAT 换热（<a id="route-/heat"></a>`/heat`）

- **是什么**：换热器（管壳式 / 板式）选型与负荷计算。

### 3.8 CV 调节阀（<a id="route-/cv"></a>`/cv`）

- **是什么**：控制阀口径计算（**IEC 60534-2-1**）⇒ ⇒ ⇒ 含**液体 / 气体 / 噪音 SIL**。
- ⚠️ **闪蒸修正**（Masonelian fl）会改口径 ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 页面上给的**修正后**结果才是最终值。

### 3.9 UTIL 公用工程（<a id="route-/util/cooling-water"></a>`/util/cooling-water` <a id="route-/util/energy-summary"></a>`/util/energy-summary`）

- **两个页面**：冷却水计算 `/util/cooling-water` · 能量汇总 `/util/energy-summary`。
- ⚠️ 公用工程的结果**挂在项目上**（不按单个设备）⇒ ⇒ ⇒ ⇒ 做能量汇总前先确认项目范围。

### 3.10 其它你会遇到的模块（不在 SPEC 的 9 个里，但很常用）

| 模块 | 页面 | 说明 |
|---|---|---|
| **闪蒸** | <a id="route-/flash"></a>`/flash` | 单点闪蒸 / 汽液平衡 |
| **湿空气** | <a id="route-/psychro/saturation-water-content"></a>`/psychro/saturation-water-content` | 饱和含水量 |
| **设备表** | <a id="route-/equipment-list"></a>`/equipment-list` | 全项目设备清单（`CHECKED` 后会**自动同步**）|
| **分离设备** | <a id="route-/sep-equip"></a>`/sep-equip` | 分离设备计算 |
| **物性** | <a id="route-/common/properties"></a>`/common/properties` | 物性检索 |
| **许用应力** | <a id="route-/common/stress"></a>`/common/stress` | 材料许用应力 |
| **热值** | <a id="route-/common/heating-value"></a>`/common/heating-value` | 燃料热值 |
| **毒性爆炸** | <a id="route-/common/toxicity"></a>`/common/toxicity` | 毒性 / 爆炸极限 |
| **BEDD** | <a id="route-/bedd"></a>`/bedd` | 基本设计数据（页顶可切单位制）|
| **状态页** | <a id="route-/status"></a>`/status` | 系统状态（DB / Redis / 队列 / worker）|
| **结果列表** | <a id="route-/results/cool-tower"></a>`/results/cool-tower` · <a id="route-/results/filtration"></a>`/results/filtration` · <a id="route-/results/flare"></a>`/results/flare` · <a id="route-/results/open-channel"></a>`/results/open-channel` · <a id="route-/results/psychro"></a>`/results/psychro` · <a id="route-/results/cost-est"></a>`/results/cost-est` | 各模块的计算结果（按模块分 tab）|

---

## 四、签署流程（**两层** SPEC SUP-007）

⚠️⚠️ **本系统有两条独立的签署链** ⇒ ⇒ ⇒ 它们**不是**一回事，别混：

| | **记录层** | **交付物 Rev 层** |
|---|---|---|
| **签什么** | 一条**计算记录** | 一个**交付物的某个版本** |
| **状态** | **9 态**（见下） | 4 态（`DRAFT` / `PENDING` / …）|
| **入口页面** | 各模块的结果详情 | <a id="route-/deliverables/progress"></a>`/deliverables/progress` |
| **推进方式** | 记录动作（提交 / 签署步 / 冲销 / 变更）| 签发 → 签署步 |

### 4.1 记录层 9 态

```text
DRAFT ──提交──→ IN_APPROVAL ──通过──→ CHECKED
  ↑                    │                  │
  └────退回────────────┘                  │ 改动
                                    CHECK_REJECTED      ↓
                                                       STALE
                                                       │
                                        ┌──────────────┤
                                        ↓              ↓
                                 CHANGE_PENDING     CHANGED
                                        │
                              放弃变更 ↗ │ ↘ 应用变更
                                        │
                            REVERSAL_PENDING ──批准──→ （回到可编辑态）
                                        │
                                   冲销被否 ↘
                              OBSOLETE（终态）
```

- **状态色和可用按钮由 meta API 给** ⇒ ⇒ ⇒ ⇒ **不要凭记忆记哪些状态能做什么** ⇒ ⇒ ⇒ ⇒
  看页面上**当前状态允许的动作**。
- **9 个记录动作**（页面上就是这些）：

  | 动作 | 什么时候能用 | 做什么 |
  |---|---|---|
  | **提交签署** | `DRAFT` | 送审 ⇒ 进入 `IN_APPROVAL` |
  | **签署步（通过 / 退回）** | `IN_APPROVAL` 且轮到你 | 推进 / 退回 |
  | **申请冲销** | `CHECKED` 等已生效态 | 申请推翻已签结果 ⇒ `REVERSAL_PENDING` |
  | **冲销裁决（批准 / 否决）** | `REVERSAL_PENDING` | 审批人裁决 |
  | **发起变更** | `CHECKED` | 改动已签记录 ⇒ `CHANGE_PENDING` |
  | **应用变更** | `CHANGE_PENDING` | 变更通过后落新值 ⇒ `CHANGED` |
  | **放弃变更** | `CHANGE_PENDING` | 撤回变更 ⇒ 回到原态 |
  | **作废** | 多数态 | 终态 `OBSOLETE`（**不可逆**）|
  | **批注** | 任何态 | 留言（不改变状态）|

- ⚠️ **批准链由后端从项目绑定的签署矩阵推导** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ **你不用选角色**（也不该选）⇒ ⇒ ⇒ ⇒ 前端只**显示**「这一步该谁签」。
- ⚠️ **改已签记录 ⇒ 自动变 `STALE`** ⇒ ⇒ ⇒ ⇒ 不是「改了还生效」。

### 4.2 交付物 Rev 层 4 步

1. **签发（issue）** ⇒ 建版本行 + 定 `doc_no` ⇒ `DRAFT → PENDING`。
   ⇒ ⇒ ⇒ 选**版本目的**（13 个值：内部校核 / 内部审查 / 客户审查 / 发设计 / 发采购 / 发施工 …）。
2. **签署步（sign-step）** ⇒ 推进签署矩阵的一步（**签 / 退 / 跳**）。
3. **代录（customer-approval/proxy）** ⇒ 客户在**系统外**批准 ⇒
   ⇒ ⇒ ⇒ 需要**凭证 + 二次认证** ⇒ ⇒ ⇒ ⇒ ⇒ 留痕（谁代录的、凭证是什么）。
4. **快照（snapshot）** ⇒ 随时看某 Rev 当时的样子（签署时的内容被**冻结**）。

### 4.3 签署矩阵（谁签哪一步）

- 页面：<a id="route-/deliverables/signature-matrices"></a>`/deliverables/signature-matrices`。
- 矩阵有两类绑定：`module = 'RECORD'`（**记录层**用）· 其它模块（**交付物**用）。
- **项目绑定矩阵** ⇒ ⇒ ⇒ **换项目就是换批准链** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⚠️ 「为什么这个人这次不用签」⇒ ⇒ ⇒ ⇒ 先看**这个项目**绑的矩阵。
- ⚠️ **矩阵的步骤是数据** ⇒ ⇒ ⇒ ⇒ 改矩阵会**影响以后的签署** ⇒ ⇒ ⇒ ⇒ 已发起的签署按当时快照走。

---

## 五、报表生成

### 5.1 三步（定义 → 执行 → 下载）

```text
① 定义（/report/definitions）      —— 选数据源 + 字段 + 过滤 + 排版
      ↓ 发布
② 执行（/report/execute/{defId}） —— 提交任务 ⇒ 立刻返回 202 + task_id
      ↓ 轮询 /report-builder/executions/{taskId}
③ 下载（/report/{reportFileId}/download）
```

- **三个页面**：定义列表 <a id="route-/report/definitions"></a>`/report/definitions` · 定义编辑器 <a id="route-/report/definitions/:defId"></a>`/report/definitions/:defId` · 执行 <a id="route-/report/execute/:defId"></a>`/report/execute/:defId`。
- ⚠️ **执行是异步的** ⇒ ⇒ ⇒ 返回 202 **不代表文件好了** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 必须轮询任务状态 ⇒ ⇒ ⇒ ⇒ 查到 404 ⇒ ⇒ ⇒ ⇒ **立刻停止轮询**（任务不存在，不是还在跑）。
- ⚠️ **定义必须先「发布」才能执行** ⇒ ⇒ ⇒ 草稿不能跑。
- ⚠️ **过滤操作符第一批只开放 `EQ`** ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 页面上只有「等于」**是有意分批**，不是 bug ⇒ ⇒ ⇒ ⇒ 其余 14 个（`IN` / `BETWEEN` / `CONTAINS` …）后续批次接。

### 5.2 「待我审核」队列（<a id="route-/report/review"></a>`/report/review`）

- ⚠️ **队列 ≠ 列表页** ⇒ ⇒ ⇒
  - 列表页 = 「**我能看**的定义」（草稿**只有创建人可见**）
  - 队列页 = 「**别人交给我审**的草稿」
  ⇒ ⇒ ⇒ ⇒ **用列表页的接口去查队列 ⇒ ⇒ ⇒ ⇒ 拿到空列表**。
- 审核者**不能进编辑器**（队列只带元数据）⇒ ⇒ ⇒ 「发布」是队列页里的独立动作。
- **打回（reject）** ⇒ ⇒ ⇒ **状态不变**（仍是 `DRAFT`）⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ 改的是「被退回」标记（`rejected_at` / `reject_reason`）⇒ ⇒ ⇒ ⇒ 创建人看得到并改。

### 5.3 报表样式（<a id="route-/report/styles"></a>`/report/styles`）

- **改样式 = 新增一个版本**（version + 1）⇒ ⇒ ⇒ 旧行保留为 `SUPERSEDED`。
- **回滚 = 把历史版本重新置为 ACTIVE** ⇒ ⇒ ⇒ **不删数据**。

---

## 六、导入 / 导出

| 场景 | 入口 | 注意 |
|---|---|---|
| **物流（Stream）导入** | `/sim/import` | 先校验后落库 ⇒ ⇒ ⇒ 错误行单独列出 |
| **管道等级导入** | `/pipe-class` 页的导入 | ⚠️ 编号**自动生成** ⇒ ⇒ ⇒ 模板里**不要**手填编号 |
| **Excel 解析** | 各模块的导入按钮 | 解析器对表头**敏感** ⇒ ⇒ ⇒ 用模板 |
| **导出** | 各列表页的导出按钮 | 导出的是**当前筛选结果** ⇒ ⇒ ⇒ ⇒ 先筛后导 |

---

## 七、权限与可见性（**先读这一节再报 bug**）

| 现象 | 真实含义 | 怎么办 |
|---|---|---|
| **一片 404** | 你**没有这个项目的授权**（或遗留账号行）| 找管理员 ⇒ 见 [FAQ](faq.md#q-为什么登录后所有页面都是-404) |
| **按钮灰的** | 当前状态 / 角色不允许这个动作 | ⚠️ **正常** ⇒ ⇒ ⇒ 状态机说了算 |
| **列表为空** | 筛选条件太窄 ⇒ ⇒ ⇒ **或**你没授权 | 先清筛选 ⇒ ⇒ ⇒ 再问管理员 |
| **改了没生效** | 记录是 `STALE` ⇒ ⇒ ⇒ 改动已让它失效 | 走**变更单**流程（§4.1）|
| **AI 功能 501** | P10 阶段 AI 是**预留** ⇒ ⇒ ⇒ 端点一律 501 | 不是你的问题 ⇒ ⇒ ⇒ 见 [FAQ](faq.md) |

---

## 八、常见问题

⇒ ⇒ ⇒ **完整 FAQ（≥20 条）见 [`faq.md`](faq.md)** ⇒ ⇒ ⇒
本册只列最高频的 5 条：

1. **登录后一片 404** ⇒ ⇒ ⇒ 没项目授权 ⇒ ⇒ ⇒ [FAQ](faq.md#q-为什么登录后所有页面都是-404)
2. **报表一直转圈** ⇒ ⇒ ⇒ 异步任务在跑 ⇒ ⇒ ⇒ 轮询任务状态 ⇒ ⇒ ⇒ [FAQ](faq.md#q-报表执行后一直在处理中)
3. **提示「字段不存在」** ⇒ ⇒ ⇒ 契约变了 ⇒ ⇒ ⇒ [FAQ](faq.md#q-提交时提示某个字段不存在)
4. **记录改了但还是老的** ⇒ ⇒ ⇒ `STALE` ⇒ ⇒ ⇒ 走变更单 ⇒ ⇒ ⇒ [FAQ](faq.md#q-我改了记录但结果没变)
5. **系统很慢 / 数据库连接满** ⇒ ⇒ ⇒ [Runbook §2.4](../RUNBOOK.md#24-db-连接池打满)

---

## 关联

- **管理员手册**（用户 / 项目 / 签署矩阵 / 参数 / 审计）⇒ ⇒ ⇒ [`admin-guide.md`](admin-guide.md)
- **FAQ** ⇒ ⇒ ⇒ [`faq.md`](faq.md)
- **Runbook**（故障处置）⇒ ⇒ ⇒ [`../RUNBOOK.md`](../RUNBOOK.md)
- **架构** ⇒ ⇒ ⇒ [`../ARCHITECTURE.md`](../ARCHITECTURE.md)
- **UI 契约**（字段 / 枚举 / 权限 / 错误码）⇒ ⇒ ⇒ [`../PCS-UI-SPEC.md`](../PCS-UI-SPEC.md)
- **领域词汇** ⇒ ⇒ ⇒ [`../../CONCEPTS.md`](../../CONCEPTS.md)
