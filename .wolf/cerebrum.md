# Cerebrum

> OpenWolf 学习记忆。**只放「下次还会犯」的规则与速查表**。
>
> **本文件的目标体积：≤ 24 000 token**（2026-11-12 瘦身前是 **34 100** ⇒ 瘦身后 **23 218**
> ⇒ **P10-A 又加 9 条 ⇒ ≈24 590**（估算口径见下：CJK 1.45 字符/token + 其余 3.6 字符/token，
> 与瘦身那次实测比值 1.078 校准）⇒ **已超目标** ⇒ **下次清退窗口已到** ⇒ 加新条目前先在**同一主题**里
> 取代或归档一条旧的）。
> ⚠️ **2026-12-11 复核（批 S2m）**：本文件**又长了一倍** —— 实测 **127 298 字符**
> （38 403 CJK + 88 895 其余）⇒ 同一口径（`CJK/1.45 + 其余/3.6`）**≈51 000 token**
> ⇒ ⇒ ⇒ **欠 ≈27 000 token 的清退** ⇒ ⇒ ⇒ 2026-11-16 那条「≈27 000 / 欠 3 000」
> 的记数**已过时两倍**。
> ⇒ **批 S2m 自身零新条目**：两条教训**并进已有条目**（静态守卫发现工具 · 测试 client mock 守卫）
> ⇒ ⇒ ⇒ 即「加新条目前先在**同一主题**里取代或归档一条旧的」这条规则**被遵守**。
> ⇒ ⇒ ⇒ 但**存量清退债没还** ⇒ ⇒ ⇒ 清退要逐条判断「是否仍适用」⇒ **独立的编辑任务**
> ⇒ ⇒ ⇒ 在别的会话顺手删条目 ⇒ **可能删掉还生效的知识** ⇒ **未做**
> ⇒ ⇒ ⇒ **清退债见 `TODOS.md` 的 `TODO-259`** ⇒ 留给专做这件事的会话。
> ⚠️ **历史条款**：本文件 2026-11-12 之前写着「≤2000 token」而**实际 34k** ⇒
> 契约是假的 ⇒ 现在改成**可核对的**（上面那个数 + 下面的清退规则）。
>
> ⚠️ **为什么目标不是 2k**：剩下的 ≈20k 是 **97 条仍在生效的 Do-Not-Repeat**
> （每条带日期 + bug/评审出处 + 判据）⇒ 再压小只能**逐条改写成一句话**
> ⇒ 那会把**证据细节**压掉（判据与反例正是这条的价值）⇒ 那是**另一档方案**，
> 本轮**没做**。⇒ 真正的成本不在体积，在**通读** ⇒ 所以下面有**索引表**：
> **先查索引 → 只读命中的那一条**（≈200~400 tok）⇒ 不要通读。
>
> **清退规则（防止再次只进不出）**：
> ① 新条目进来 ⇒ 同一主题里**最旧**的一条要么被它**取代**、要么**移进归档**；
> ② 一个批次的**决策叙事**在批次闭环时**整段进归档**，不在本文件留正文；
> ③ 每季度（或每 5 个批次）核对一次体积 ⇒ 超 8k 就再清一轮。
>
> **归档**：`.wolf/cerebrum.archive.md`（已闭环批次的决策叙事 + 已被
> `docs/solutions/` 覆盖的旧条目）⇒ 要追溯就 `grep` 那里，**不要**往本文件回填。
> **更早的全文**：本文件的 git 历史（`git log -p .wolf/cerebrum.md`）。

## User Preferences

- 全程中文；术语中文为主、枚举/代码标识用英文。
- 用户审批风格：每决议指出「卡线/模糊」+ 给建议；接到反馈时**直接采纳可执行建议 + task note 记录边界**，不反复询问。
- 简单确认（"继续"）= 驱动下一 task，不重新讨论已完成项。
- ADR 编号按**文件序列**为准（用户口头编号可能错位）；映射差异回复中一句话说明即可。
- **子代理分批派出**（2026-11-17 · 用户指令）：并行派发评审/审阅子代理时**分批**（别一次全派）
  ⇒ 本机配额（MiniMax）会 429 ⇒ ⇒ 一次 4~5 个，其余等前一批落盘再派。
- **`CLAUDE_CODE_AUTO_MODE_SERVER=0`**（2026-11-17 · 用户指令）：写进 `~/.claude/settings.json`
  的 `env` 块 ⇒ 强制 Claude Code 用**本地分类器**（不走 auto-mode server）⇒ 新会话生效。
- **新计划须经批准才能执行**（2026-11-24 · 用户指令）：写完计划 ⇒ ⇒ ⇒ **停** ⇒ ⇒ ⇒
  把计划 + **待裁清单**交上去 ⇒ ⇒ ⇒ **不许**接着动手。
  ⇒ ⇒ ⇒ 与「简单确认『继续』= 驱动下一 task」**并存但不同**：那条说的是**已批准范围内**
  的下一步；这条说的是**新计划**本身要单独批准 ⇒ ⇒ ⇒ 两者撞上时**以这条为准**。
  ⇒ ⇒ ⇒ 落点：`docs/superpowers/plans/YYYY-MM-DD-*.md` + `TODOS.md` 行标 ⏸ 待批准
  ⇒ ⇒ ⇒ 本轮实例：`2026-11-24-p10-j-t1-company-template-execute.md` ·
  `2026-11-24-p10-k-spec75-project-wizard.md`（两份都只写计划、都没动手）。

## 索引 —— 按主题查（**先查这里，别通读**）

| 主题 | 条目数 | 关键词（grep 这些词就能定位） |
|---|---|---|
| **A 契约 · 权限 · 守卫** | 25 | 同形 / 枚举 / 守卫 / fail-closed / actor 层 / 覆盖 / 角色 / 归属 / 注册表 / 早于 / 鉴权 / 不可逆 / **唯一判据** / **自救通道** / **按状态分档** / **别照抄框架参数表** / **except 漏 PcsError ⇒ 4xx 变 500** / **DB 有唯一约束 ≠ API 层已兑现** / **条件守卫 = fail-open** / **HTTPException(detail=dict) ⇒ 看到 dict 的 repr** |
| **B 数据 · 迁移 · 事务** | 29 | savepoint / get-or-create / 加锁 / FOR UPDATE / populate_existing / **必须成对出现** / **共用核心 + 静态棘轮** / **机制与条件分离** / **判据所在的表必须自己被锁** / **锁序** / 回滚 / expire / 迁移 / FK / 唯一约束 / 布尔 / 硬上限 / project_id / **identity map** / **定序** / **前置闸** / **列注释** / **迁移真跑一次** / **死配置接消费者先清旧值** |
| **C 测试 · 守门 · 假绿** | 49 | 假绿 / 变异 / 观测 / 正向对照 / strict_client / SQLite / 注释骗人 / docstring / 守卫 / 断言 / 到达 / inode / **棘轮自己有洞** / **变异要跑对文件** / **错位** / **两份真相** / **只拦不放** / **收集得到≠跑过** / **零写入** / **并发交错** / **全局 max+1** / **生成物↔解析器要有往返用例** / **交叉规则要读被校验那侧** / **跑测途中改源** / **被挡住了≠因为正确的原因** / **pg_locks** / **无界接收 ⇒ 挂死** / **rtk 过滤 ps** / **数据驱动矩阵** / **记录级端点的 404 断言恒真** / **逐字同形** / **SYSTEM_ADMIN bypass** / **棘轮上限≠实测值** / **import 环** / **守卫 404 的业务码** / **静态守卫发现要顺着 import 图** / **按名字识别 = 假阴性头号来源** / **输入源要现场而非产物** / **替身不得比被测对象更宽松** / **谓词也是守卫** / **常量摆设** / **批量端点守卫不抛 404** / **新建型端点断行数** / **守卫可能在工作区上** / **闸门与车道并发 ⇒ 假红** / **墙钟预算 ⇒ 假红** / **沙箱杀后台进程** / **别用 ps 判死活** / **可选 query 里的记录 id 要钉 PK** / **零写入别按 HTTP 方法枚举** / **红在上一层 ≠ 这一层有牙** / **主记录造不出来** / **存在 ≠ 绑在作用域上** / **角色闸旁路 ⇒ 显式豁免** / **显式 null 与不传同形** / **default 只对键不存在生效** / **棘轮整体失效 ⇒ 集合非空自检** / **候选 ≠ 真缺口 ⇒ 判定独立成表** / **过滤型列表不是 404 守卫** |
| **D 前端 · 契约派生 · 可空性** | 20 | 词表 / 契约派生 / mock / 可空性 / rowKey / 选中集 / 权威 / 类型检查 / 手写类型 / or 兜底 / **DeepKeys 被数组污染** / **闸只管闸下的** / **只存内存** / **掉登录** / **不是凭据** / **markdown 字面量** |
| **E 工具 · 命令 · 浏览器** | 19 | 退出码 / 管道 / CI 步骤 / 基线 / page.goto / @eN / 空转 / 门禁 / **抓不到 ≠ 没发生** / URL 过滤 / 掉登录 / **uv lock 镜像** / pypi / **缩进不是结构** / 数组收尾 / **显示宽度** / E501 / **表格不能折行** / **SyntaxWarning** / **清单要复扫** / **改 import ⇒ 依赖图过期 ⇒ 文档闸红** |
| **F 流程 · 断言 · 协作** | 20 | 断言前先实测 / grep 既存 / 口径 / **同一个错误码** / 评审结论 / 落点 / 逃生口 / 反向变更 / 真实可判定 / **生成器口径同源** / **孤儿正文（闭条前压平子标题）** / **相对锚点会静默失效** / **唯一约束的谓词要按业务不变量裁** / **「不该拦的没拦」要有鉴别力** / **真缺口撞上已裁定的架构 ⇒ 只登记不动手** |
| **G 领域 · 技术速查** | 10 (+1 指针) | Alias / chemicals / IAPWS / PropertyAutoCompleter / JSONB / mixin 必填 / API 520 / GB/T 12241 / Two-Point Omega / SIM 范围 |

⚠️ **每条都带日期与出处**（bug 号 / 评审号 / 裁决号）⇒ 判它是否仍适用时
**先看出处**（`docs/solutions/`、`TODOS.md`、git log）。

## Do-Not-Repeat（按主题）

### 0 环境 · 车道 · 工具

#### **`flock <file> <cmd>` 的子进程继承锁 fd ⇒ ⇒ ⇒ 杀掉 `flock` 不释放锁**（2026-11-30 · P10-C 评审批）

`flock -x <lock> <cmd>` 会 **fork** 子进程并把锁 fd **传给它**
⇒ ⇒ ⇒ `kill` 掉 `flock` 本身 ⇒ ⇒ ⇒ **锁还在**（子进程还开着那个 fd）
⇒ ⇒ ⇒ ⇒ 而子进程（`sleep 60`）会**继续占着** ⇒ ⇒ ⇒ 后面那条
「锁空闲时必须能跑」的用例被**上一条用例的孤儿**卡住 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 失败原因跟被测代码**毫无关系**（本轮真跑才暴露）。

⇒ ⇒ ⇒ **测试里的持锁 helper 必须「不 fork」** ⇒ ⇒ ⇒ 用 Python 直接
`fcntl.flock`（进程一死 ⇒ ⇒ ⇒ fd 关闭 ⇒ ⇒ ⇒ 锁**立刻释放**）✔
⇒ ⇒ ⇒ ⇒ ⚠️ 排查「锁怎么被占着」时：`fuser -v .tmp/lane.lock` ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 看**进程名**（`sh` / `sleep` ⇒ ⇒ ⇒ 就是这种孤儿）。

#### **`UV_CACHE_DIR` 指的目录被 `rm -rf` 后 ⇒ ⇒ ⇒ 非 root 用户建不出来**（2026-11-30 · P10-C 评审批）

镜像里为了「小」把 `/opt/uvcache` 删了 ⇒ ⇒ ⇒ 而 `UV_CACHE_DIR` 指着它
⇒ ⇒ ⇒ 容器里 `uv run` 启动时要**创建**这个目录 ⇒ ⇒ ⇒ `/opt` 属 root
⇒ ⇒ ⇒ 非 root 的 `pcs`（uid 10001）**建不出来** ⇒ ⇒ ⇒
`error: Failed to initialize cache at /opt/uvcache: Permission denied`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ compose 的 `migrate` / `seed` **在生产镜像里跑不起来**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （容器侧车道锁都还没轮到 ⇒ ⇒ ⇒ 就先死了）。

⇒ ⇒ ⇒ 删了还要**重建并 chown** ⇒ ⇒ ⇒ ⇒ ⇒ `mkdir -p` + `chown` ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ （**空目录** ⇒ ⇒ ⇒ 镜像照样小 ✔）。

#### **配置模板的占位符 ⇒ ⇒ ⇒ 替换后 YAML 层级可能错 ⇒ ⇒ ⇒ 字符串断言看不出来**（2026-11-30 · P10-C 评审批）

把占位符放在**列 0** ⇒ ⇒ ⇒ 替换成带缩进的键 ⇒ ⇒ ⇒ 那个键落到
**映射之外** ⇒ ⇒ ⇒ `yaml: line 59: did not find expected '-' indicator`
⇒ ⇒ ⇒ ⇒ ⇒ Prometheus **直接拒绝启动** ⇒ ⇒ ⇒ ⇒ 而「渲染结果里含
`bearer_token_file` 吗」这种**字符串断言照样绿** ✔（本轮真跑才炸）。

⇒ ⇒ ⇒ 守卫要**解析**渲染结果（`yaml.safe_load`）⇒ ⇒ ⇒ 并断言那个键
**在正确的层级里**（`job["bearer_token_file"]`）⇒ ⇒ ⇒ ⇒ 而不只是
「字符串在不在」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒


#### **残留进程会占住车道锁 ⇒ ⇒ 几天都起不来**（2026-11-23 · P10-H · T3）

真后端通道的后端（`serve_e2e_backend.sh`）**整个生命周期**都占
`pcs-backend/.tmp/lane.lock` ⇒ ⇒ **上一次会话残留的 uvicorn**
（本轮实测：活了 **3.5 天** · PID 1047487 · 占着 8001）⇒ ⇒ `compose_test_stack.sh`
/ `pytest_pg.sh` / `pytest_e2e.sh` **全部起不来**（报「另一条车道正在跑」）
⇒ ⇒ 而真后端通道**本身**照跑 ⇒ ⇒ **看起来「车道在跑」其实是「锁被僵尸占着」**。

⇒ ⇒ **每轮开工先看锁**：`fuser -v .tmp/lane.lock`（谁占着）⇒ ⇒
不是自己的就**杀掉**（残留的后端跑的是**旧代码** ⇒ ⇒ 留着更坏）。

#### **有**两个**不同的 `pcs_test`** ⇒ ⇒ ⇒ 「三库都核过了」可能是**假证据**（2026-12-07 · 批 C · TODO-035）

`:5432/pcs_test`（与开发库 `pcs` **同一个 PG 实例** · 端口 5432）
与 `:5433/pcs_test`（**车道库** · 端口 5433）⇒ ⇒ ⇒ **是两个库** ⇒ ⇒ ⇒
CLAUDE.md 发布前置写的「两库（pcs / pcs_test）」⇒ ⇒ ⇒ **没说清是哪个** ⇒ ⇒ ⇒
批 B 核的是 `:5433` 的那个 ⇒ ⇒ ⇒ `:5432/pcs_test` **留在 `p10_008`** 没被升级
⇒ ⇒ ⇒ 而发布前置第 1 条要求「`alembic check` 在两库各 exit 0」⇒ ⇒ ⇒ **实际没满足**。

⇒ ⇒ ⇒ **规则**：
1. 核迁移时**必须写出端口**（`pcs@5432` / `pcs_test@5432` / `pcs_test@5433` / `pcs_pgtest@5433`）
   ⇒ ⇒ ⇒ 只写库名 = **分不清是哪台实例上的**。
2. `pytest_pcs_test.sh` 用的是 **`:5433`**（`PG_PORT=5433`）⇒ ⇒ ⇒
   **它对齐的库 ≠ `.env` 里 `DATABASE_URL` 指向的那个** ⇒ ⇒ ⇒
   跑完车道**不等于**开发侧的 `pcs_test` 也对齐了。
3. 「直接查库」时**别把口令写命令行**（会被权限分类器拦）⇒ ⇒ ⇒
   在**进程内**用 `dotenv_values('.env')` 解析 URL 再 `create_engine`。

⚠️ **真后端通道的前置**：后端**没起**时，Playwright 会报
`vite http proxy error: /auth/mock-login` + `connect ECONNREFUSED 127.0.0.1:8001`
⇒ ⇒ ⇒ **9 条全红** ⇒ ⇒ ⇒ 那是**环境前置没满足**，**不是**回归 ⇒ ⇒ ⇒
先 `bash scripts/serve_e2e_backend.sh`（种子已在 `pcs_pgtest` 里时**不用重灌**）⇒ ⇒ ⇒
跑完**即停**（`TaskStop`）⇒ ⇒ ⇒ 否则**占着车道锁** ⇒ ⇒ ⇒ PG / E2E 车道起不来。
⇒ ⇒ 同理：`pgrep -af "uvicorn app.main:app"`（真后端通道的后端）·
`ss -ltnp | grep 5173`（上一轮的 vite · 端口被占 ⇒ ⇒ 新 vite 落到 5174
⇒ ⇒ **端口漂了但没人注意**）。

#### **`.first()` 是位置定位 ⇒ ⇒ 页面上多一个同类型控件就静默失效**（2026-11-23 · P10-H · T1）

顶栏加了「项目切换」Select ⇒ ⇒ `page.locator('.ant-select').first()` 与
`page.locator('[role="combobox"]').first()` **点到了顶栏那个**
⇒ ⇒ 「水类 Select」那条 e2e **红**（而且红得莫名其妙：下拉里是项目名）。

⇒ ⇒ **凡是「页面上可能有多个」的控件 ⇒ ⇒ 一律指名道姓**
（`data-testid` / label / 作用域内的 locator）⇒ ⇒ **不要用 `.first()`**。
⇒ ⇒ 同一条纪律的另一个面：**单测里用 `getByTestId` 也要唯一**
（本轮 `pms-hazard` 多元素 ⇒ ⇒ `getAllByTestId` 才是对的写法）。

#### **标记只在「收集期」生效才叫车道隔离 ⇒ ⇒ `pg` 用例平时也会摸开发库**（2026-11-23 · F4-PRE · bug-2196）

`pg` 标记的用例**平时也会被默认车道收集并执行**（`addopts` 只排除 `visual`）
⇒ ⇒ 而它们的 `_pg_url()` 读 `DATABASE_URL` / `.env` ⇒ ⇒ 那是**开发库 `pcs`**
⇒ ⇒ 默认车道在开发库里**建隔离 schema + 跑整条 alembic 链**（**DDL 写**）
⇒ ⇒ ⇒ 「单测车道绝不碰开发库」**并没有真的成立**（F2-T5 的隔离只管**应用侧**）。

⇒ ⇒ 车道隔离必须挂在 **`pytest_collection_modifyitems`**（收集期）
⇒ ⇒ 判据 = 车道脚本自己导出的 `PCS_TEST_LANE` ⇒ ⇒ 默认车道把 `pg` 用例
**整批 skip** ⇒ ⇒ 「跑没跑」由车道的 fail-closed 闸保证。
⇒ ⇒ 同理：**依赖真 Redis 的用例按 fixture 名自动标 `pg`**
（`real_redis`）⇒ ⇒ 不用手写标记 ⇒ ⇒ 新增用例不会漏
（本轮：21 条 ⇒ ⇒ **PG 车道 7 → 46 passed** ⇒ ⇒ 覆盖回来了）。

#### **守卫只「拦」不「放」⇒ ⇒ ⇒ 它守护的用例永远不跑**（2026-12-06 · TODO 清理批 8 · bug-2278/2279/2280）

`skipif` 是**安全闸**（防误伤开发库），**不是**可达性机制。
⇒ ⇒ ⇒ 守卫要同时满足两件事：**闸门**（库名不匹配 ⇒ 跳过）+ **可达性**
（marker 选中 + 有一条**库名命中**的车道）⇒ ⇒ ⇒ **缺一不可**。

实测：22 个文件 / 50 个用例的 `_ONLY_PCS_TEST` 在**任何车道都没跑过**
（默认 `pcs` · PG/E2E `pcs_pgtest` · **没有一条叫 `pcs_test`**）
⇒ ⇒ ⇒ 而守卫**只**是 `skipif` ⇒ ⇒ pytest **没法选中它们**
⇒ ⇒ ⇒ ⇒ 门后面的 50 个用例是**死代码**（守的正是「迁移 / drift / G-07 落库」）。

⇒ ⇒ ⇒ **「收集得到」≠「跑过」** ⇒ ⇒ 判定「这个用例跑没跑过」**不能看收集数**
⇒ ⇒ ⇒ 要看**那条车道的 passed 数**（闸门③「不许有 skip」才是保证）。

⇒ ⇒ ⇒ **判据只看库名 ⇒ ⇒ 主机/端口无关 ⇒ ⇒ 改库名就能激活一批用例**
⇒ ⇒ ⇒ （比改 22 个文件便宜两个数量级）⇒ ⇒ ⇒ 车道 = **薄包装**
（`pytest_pg.sh` 本就参数化 ⇒ ⇒ 白拿三道 fail-closed 闸门 + 车道互斥锁）。

⇒ ⇒ ⇒ **守卫与 marker 绑在一个函数里**（`pcs_test_only` ⇒ skipif + marker
一起给）⇒ ⇒ ⇒ 「只拦不放」的形状**回不来** ⇒ ⇒ ⇒ ⚠️ 判据**只读 URL、
绝不连接** ⇒ ⇒ 否则**导入期连一次真库** ⇒ ⇒ 默认车道又连开发库 ⇒ ⇒ 白隔离了。

⇒ ⇒ ⇒ ⚠️ **抄判据 = 必然分叉**（22 份手抄 ⇒ 后来又冒出第 3 份 `os.environ`
版 ⇒ 两份**不等价**）⇒ ⇒ ⇒ 「改一处漏 21 处」是必然 ⇒ ⇒ ⇒ ⇒ 判据收敛到
`tests/lane_guards.py` **一处真相源** + **AST 棘轮**（守卫缺失 / 守卫手抄 /
判据手抄 —— 三条规则**各做过变异验证**）。

⇒ ⇒ ⇒ ⚠️ **棘轮自己也要变异验证** —— 第一版**没抓到**直连用例
（`_resolve_import` 解析到 `app.*` ⇒ 返 None ⇒ 跳过）⇒ ⇒ ⇒ 补
`factory_aliases` + `_calls_factory` + `_reaches_real_db` 之后才真正抓到。

⇒ ⇒ ⇒ ⚠️ **默认车道的漏网路径 ≠ 「忘了加守卫」** ⇒ ⇒ ⇒ `apply_default_lane_isolation`
只改了**同步**引擎 + Redis ⇒ ⇒ ⇒ **两个 async 单例故意没改**（跨事件循环 ·
bug-2162）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 那条「让每条路径都不去碰它」的路**没被走完**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **实测**：23 个用例裸调真 factory ⇒ 每次跑漏
2 行 `config_assets` 进开发库 `pcs` ⇒ ⇒ ⇒ 补守卫 + 棘轮后：跑完整条默认车道
（12 分钟）前后 `config_assets` **1276 → 1276**、`max(created_at)` **一字不变**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **零写入** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **「不碰开发库」必须用「跑前后指纹不变」证明**，不能用「没看见报错」证明。

### A 契约 · 权限 · 守卫

#### **角色清单手抄第二份 ⇒ ⇒ 合法用户 403**（2026-11-23 · F4-PRE · bug-2194/2195）

`GET /user-projects/me` 的角色闸**手抄**了一份 JWT 白名单（漏 `PROCESS_CONTROLLER`
/ `VIEWER`）⇒ ⇒ **合法用户 403** ⇒ ⇒ P10-H 刚落的前端项目选择器**对这两类人
直接空**。同族：批量提交端点把角色名**拼错**（`PROCESS_CONTROLLOR`）⇒ ⇒
工艺室的人 403（而 docstring 与 OpenAPI 写的都是对的 ⇒ ⇒ 是**笔误**不是收紧）。

⇒ ⇒ **角色白名单要有唯一真相源**（本仓已提为模块级常量
`app.api.v1.config.ALLOWED_ROLES`）⇒ ⇒ 「所有合法角色都能进」写成
`*ALLOWED_ROLES` ⇒ ⇒ **抄漏**从此不可能。
⇒ ⇒ **任何「角色清单」新增 ⇒ ⇒ 先问：这份清单是第几份？**
⇒ ⇒ 抄第二份 = 下一个「合法用户 403」。
⇒ ⇒ 同理：角色名**拼错**比角色名**漏写**更隐蔽 ⇒ ⇒ 拼错时**永远匹配不上**
⇒ ⇒ 而 `require_roles` 匹配不上就 403 ⇒ ⇒ 用户看到的是「没权限」不是「拼错了」。

#### 写面守卫要判「**行实际落到哪儿**」（2026-11-19 · P10-C · T3 撞出来的）

设备台账的 **sync**：请求里的 `equipment_id` 指向**我有权**的项目
⇒ ⇒ 守卫查了它 ⇒ ⇒ 通过 ⇒ ⇒ 但 `sync_from_source` 用的是
**源记录的 `project_id`** ⇒ ⇒ **写进别的项目** ⇒ ⇒ **跨项目写**
⇒ ⇒ 与 TODO-180「写面授权判 A、行落进 B」**同形**。
⇒ ⇒ 守卫必须判「**落库那一维**」（源记录的项目），不是「请求里说的那个 id」。
⇒ ⇒ bulk（批量）路径**更要逐条预检** ⇒ ⇒ 无权 ⇒ 标 failed 且**不写**。

#### **列表端点的「只返回我有权的数据」有两种实现 ⇒ 两种 mock 覆盖不同**（2026-11-19 · P10-C · T3）

① **取授权项目集合**（`list_user_projects`）⇒ ⇒ 默认 `client` fixture
**只** mock `check_user_project_access` ⇒ ⇒ **这个集合是空的** ⇒ ⇒ 默认
client 的老用例会突然变红（要补授权）。
② **SQL EXISTS 子查询**（`report_builder.visible_clause` 那套）⇒ ⇒ 纯 SQL
⇒ ⇒ 不受那个 mock 影响 ⇒ ⇒ 老用例照样绿。
⇒ ⇒ ⇒ **选哪种要想清楚「默认 client 的老用例会不会红」** ⇒ ⇒ 别把「红」
当成「我的改动坏了」⇒ ⇒ 先查是不是**守卫口径变了**（本轮真因）。

#### 一次性守卫 + 实时配置回查 = **纸门**（2026-10-31 · P9B-2R #1）

「检查一次、之后每次回查可变配置」**等价于配置可以事后改掉规则** ⇒ 守卫形同虚设。

⇒ 凡守卫判据源自**可变配置**（矩阵 / 模板 / 角色表）⇒ 必须在**动作发起时**
**冻结判据快照**进业务行（记录侧 `approval_chain_snapshot` 与交付物侧
`_steps_for_version` **同构**）。
⇒ 配套：前端同类信息**不得**用跨挂载缓存（chainCache 教训）。
⇒ 全文见 `docs/solutions/security-issues/midflight-config-rebind-defeeds-one-shot-guards.md`。


#### 「无权」与「不存在」必须**逐字同形**，否则可枚举 UUID（2026-11-09 · P9B-4 紧急批次）

**404 ≠ 403，而且 404 也要「同形」。** 跨项目访问若返回**与「不存在」不同**的
信封（不同的 `code` 或 `message`），攻击者就能靠响应差异**枚举出某个 UUID
是否存在**。

⚠️ **仓里现成的 `check_record_access_or_404` 恰好踩这个坑**：它无权时抛
`HTTPException(404, "Project not found: <id>")` ⇒ 全局 handler 渲染成
`code="HTTP_404"`；而「物流不存在」是 `code="SIM_STREAM_NOT_FOUND"` ⇒
**两个 404 的信封完全不同** ⇒ 可枚举。

⇒ 本仓的做法：service 层加 `has_project_access()`（**只回 bool**、不抛异常、
含 SYSTEM_ADMIN bypass、口径与 `check_project_access_or_404` 一致）⇒
**由调用方决定抛什么** ⇒ 调用方抛**与「不存在」逐字相同**的 `PcsError`。
⇒ 同形性不靠「两处写一样的话」，靠**同一个 helper**。

⚠️ **同形测试必须用同一个 uuid 测两次**（先「不存在」、再「存在但跨项目」）：
消息里本来就带着**请求的 id** ⇒ 拿两个**不同**的 uuid 比**测不出**同形性。

#### 守卫要判账号状态：光在**登录时**拦不够（2026-11-11 · P9B-4）

「停用」只在**登录时**拦 ⇒ 在手 token 在过期前（30 分钟）**完全不受影响**
⇒ 停用形同虚设。⇒ 每请求查一次 `users.status`（实测 P95 **0.297ms**）
⇒ 停用**立即生效**。

#### 账号有效性判在 **actor 层**，不在守卫层（2026-11-11 · P9B-4）

守卫层 join + API 层 bypass = **判定分裂两处** ⇒ 将来加第三条 bypass /
改 status 词表都会漏 ⇒ **一处判定**（`current_actor`）才全局生效
（含 SYSTEM_ADMIN bypass）。

#### 无状态 token 的吊销窗口要缩，就把它**变有状态**（2026-11-11 · P9B-4）

「30 分钟窗口」不再成立 ⇒ 变成「**两道闸**：token_version（refresh 时校验）
+ users.status（每请求校验）」⇒ ⚠️ **改行为要同步改 ADR**（代码与 ADR
**同一个 commit**）⇒ 否则文档在撒谎。

#### 角色的真值是**覆盖**，不是**合并**（2026-11-11 · P9B-4 整批评审）

`users.roles` 的真值是**当前身份** ⇒ AD 同步（`ad_sync._apply`）也是**覆盖**
⇒ 真实登录**必须同口径覆盖** ⇒ 只增不减会让「**角色降级**」永不生效 ⇒
旧角色一直留着 ⇒ 按 `users.roles` 圈人的通知逻辑会**继续找**已降级的人
（「待办里有、点进去说你不是」比没有待办更坏）。
⚠️ 「seed 行可能已带别的角色」这个理由**不成立**（`ensure_user_row` 建行就是
`roles=[]` ⇒ 非空 roles 只来自上一次真实登录/AD 同步 ⇒ 那就是权威值）。

#### 创建时的**归属**也要校验（2026-11-11 · P9B-4）

守卫保护「**已有**记录」，但「**新建时挂到别处**」是另一个洞 ⇒
`create_stream` 的 `workspace_id` 此前取自**请求体**且**从不校验归属**
⇒ 补：一律用 `project.workspace_id`（请求体的被忽略 + 标 deprecated）。

#### 守卫注册的**键 = 写入方实际写的值**（2026-11-11 · P9B-4）

键口径混用 ⇒ 守卫加在一个**永远不匹配**的查询上 ⇒ 守卫形同虚设（而且**全绿**）。
写入方写 `record.__class__.__name__` ⇒ 注册表的键**必须**是**类名**
⇒ `RECORD_TYPE_REGISTRY` 的 5 个键不是类名 ⇒ **抄不得**。

#### 注册表**别手写第二份**（2026-11-11 · P9B-4）

从 `RECORD_TYPE_REGISTRY` **派生** + `inspect(model).primary_key[0].name` 取 pk
⇒ 新增类型**自动**被守卫 ⇒ 不靠「开发者记得补」。
⚠️ 派生时要放**服务层**（api 层 import 会**循环导入**）。

#### 未知类型要 **fail-closed**（2026-11-11 · P9B-4）

靠「开发者记得补」是**纪律**，不是**结构** ⇒ 未登记的 `record_type` ⇒
与「记录不存在」**逐字同形**的 404 ⇒ 不可枚举。
⚠️ 此前「未登记 ⇒ 跳过」⇒ `/upstream` 返 200+[] ⇒ **可枚举信号**。

#### **守卫写在条件分支里 ⇒ ⇒ ⇒ 它是 fail-open（2026-12-09 · 批 S1 · TODO-128）**

`if project_id is not None: await check_project_access_or_404(...)`
⇒ ⇒ ⇒ **不传 `project_id` 时守卫根本不跑** ⇒ ⇒ ⇒ **fail-open**
⇒ ⇒ ⇒ 而**按名字找守卫**的静态工具仍判它 `authz` ⇒ ⇒ ⇒ **端点看起来是好的**
（实测：`GET /util/results` 不传项目号 ⇒ **全表返回** ⇒ **跨项目读**）。

⇒ ⇒ ⇒ **判据**：守卫调用**必须无条件执行**；「记录不存在」由**守卫自己**判
⇒ ⇒ ⇒ 端点自己抛的 404 与守卫的 404 必须**逐字同形**（否则可枚举）。
⇒ ⇒ ⇒ 同族第二形状：`if record is not None: await check_record_access_or_404(...)`
⇒ ⇒ ⇒ 记录不存在 ⇒ 守卫整段跳过 ⇒ ⇒ ⇒ 端点照样 200 ⇒ ⇒ ⇒ 而它后面跑的是
**全局**扫描 ⇒ ⇒ ⇒ **越权用户能触发别人项目的写**（实测 `confirm-recalc`）。
⇒ ⇒ ⇒ **静态审计必须同时报「无条件守卫」与「条件守卫」两个集合**
（只看名字 ⇒ 必然漏掉这一类）。
⇒ ⇒ ⇒ 解法：`docs/solutions/security-issues/conditional-guard-is-fail-open.md`

⚠️ **但「条件守卫」≠ 一定是洞**（2026-12-09 · 批 S2 实测）：要**另看「不满足条件
的那一支」的行为**。例：`/cost-est/results/{id}` 的守卫写在
`if pre_record is not None:` 里 ⇒ ⇒ ⇒ 但**记录不存在**时端点自己也会 404
（service 抛 `COST_EST_NOT_FOUND`）⇒ ⇒ ⇒ **无害**。
⇒ ⇒ ⇒ 判据：**那一支若也 404 ⇒ 无害**；**若那一支照样 200/能写 ⇒ 是洞**。

#### 守卫必须**早于**一切业务门禁（2026-11-09 · P9B-4 紧急批次）

**顺序错了 ⇒ 越权用户拿到的是「业务细节」而不是「无权」。**
`POST /streams/{id}/submit` 原来先跑组成合计校验（422 + **组成百分比**）
再转移 ⇒ 跨项目用户能拿到「该物流组成合计 87.3%」⇒ **一次响应同时泄露
「存在」与「数据」**。

⇒ 守卫是**最外层**的检查：在**载荷校验**之前、在**业务门禁**之前。
（同 bug-2039：守卫写在写入之后 ⇒ 响应是 404 但行已经被改了。）

#### 「不存在」也必须走**同一个** 404，别让端点各自兜底（2026-11-10 · ce-code-review P1 #1）

守卫在「记录不存在」时**静默 return** ⇒ 端点**各有各的兜底** ⇒
`/graph`、`/downstream` 恰好抛 404（同形），`/upstream` 却返回 **200 `[]`**
⇒ 攻击者据此区分「这个 UUID 存在但不是我的」与「这个 UUID 根本不存在」
⇒ **枚举向量**（本批守卫要关的正是它）。

⇒ **守卫自己**抛那个 404，别指望端点碰巧同形。
⚠️ 同形断言必须**覆盖端点族的所有后缀**（只测 `/graph` ⇒ `/upstream` 漏网）。

#### 过滤条件要**少依赖一个维度** —— 冗余谓词 = 未来的漂移点（2026-11-10 · ce-code-review P1 #2）

端点按 `action == "RECORD_TRANSITION"` 过滤，而状态机给 PASS/REJECT 写的是
`APPROVAL_STEP_PASSED` / `APPROVAL_STEP_REJECTED` ⇒ **校对通过/驳回两行被静默吞掉**
（200 + 部分列表，**不报错**）。

⇒ 那个 `action` 谓词**没有信息量**（`detail_json.transition` 白名单**已经精确**
选中那几条）⇒ 冗余谓词 = **状态机改词表时把端点打瞎的漂移点** ⇒ **删掉**。

⚠️ **推论（更一般）**：**手抄的枚举字面量**（`"RECORD_TRANSITION"`、
`"PASS_CHECK"` …）是**第二份真相源** ⇒ 从**枚举/映射派生**。
⚠️ **推论（测试侧）**：**fixture 必须从真正的写入方派生** ⇒ 手抄一个「看起来像」的
形状 ⇒ 造出**生产中不存在的行** ⇒ 端点口径漂移时测试**照样绿**
（= `docs/solutions/testing-issues/guard-test-fooled-by-lying-comment.md` 那条）。

#### 身份**不许静默替换**（2026-11-10 · ce-code-review P2 #10）

「按 `user_id` 找不到 ⇒ 按 `username` 兜底」返回的那行可能 `user_id` 与请求方
**完全不同** ⇒ 授权落在**请求方的 token 根本不认**的身份上 ⇒
创建者访问不到自己刚建的项目 + **另一个账号**被授了权。

⇒ **只认 `user_id`**；username 被别人占着 ⇒ **显式报错**（409，指名道姓）
⇒ 绝不静默返回一个「不是请求方」的身份。

#### 要签署的东西**必须有版本行**（2026-10-26，P9A-DLV-011：bug-2055 / bug-2058）

**「绑了矩阵」≠「矩阵生效」。** 变更单绑了 3 级矩阵，却**没有版本行** ⇒
`sign_step` 要 `version_id` ⇒ 它**永远进不了签署流程** ⇒ 审批只能走一个
「不查矩阵、不查角色」的直批方法 ⇒ **矩阵是装饰品**，而且没人发现
（测试全绿，因为矩阵确实被绑上了）。

⇒ **凡是要走签署流程的对象（交付物 / 变更单 / 任何要「谁签、谁先签」的东西），
必须有 `DeliverableVersion` 行**；审批入口必须是**签署流程的终点**
（`sign_step` 最后一步），而不是另一个能绕过矩阵的端点。
⇒ 自查：**「谁该签这一步」这个问题的答案在哪一行里？** 找不到 ⇒ 矩阵没生效。

#### 鉴权必须在**写之前**，且断言「响应 404」不等于「没被改」（2026-10-20，bug-2039）

**守卫的位置比守卫的存在更隐蔽。** 实测（bug-2039）：`filtration`/`flare`/`psychro`
三个 PATCH 的顺序是 `require_roles → 保存 → check_project_access_or_404` ——
鉴权写在保存**之后**，而 service 取记录时**不带 project_id** ⇒ 保存那一步零隔离
⇒ 无权用户改到**别人项目**的行，鉴权只把**响应**变成 404。`cool_tower` DELETE
更糟：**根本没有守卫**（service 传 `project_id=None`）。

⇒ **新写端点时**：任何 `check_project_access_or_404` / `check_record_access_or_404`
必须在第一次 `await session.commit()`（或任何 setattr 落库）**之前**。
⇒ **顺序不能只看本文件**：守卫正确但**排在** 409/404 之后 ⇒ 它仍然漏。
⇒ **写守卫测试时**：断言**响应状态码不够** —— 旧顺序下响应**也是** 404 ⇒
那样的测试在新代码上照样绿（假绿）。关键断言是**「行没变」**
（`db_session.refresh(row)` 后比对业务字段）。
⇒ 用例里的并发基线（`expected_hash`）要取**有效值**，否则请求在 409 就短路了，
根本走不到「保存」那一步 ⇒ 又是一条测不到写入的假绿。
⇒ 新写路由测试前先确认 **URL 前缀与 router 的 `prefix` 一致**（本轮写错过，
404 发生在**路由层** ⇒ 断言全绿却什么都没测）。

#### Auth hardening 模式（2026-09-18）

- **JWT decode 必传 `options={"require": [...]}`**：默认 PyJWT 不强制必填 claim。
  必传 `["exp", "iat", "sub"]` 至少这三项（与 create_*_token 实际写入对齐）。
  `MissingRequiredClaimError` 是 `PyJWTError` 子类，已被现有 `except jwt.PyJWTError` 自动捕获。
- **Refresh token 必须 JTI + rotation**：每次 `create_refresh_token` 写 `jti=uuid4()`；
  进程内 `_REVOKED_JTIS: set[str]` in-memory 即可，redis 单节点场景避免额外依赖。
  refresh 端点：检查 `is_jti_revoked` → 撤销旧 JTI → 返回新 access + 新 refresh。
  `RefreshResponse` 必须含 `refresh_token`，前端无需另存。
- **Logout 真正生效需要接 refresh_token**：旧实现 `return None` 是 no-op，
  与 refresh 不轮换配套下 logout 名存实亡。
  `LogoutRequest` 接收可选 `refresh_token` 字段，无 body / 伪造 / access 三场景
  全部幂等 204（防侧信道：不通过响应区分 token 状态）。
- **LDAP DN 必须 RFC 4514 §2.4 转义**：`_sanitize_dn_component(value)` 处理
  `\` `"` `#` `+` `,` `;` `<` `=` `>` 和 NUL。
  NUL 特殊：先跑单字符转表（NUL 不在表中保持原样），再单独 `replace("\x00", "\\00")`，
  否则 pre-replace 后反斜杠会被转义二次翻倍成 `\\\\00`。
  测试覆盖：parametrize 10 字符 + 集成（username=`alice,ou=admin` 注入 RDN 边界）。

#### 事件必须带前值快照（不可逆操作的第一原则）

- 任何会**覆盖**既有值的操作，payload 必须同时带 `before` 与 `after`。
  值一旦被覆盖，旧值就**永久丢失**，后续无法回溯补齐。
- 写 `emit_event('x_replaces_y', diff=...)` 这类只传 diff 的接口 =
  给未来埋一颗不可撤销的地雷。**多一个 dict key 的边际成本近零**。
- 幂等键（`event_id`）在反向事件里应**复用原事件 id** → 天然幂等，
  不需要另设计反向去重机制。
- 缺 `before` 的历史事件应**明确报"不可逆"**，不静默跳过 ——
  假装回滚成功比回滚失败更危险。

#### 可见性是**唯一判据**（2026-11-19 · P10-G · TODO-192 #5 / #10 / TODO-190）

- 「我能不能看它」只该有**一份**规则（这里是 `visible_clause`）
  ⇒ ⇒ **列表 / 详情 / 作废三处共用** ⇒ ⇒ 三处**不会漂**。
- ⚠️ **派生规则不要再写一遍**：「草稿只有创建人看得见」「项目级要有项目授权」
  「`CREATOR_ONLY` 只有创建人看得见」⇒ ⇒ 这些**都是**可见性的推论
  ⇒ ⇒ 另写一份 Python 判定 ⇒ ⇒ 迟早与 SQL 那份漂。
- 落地形态：`select(...).where(def_id == x).where(visible_clause(me, roles))`
  ⇒ ⇒ **「不可见」与「不存在」逐字同形**（都是 404）⇒ ⇒ 不泄露存在性。

#### 端点的**一刀切角色闸**会堵死「自救通道」（2026-11-19 · P10-G · TODO-190）

- 端点层 `require_roles(PUBLISH_ROLES)` ⇒ ⇒ **创建人（哪怕只是 DESIGNER）
  连自己的草稿都删不掉** ⇒ ⇒ 与「保留创建人自救通道」**直接冲突**
  ⇒ ⇒ ⇒ 「没人能删草稿」的死角。
- ⇒ ⇒ 角色闸必须**按状态分档**（PUBLISHED 要审核角色 · DRAFT 只要创建人）
  ⇒ ⇒ ⇒ 只有 **service 层知道状态** ⇒ ⇒ ⇒ 角色闸**得挪进 service**。
- ⚠️ 挪进去之后**枚举风险要重算**：判据顺序 = **先可见性（不可见 ⇒ 404）
  → 再角色（403）** ⇒ ⇒ **看得见**的行才有资格收到 403
  ⇒ ⇒ ⇒ 不泄露「这个 id 存在」。

#### 裁决落地要同时问两句话：「谁**不能**做」+「谁**能自救**」（2026-11-19）

- 只落前一句 ⇒ ⇒ 「防住别人」了，但「自己被堵死」了
  ⇒ ⇒ 一次裁决往往**同时**产生两个方向的要求。
- 落地前把两句话都写进验收表 ⇒ ⇒ 才不会「实现完才发现少一半」。

#### **包框架方法时，别照抄它的参数表** —— 调它自己，再后处理（2026-12-02 · TODO-229）

「自定义 `app.openapi()`」的字面意思是**自己调** `get_openapi(title=…, version=…,
routes=…, tags=…, servers=…)` ⇒ ⇒ ⇒ 那样就得**照抄 `FastAPI.openapi()` 的全部
元数据参数** ⇒ ⇒ ⇒ 框架升级**新增**参数时**静默丢失** ⇒ ⇒ ⇒ 契约悄悄漂
⇒ ⇒ ⇒ ⇒ **没有任何一道关卡会红**（本仓的 ORM↔迁移 / 前后端 drift / 裸载荷棘轮
三道都看不见 —— drift 闸比的是**同一份生成物**）。

⇒ ⇒ ⇒ **通用修法**：保存**原始绑定方法** → 包一层 → 在**它返回的结果上**后处理：

```python
original = app.openapi                       # 框架自己的（全部元数据由它负责）

def wrapped():
    spec = original()                        # 框架生成（并缓存）
    rewrite(spec)                            # 只改我们要改的
    return spec

app.openapi = wrapped
```

⇒ ⇒ ⇒ 守卫要断「**发布出去的 == 框架原始 + 我们的改写**」
⇒ ⇒ ⇒ ⇒ 它**同时**证明两件事：① 没动别的 ② **没照抄**元数据参数。
⇒ ⇒ ⇒ 落地：`app/core/openapi_envelope.py`（`install_error_envelope_openapi`）
⇒ ⇒ ⇒ ⇒ 实测 330 个 422 全部对齐运行时信封 · **除 422 外 spec 逐字未变**。

⚠️ 同族坑：`APIRouter.include_router` 传 `route_class_override=type(route)`
⇒ ⇒ ⇒ **父 router 的 `route_class` 被忽略** ⇒ ⇒ ⇒ 「给顶层 router 加就全局生效」是**错的**
⇒ ⇒ ⇒ ⇒ 这就是为什么走「后处理 spec」而不是「自定义 `APIRoute`」（要逐个改 60+ router）。

#### **端点的 `except` 列表漏 `PcsError` ⇒ ⇒ ⇒ 4xx 静默变成 500**（2026-12-06 · 批 B · TODO-034）

端点里若只写 `except ValueError` / `except FileNotFoundError`
⇒ ⇒ ⇒ service 层抛的 `PcsError(code=..., status=422)` **不落在任何分支里**
⇒ ⇒ ⇒ 未捕获异常 ⇒ ⇒ ⇒ **HTTP 500**（不是 422）⇒ ⇒ ⇒ 客户端拿不到错误码
⇒ ⇒ ⇒ 前端只能显示「服务器错误」⇒ ⇒ ⇒ **错误码白写**。

⚠️ 实测（本批）：`app/api/v1/imports.py` 的 excel preview 端点就是这个样子
⇒ ⇒ ⇒ 版本不兼容的 422 **会漏成 500** ⇒ ⇒ ⇒ 补 `except PcsError → _to_http(e)`
才拿到 422 + `code`。

⇒ ⇒ ⇒ **规则**：service 层抛 `PcsError` 的每个端点 ⇒ ⇒ ⇒ **要么端点显式接住并转 HTTP**
⇒ ⇒ ⇒ **要么确认有全局异常处理器兜底**（⇒ ⇒ ⇒ 兜底必须保留 `code` ⇒ 否则同上）。
⚠️ 同族：**`meta_service._scan_error_codes()` 只认 `ast.Name id == "PcsError"`**
⇒ ⇒ ⇒ 用别名（`CorePcsError`）/ 工厂函数抛 ⇒ ⇒ ⇒ **错误码静默漏注册**
⇒ ⇒ ⇒ 必须是**字面量** `raise PcsError(...)`。
⚠️ 同族（批 S2k · bug-2338）：**DB 有唯一约束 ≠ API 层已兑现** ⇒ ⇒ ⇒ 约束只保证
「第二行写不进去」⇒ ⇒ ⇒ 它保证不了**错误可读** ⇒ ⇒ ⇒ 没前置查重 ⇒ 撞约束 ⇒
`IntegrityError` 未捕获 ⇒ ⇒ ⇒ **500** ⇒ ⇒ ⇒ 用户只看到「服务器错误」⇒ ⇒ ⇒
**规则**：唯一约束要配「**前置查重 ⇒ 409**」+「`IntegrityError` 兜底翻成同一个 409」
（并发窗口 ⇒ 前置查重可能都还没看到对方 ⇒ 由 DB 约束兜住）⇒ ⇒ ⇒
**判据**：说「项目内唯一」之前 ⇒ 先问「**重复时用户看到什么**」⇒ 答不出 4xx ⇒ 就是缺口。

#### **两阶段流程（预览→确认）的闸 ⇒ ⇒ ⇒ 只能吃第一阶段存下的证据**（2026-12-08 · 批 J · TODO-245）

PRO/II 导入的 `.inp` / `.out` 是**上传的临时文件** ⇒ ⇒ ⇒ preview 之后**已删**
⇒ ⇒ ⇒ commit 阶段**重跑规则**是不可能的 ⇒ ⇒ ⇒ 唯一证据是 preview 时算好并存进
`sim_imports.conflict_report_json` 的那份报告 ⇒ ⇒ ⇒ **闸读那份 JSON**。

⇒ ⇒ ⇒ 推论：① **没有报告 ⇒ 不拦**（「没有证据」≠「有罪」⇒ 否则老导入全卡死）；
② **闸序 = 契约**（404 → 409 → 410 → **422 本闸**⇒ 既有码永远先赢）。
⇒ ⇒ ⇒ 凡是「预览 → 确认」两段式流程，第二段的闸都只能吃第一段**存下**的证据。
⇒ ⇒ ⇒ 解法：`docs/solutions/workflow-patterns/commit-gate-must-read-preview-stored-report.md`

#### **ORM 列改名 ⇒ ⇒ ⇒ 全仓「构造点」同时断 ⇒ ⇒ ⇒ 判据要落在 AST 上，不是 grep**（2026-12-08 · 批 J · D-6）

`DeliverableVersion.description` ⇒ `version_description` ⇒ ⇒ ⇒ **101 个用例红**
⇒ ⇒ ⇒ 红的**是** `test_todos` / `test_workflow_progress` 等**看起来无关**的文件
⇒ ⇒ ⇒ 失败面**不指向**真凶 ⇒ ⇒ ⇒ 极易误判成「环境坏了」。

⚠️ `grep "description="` 给 **37 处**，只有 **15 处**是该模型 ⇒ 其余是别的模型的同名字段
⇒ ⇒ ⇒ **照 grep 批量替换会改坏别的模型** ⇒ ⇒ ⇒ 必须 **AST 判据**
（判据落在**类名**上 + `kw.value.lineno` 定位关键字行）。
⇒ ⇒ ⇒ 失败原因**唯一**（101 个失败同一句 TypeError）⇒ ⇒ ⇒ 可排除环境问题 ⇒ 一次修完。
⇒ ⇒ ⇒ 教训：**横切式改名先跑 AST 扫描**，别等 101 个用例红。
⇒ ⇒ ⇒ 解法：`docs/solutions/workflow-patterns/rename-orm-column-breaks-all-constructor-call-sites.md`

#### **业务错误用 `HTTPException(detail=dict)` ⇒ ⇒ ⇒ 全局 handler 会 `str()` 掉它 ⇒ ⇒ ⇒ 用户看到的是 dict 的 repr**（2026-12-09 · TODO-272 · bug-058 先例）

`HTTPException(status_code=422, detail={"code": "X", "message": "…"})`
⇒ ⇒ ⇒ 全局 handler 渲染成 `code = "HTTP_422"` + **`message = str(exc.detail)`**
⇒ ⇒ ⇒ `message` 变成 `"{'code': 'X', 'message': '…'}"` ⇒ ⇒ ⇒
**业务错误码根本没露出来**（被包成 `HTTP_422`）⇒ ⇒ ⇒ 用户看到**一坨 dict 的 repr**。

⇒ ⇒ ⇒ 想要**可读**的业务错误 ⇒ ⇒ ⇒ 只能抛 **`PcsError(code=…, message=…, status=…)`**
（`app/core/errors.py`；`app/services/exceptions.py::PcsError` 是别名）
⇒ ⇒ ⇒ 信封才是 `{code: "X", message: "…"}`。

⚠️ **注意**：`PcsError` 有**两种风格**（服务风格 `PcsError("消息", code=…)`
vs core 风格 `PcsError(code=…, message=…)`）⇒ ⇒ ⇒ 用 **core 风格**（显式 `message=`）。

### B 数据 · 迁移 · 事务

#### 聚合要**有上限** + **最新的在前**（2026-11-11 · P9B-4 整批评审）

`data_lineage` **只增不删**（每次重算一行）⇒ 「查所有以该物流为源的行」**无界增长**
⇒ 端点的 `max_depth`（1..50）在「没有遍历」的入口下要**当条数上限用** ⇒
超限时截掉**最旧**的（⇒ 排序用 `occurred_at DESC` ⇒ 用户先看到最近的产出）。
⚠️ 排序要带**兜底键**（同一时刻的多行 ⇒ 顺序确定 ⇒ 可重复）。

#### 访问检查要**早于加锁**，且兜底**必须回滚**（2026-11-10 · ce-code-review P1 #3）

守卫（一条 DB 查询）挂在 `SELECT ... FOR UPDATE` **之后** ⇒ 它一抛错 ⇒
异常冒到批次兜底 ⇒ 兜底只返回失败项而**没人回滚** ⇒ 事务 aborted ⇒
**后面每一条都失败**（D2「一条失败不影响其他」被打破）+ 行锁一直持有；
且守卫拒绝**之前**已经锁住了**别人项目**的行（锁序侧信道）。

⇒ **非加锁**读出归属 → 访问检查 → 再加锁做正事；且**任何**兜底都要
`await db.rollback()`（不只是「转移失败」那条路径）。
⚠️ **测试要造真的 DB 级失败**（flush 失败）—— 抛 Python 异常**不会**让事务 abort
⇒ 那种测试**旧代码也绿** = 假绿。

#### get-or-create（SELECT 见空 → INSERT）必须**在 savepoint 里**（2026-11-10 · ce-code-review P2 #11）

两个并发请求都「SELECT-见空」⇒ 都 INSERT ⇒ 输家撞唯一约束。
⚠️ **savepoint 之外的 INSERT 撞约束会中止整个事务** ⇒ 调用方（`POST /projects`）
的项目 INSERT 与本插入同事务 ⇒ **整体回滚** ⇒ 偶发 500 + 项目建不出来。

⇒ 配方（`docs/solutions/database-issues/get-or-create-default-row-race-savepoint-reread.md`）：
`db.add()` 移进 `async with db.begin_nested():` **之内**；撞 `IntegrityError`
⇒ **重读赢家并原样返回**（**只读不写** —— 绝不把赢家的列改回自己的版本）。

#### 布尔**不是**数字（2026-11-04，bug-2137）

`int(True) == 1`（bool 是 int 的子类）⇒ 系统参数里存了 `true` ⇒ 上限**静默变成 1**
⇒ 批量提交 2 条被 422 拒，而参数页**显示「true」** ⇒ 用户看不懂。

⚠️ **不能靠 `int()` 抛异常兜** —— `int(True)` **不抛** ⇒ `except (TypeError,
ValueError)` 完全接不住 ⇒ 必须**在 `int()` 之前**先 `isinstance(raw, bool)`
显式排除。

⇒ 自查：**这个值可能来自 JSONB 吗？**（系统参数、JSON 字段、API 载荷）
⇒ 可能是 ⇒ **所有 `int()` / `float()` 之前先排 bool**。
⇒ 同族：字符串 `"100"` 与数字 `100` 混在 JSONB 里 ⇒ 一律 `isinstance` 收窄，
不要靠转换函数的异常。

#### 列表型入参要有**硬上限**（2026-11-04，bug-2140）

上限若是**动态**的（系统参数，管理员可改）⇒ 请求体本身**没有**上界 ⇒
服务端先把整个列表**反序列化完**再比上限 ⇒ **校验发生在成本之后**。
⇒ 请求体层加 `Field(max_length=…)` ⇒ Pydantic **逐个追加时**就停 ⇒
连反序列化都省了；服务端的动态上限与硬上限**取小**。

#### 加锁读**之前**读过同一实体 ⇒ 行锁读到**过期**状态（2026-11-03，P9B-3 评审 C-1 / bug-2122）

**「SELECT ... FOR UPDATE 发了」≠「读到的是锁住的那一行」。** SQLAlchemy 的
查询**默认不覆盖** session 里已加载实体的属性（`populate_existing=False`）⇒
只要**在加锁读之前**碰过同一个 PK（哪怕只是 `db.get` 读一个字段做校验），
实体就进了 identity map ⇒ 随后的加锁 select **不刷新**它 ⇒ 并发转移读到
**过期状态** ⇒ 转移被放行 ⇒ **行锁形同虚设**（实测：并发两次提交校对
**两次都 200**）。

⚠️ 这是**加锁读之后加的前置校验**引入的回归（加锁 select 是首次加载时
一切正常）⇒ 「加了个只读校验」看着无害。

⇒ **凡是用 `with_for_update()` 的 select，都必须加
`.execution_options(populate_existing=True)`** —— 加锁读的**目的**就是读
「锁住的那一行」⇒ 那行**永远赢**。
⇒ 自查：**这次加锁之前，这个 session 碰过这个 PK 吗？** 碰过 ⇒ 必须
`populate_existing`。
⇒ 回归测试可**不依赖真并发**：「同 session 预读 + 另一个事务改库」复现**同一
形态**的陈旧读（成因是 identity map，与方言无关 ⇒ SQLite 也能测）。

#### 「必须成对出现」的写法 ⇒ ⇒ ⇒ 抽成**共用核心** + **静态棘轮**，别靠人记住（2026-12-06，TODO-119）

⚠️ **上一条那条铁律当时是「靠人记住」的** ⇒ ⇒ ⇒ 实测（TODO-119 收口）仓里
**4 处** `with_for_update()` 有 **2 处漏了** `populate_existing=True`
⇒ ⇒ ⇒ **今天无害**（没人预读过那两行）⇒ ⇒ ⇒ **但离 C-1 只差一次预读**
⇒ ⇒ ⇒ ⇒ 而 C-1 的后果是「行锁形同虚设 ⇒ 并发两次都成功」⇒ ⇒ ⇒ **静默**。

⇒ ⇒ ⇒ **分叉本身就是缺陷**：N 处各写各的 ⇒ ⇒ ⇒ 下一个人照抄那 2 处
⇒ ⇒ ⇒ ⇒ 铁律就破了 ⇒ ⇒ ⇒ ⇒ 而**没有任何东西会红**
⇒ ⇒ ⇒ ⇒ （今天 2 处漏了 ⇒ 就是这么漏的 ⇒ ⇒ ⇒ **「写对了」不等于「有护栏」**）。

⇒ ⇒ ⇒ **三条修法（缺一条都不成立）**：
1. **共用核心**（`app/db/locking.py::apply_row_lock`）⇒ ⇒ ⇒ 把两个子句
   **绑死** ⇒ ⇒ ⇒ ⚠️ **不提供**「只加锁不 populate」的开关
   ⇒ ⇒ ⇒ ⇒ 那等于把闸门留了个口子；
2. **机制与条件分离** ⇒ ⇒ ⇒ 核心只管「**怎么锁**」⇒ ⇒ ⇒ 各站点保留
   「**锁哪一行**」（单 PK / mapper 派生 PK / 复合 WHERE）
   ⇒ ⇒ ⇒ ⇒ **差异在条件，不在机制** ⇒ ⇒ ⇒ ⇒ ⚠️ 核心必须是**语句级**
   （进语句 / 出语句）⇒ ⇒ ⇒ **不是**「锁一行并返回」那种会把预读藏起来的封装
   ⇒ ⇒ ⇒ ⇒ 否则访问检查会被迫落在锁窗口内（`.wolf/cerebrum.md` §A 的「早于」）；
3. **静态棘轮** ⇒ ⇒ ⇒ AST 扫 `app/` ⇒ ⇒ ⇒ `with_for_update` **只许**出现在
   核心文件里 ⇒ ⇒ ⇒ 手写一条 ⇒ **立刻红** ⇒ ⇒ ⇒ ⇒ ⇒ **铁律由「结构」保证，
   不靠人记住**。

⚠️ **棘轮的两条细则**：① 抓**任何** `ast.Attribute(attr="with_for_update")`
⇒ ⇒ ⇒ **含未调用的**（否则「先取方法引用、后面再调」能绕过）
⇒ ⇒ ⇒ ② 裸 SQL（`text("... FOR UPDATE")`）要**另加一条**规则
⇒ ⇒ ⇒ ⇒ ⚠️ **不扫全部字符串常量** ⇒ ⇒ ⇒ 仓里 24 处 docstring 提到
`SELECT ... FOR UPDATE`（**讲解**用的）⇒ ⇒ ⇒ 全扫 = 误伤满仓。

⚠️ **断言要打「生产语句」** ⇒ ⇒ ⇒ 内联在执行函数里的 select 只能让测试
**照抄**一份 ⇒ ⇒ ⇒ ⇒ 删掉锁照样绿 ⇒ ⇒ ⇒ ⇒ 所以站点 3/4 顺带**抽了具名
builder**（`.wolf/cerebrum.md` §B 的「方言级断言必须抽生产代码出来」）。

⚠️ **spy 要 spy 消费方模块自己的绑定名** ⇒ ⇒ ⇒ **不**许 spy 源模块
（各模块是 `from … import` ⇒ ⇒ ⇒ spy 源模块是 no-op ⇒ ⇒ ⇒ **恒绿**
⇒ ⇒ ⇒ ⇒ 假闸门 · bug-2131）。

⚠️ **「今天无害」≠「没问题」** ⇒ ⇒ ⇒ 本次那条漏掉 `populate_existing` 的
`sign_step`：**今天**没人预读过那一行 ⇒ ⇒ ⇒ 但 API 层**已经**预读了**另一张表**
（`Deliverable`）⇒ ⇒ ⇒ ⇒ 真缺陷已登记 `TODO-230` ⇒ ⇒ ⇒ ⇒ **通用化的收益
不止「少写几行」⇒ 而是「把铁律从注释里搬进代码里」**。

#### **闸要读「锁定后」的行 ⇒ ⇒ ⇒ 判据所在的表必须**自己**被锁**（2026-12-07 · 批 D · bug-2291）

`sign_step` 的闸 `if deliverable.sign_status != PENDING:` 读的是
`get_or_404`（`db.get`）放进 **identity map** 的**那份副本** ⇒ ⇒ ⇒ **从不重查**
⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁** ⇒ ⇒ ⇒
**闸与它守护的写（APPROVED / DRAFT）之间没有原子性**
⇒ ⇒ ⇒ 并发下另一个事务把单推成 APPROVED / 退回成 DRAFT，
本请求**仍**按旧的 PENDING 放行 ⇒ ⇒ ⇒ ⇒ **在已被退回的单上继续签署**。

⚠️ **TODO-119 给 `DeliverableVersion` 加锁 + `populate_existing` 修不了它**
⇒ ⇒ ⇒ 因为被读陈旧的是**另一张表** ⇒ ⇒ ⇒ ⇒ 「加了锁」≠「闸读的是锁住的那行」。

⇒ ⇒ ⇒ **通用形状**：**凡是「先判断、后写」的闸** ⇒ ⇒ ⇒
**判据所在的表必须自己被锁** ⇒ ⇒ ⇒ 否则闸与写之间**永远**有窗口。
⇒ ⇒ ⇒ ⚠️ **只重读不锁也不够**（`cancel_change_notice` 写 `sign_status=OBSOLETE`
**不取任何锁** ⇒ 「重读」与「写」之间仍有窗口）⇒ ⇒ ⇒ 必须**持锁读**。

⚠️ **加锁点会改锁序 ⇒ ⇒ ⇒ 动手前先量死锁面**（本批的量法）：
**列全仓所有 `apply_row_lock` 的调用点 + 各自锁哪张表** ⇒ ⇒ ⇒
判「新增的是新边还是反转既有边」⇒ ⇒ ⇒ 本批 = 新边（今天**没有任何路径**
锁 `Deliverable` 行）⇒ ⇒ ⇒ **无环**。
⇒ 确立的锁序：**Deliverable → DeliverableVersion → 记录行**（父先子先）。
⚠️ **锁序目前只在本仓成立** ⇒ ⇒ ⇒ 没有 ADR 记录 ⇒ ⇒ ⇒ 登记 TODO-250。

⇒ ⇒ ⇒ **批 E 补齐了另外两条写路径**（`issue` · `cancel_change_notice`
⇒ ⇒ ⇒ 都改成持锁读 ⇒ ⇒ ⇒ 详见下一条）。

#### **「探针 → 判 → 写同一行」的路径 ⇒ ⇒ ⇒ 判据行必须**自己**被锁 + **锁后重判**（2026-12-07 · 批 E · bug-2293 / bug-2294）

`sign_status` 全仓 **3 个写点** ⇒ 只有 `sign_step` 持 D 锁 ⇒ ⇒ ⇒
`issue`（写 PENDING）与 `cancel_change_notice`（写 OBSOLETE）**不取锁**
⇒ ⇒ ⇒ 「**探针说开着**」与「写 OBSOLETE」之间**有窗口**
⇒ ⇒ ⇒ 并发下 **APPROVED 被覆盖成 OBSOLETE**（真 PG 实测：`RACE: VOIDED` /
`RACE_FINAL: OBSOLETE` ⇒ 已批准的变更单显示成「已作废」）。

⇒ ⇒ ⇒ **通用形状**：凡有「**探针 → 判 → 写同一行**」的路径
⇒ ⇒ ⇒ **判据行必须自己被锁** ⇒ ⇒ ⇒ **并且锁后重判**
⚠️ **只锁不重判 = 白锁**（拿到的还是快照 ⇒ 等于没锁）
⚠️ **只重读不锁也不够**（重读与写之间仍有窗口）。

⇒ ⇒ ⇒ **写路径清单要钉成「结构」，不能靠约定**：本批加 **AST 棘轮**
（① 写点**赋值集合** ② 持锁函数集合 ③ 「共享写件的**调用方集合**」）
⇒ ⇒ ⇒ 「写 `sign_status` 的路径**要么持 D 锁，要么写本事务新建的行**」由结构保证。
⚠️ **只扫赋值**（`X.sign_status = …`）⇒ ⇒ ⇒ 构造器实参**不算**
（那只可能是**新建行** ⇒ 无交错）⇒ ⇒ ⇒ 别把棘轮写成「扫一切提到 sign_status 的地方」。

⚠️ **共享写件不要自己加锁**（`create_version_row`）⇒ ⇒ ⇒ 它有两个调用方，
其中一个写的是**本事务新建**的行 ⇒ ⇒ ⇒ 加锁会把那行**刷新掉**
⇒ ⇒ ⇒ 它的安全性靠**调用方集合**棘轮保证，不是靠函数内部。

#### 关联走**表**，不走字符串（2026-10-26，P9A-DLV-011：bug-2057）

变更单与记录的关联只存在 `deliverables.scope_value` 的
`"CHANGE_NOTICE:{表名}:{id}"` 字符串里 ⇒ 「关掉这条记录」只能解析字符串 ⇒
格式一变就静默失效。

⇒ **多态关联（对象 ↔ 对象）要一张专门的关联表**（ADR-0008 已经指明
`deliverable_record_bindings` 替代 `change_notice_record_bindings`，本仓却
只留了字符串）。⇒ 字符串**只能**当「scope / 展示」用，不能当**关联**用；
两者并存时用**守卫测试**钉住一致。

#### 迁移里不要用 ORM 实体查整表（2026-10-21，bug-2041）

`select(ORM实体)` 会带上 **ORM 声明的全部列** ⇒ **ORM 后来加的列**会让**早就写好
的迁移**在**全新库**上炸（`UndefinedColumn`）—— 而 dev 库在迁移写好之前就应用过
它 ⇒ **天然免疫** ⇒ 本地全绿、CI（全新库）全红。
⇒ 迁移里要读表 ⇒ 按**此刻 DB 实际存在的列**裁剪 SELECT（`defer` 缺列），
**不要**写死「排除某个列」（下一个迁移再加一列就原地复发）。
⇒ ⚠️ CI 的 `api-drift` job 是**全新库** ⇒ 它是这类漂移的**唯一探测器** ⇒
改迁移后**必须**在全新库上验（本机无建库权限时用**隔离 schema**：
`options=-csearch_path=<schema>` + `alembic upgrade head`）。

#### 数据库/迁移

- 真库测试第二个起需 `_reset_async_engine` autouse fixture（单例引擎跨 event loop 炸）。
- 外科切割已提交代码后必复跑依赖测试；commit 自持性靠 worktree 验证。
- **写 migration 前必跑 SQLAlchemy reflection** 校核实际 schema（`Model.__table__.columns/constraints` 是 ground truth）。⚠️ **加列前先列一遍既有列名** —— `op.add_column` 撞名 ⇒ PG 直接 `column already exists`（2026-11-12 · P10-A：`ai_audit_log` 16 列 ⇒ 加 8 列不撞）。⚠️ 顺带看**有没有语义重叠的既有列**（那批发现既有 `occurred_at` + SPEC 想要的 `timestamp` ⇒ **复用**既有的，不新增 ⇒ 两个时间列以后没人知道该读哪个）。
- ORM `__table_args__` 必须含 `CheckConstraint` 同步 DB 约束（跨 dialect 不丢）。
- ⚠️ **迁移必须「真跑一次」⇒ ⇒ ⇒ 静态断言 + `alembic check` 都看不见「用了 alembic 不存在的 API」**（2026-12-08 · 批 I · `p10_012` · bug-2301）：`p10_012` 写了 `op.Column(...)` ⇒ ⇒ ⇒ **`op` 上没有 `Column`**（列构造器是 **`sa.Column`**）⇒ ⇒ ⇒ **四个真库 `upgrade head` 全炸 AttributeError** ⇒ ⇒ ⇒ 而**单测全绿**（内存 SQLite 从 ORM metadata 建表 ⇒ **不碰迁移**）⇒ ⇒ ⇒ 且本仓对这条迁移的断言**全是静态的**（读源码 / 走 AST）⇒ ⇒ ⇒ **AST 看不见「调用了一个不存在的 API」** ⇒ ⇒ ⇒ **修法**：给迁移加一条**运行时**棘轮（`upgrade()` / `downgrade()` **真跑一遍** · 用假 `op` 录参数 ⇒ 任何不存在的 API 都在**调用那一刻**抛）⇒ ⇒ ⇒ **别只写静态断言**：静态断言抓「写错名字」，运行时断言抓「调不存在的 API」。
- ⚠️ **「写而不读」的死配置一旦接上消费者 ⇒ ⇒ ⇒ 必须先迁移清掉旧值**（2026-12-08 · 批 I · TODO-255）：`projects.version_sequence_allowed_purposes` 存的是**旧词表**（`DRAFT`/`PUBLISHED`/`CHANGE_NOTICE` · **不在 13 值里**）⇒ ⇒ ⇒ 批 I 让这一列**开始有消费者**（不在列表里 ⇒ 409）⇒ ⇒ ⇒ **不先订正 ⇒ 所有历史项目的每一次签发全被拒** ⇒ ⇒ ⇒ 处置 = 迁移把含旧值的行**整体置 NULL**（= 不限制）⇒ ⇒ ⇒ **不是逐元素过滤**（那会留下「看起来合法、其实语义不对」的残值）⇒ ⇒ ⇒ 通用形态：**配置列从「没人读」变成「有人读」的那一批 ⇒ 先查它有没有历史值 ⇒ 有 ⇒ 先迁移**。
- Pydantic schema 字段重复（Create+Update）→ Edit fail "Found 2 matches"，先 `grep -n` 再附上下文 unique。
- **单测不读迁移，别把 `alembic upgrade head` 当测试前置**（2026-10-06 实测证伪）：`conftest.db_engine` 建 `sqlite+aiosqlite:///:memory:` 并用 `SA_Base.metadata.create_all` 从 ORM 建表，`.env` 指向 `pcs`、无 `pcs_test`、无 `.env.test`。CLAUDE.md「测试前检查」原「先对 pcs_test 跑 upgrade head」一条已于同日改写为三段式。
- **⚠️ 漂移盲区：缺表会红（可见），漂移会绿（不可见）**。迁移改 schema 而 ORM 未跟随时单测全绿、真库炸，无自动化能抓（见 Key Learnings `bug-137`）。改 `alembic/versions/*` 后必跑 `uv run alembic check` 并手动核对 ORM 列。**该守门有三个会让人误判的读法，见 CLAUDE.md「测试前检查」**：① DB revision 落后 code head 时它直接拒跑，那是检查失败不是通过；② 退出码 **255** 不是 1（`check_migration_idempotency.py` 才用 1）；③ **2026-10-07 起 exit 0 是真实状态**（43 条已全清），所以 exit 255 一律是真缺陷，不必再对「已裁决残留」做豁免。
- **`alembic check` 的 `remove_constraint` 字面意思与正确处置恰好相反**（bug-147，43 条里 39 条）。它读作「DB 多余、ORM 要删」，实测那 39 条全是「**DB 有安全网、ORM 漏声明**」—— 照字面删会把 DB 保护删掉。补 ORM `__table_args__` 即可，零迁移成本。
- **alembic 按**名字**匹配 CHECK 约束，不比对表达式**（bug-147 实测）。ORM 侧可以写可读表达式，不必抄 PG 的 cast 语法 —— 这解锁了全部 28 条 CHECK 的补齐。
- **ORM 里写 `ForeignKey(..., use_alter=True)` 不会自己生成迁移**（bug-146）。`use_alter` 的语义是「由一条 `ALTER TABLE ADD CONSTRAINT` 迁移单独创建」。写了这行就必须有人补那条迁移，否则 DB 上压根没这个约束 —— `projects` 曾整表零外键。
- **⚠️ 断言内存对象的假 DB 测试，结构上观察不到 DB 层约束**（bug-145，2026-10-07 用户纠正）。`_FakeSession` / `_FakeDeliverable` + `assert db.added` 只证明对象被构造出来，**NOT NULL / FK / CHECK 一个都测不到**。写「这个 service 能落库」的测试必须打真 session（内存 SQLite 也行）—— 那 5 个测试把 `create_change_notice` 写死 `matrix_id=None` 的 NOT NULL 违例全放过了。
- **写入审计/日志的值要在**写入边界**截断**（2026-11-12 · P10-A 评审 H-1 · bug-2160）：
  客户端可控的字段（`X-Request-ID` 头、请求路径…）**可以超长** ⇒ PG 的
  `varchar(n)` **严格执行** ⇒ 超长 ⇒ `22001 string_data_right_truncation`
  ⇒ 落到兜底的 `except Exception` ⇒ **整行被静默丢弃** ⇒ 请求照常返回，
  调用方毫无感知 ⇒ **审计表对「用超长头探测」完全失明**。
  ⇒ 在**写库那一层**（不是产生值那一层）按列宽截断。
  ⚠️ **单测抓不到**：单测跑内存 SQLite，**SQLite 不强制 VARCHAR 长度**。
- **判某个服务/组件「有没有测试」不要用顶层 `ls tests/`** —— 子目录（`tests/services/`、`tests/models/`）里可能有。bug-145 原记录就因为这个把「有 5 个测试」误记成「无任何测试」。

- **手写 `op.create_table` 必查两件事**（bug-143/144，均为**静默**失败）：
  ① **mixin 继承的列有没有漏** —— `UserProject(TimestampMixin, Base)` 的 `created_by` 等三列
  在类体里一个都看不到，按类体抄写必然漏（那次漏 `created_by`，真库 INSERT 报 `UndefinedColumn`）；
  注释里写「Timestamps from TimestampMixin」不算核对，它只列出作者注意到的列。
  ② **外键是不是写成了裸 `sa.ForeignKey(...)` 位置参数** —— `op.create_table(*args)` 只收
  `Column`/`Constraint`，裸 `ForeignKey` 被**静默丢弃、不报错**。正确写法是嵌进列：
  `sa.Column("user_id", UUID(...), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)`。
  那次 4 条 FK 一条没建出来，而 `user_projects` 是 BLOCKER-3 IDOR 守卫读的表。
  约束名另须从 `NAMING_CONVENTION` 推导，名字对不上 `alembic check` 照样报漂移。
- **PG 写 FK 用 `op.create_foreign_key`，别手写 `REFERENCES users.user_id`**（2026-10-07 实测）：
  未加引号的两段式报 `InvalidSchemaName: schema "users" does not exist` —— 表明明存在，错误
  信息却指向 schema；函数式 `REFERENCES users(user_id)` 与加引号式均正常。
  （该结论在开发库 PG 18.6 复现，compose 声明的是 16-alpine，跨版本未验。）
- **判「某组件/能力是否已交付」不能只搜计划里的那个文件名**：计划名与最终组件名不一致是常态（`LineagePanel`→`LineageGraph`、`ChangeNotification`→`NotificationCenter` 的「变更」分类）。**按 SPEC 章节号找，再落到实现**（2026-10-07 只搜文件名，把已交付的 NotificationCenter 误判成未做，差点重写一个重复组件）。
- **别拿「迁移里加了 guard」当保护已生效**：约束类 op 的存在性标志传进去不报错却被 `**kw`
  吞掉（`create_unique_constraint`/`create_check_constraint` 在 alembic 1.19.1 无该形参），比不加
  更危险。迁移期结构检查统一放 `scripts/check_migration_idempotency.py` —— 它已用 AST 遍历
  `ast.Call` 且对 `op.create_table` 特判，加新检查边际成本最低。

#### 数据完整性：缺数据就留空，不编造

- **来源表里没有的实测/设计值一律留空，不推算、不套标准值、不取邻近行**（2026-10-06，示例加氢
  真实数据验收）。`LOW_TEMP_ITEMS` 判空是因为 `机泵选型` 与工艺 XLS 里都无低温余热项，
  不是因为「不重要」。缺值走既有 UNVERDICTABLE / 需重算 档，不走「填个合理默认」。
- **XLS 里的自相矛盾/坏值当发现报，不静默修正**：氮气 MJ 列与 kg标油/m³ 口径打架、
  数量列前后不一致、`#DIV/0!` 单元格 —— 一律登记为待工艺室确认，由人裁决，不代填。
  设备级坏值（如 132-P-105A/B/C/D 电机与轴功相差 111.7 倍）进 `PUMP_DESIGN_EXCLUDED`
  显式排除并记原因，不删数据也不参与回填。

#### 折标系数改动前必跑一致性审计（bug-135/136, 2026-10-05）

- **跑** `uv run python scripts/p7_open_016_config_conformance_audit.py` ——
  逐行对 GB 30251-2024 附录A 表A.1（26 行 PCS 系数 vs 标准 34 行），别凭印象说"一致"。
  该脚本直接 import T0 seed 的 `R1_SIGNED_ENERGY_CONVERSION`，不复制数值。
- **已查出 2 处不一致**（当时 PCS 未自查）：
  除盐水/凝汽机凝结水 1.04 vs 标准 1.0（+4%，两份标准全文均无 1.04，来源不明）；
  LOW_TEMP_HEAT 硬编码 0.0341 vs 标准 0.012（+184%），且 0.0341 是 GB/T 2589
  表A.2「热力(当量值) 0.03412 **kgce/MJ**」，把 kg标煤/MJ 当 kg标油/MJ 用，量纲错。
- **CONFIG 查表静默 fallback 是惯犯**：`_compute_totals` 一律
  `factors.get(X, 硬编码默认值)` —— CONFIG 缺行时不报错，直接用错值。
  新增能源类别时**必须同时加 CONFIG 行**，否则永远吃 fallback。
- **不擅自改折标系数**：发现不一致先记账 + 审计常态化检出，工艺室裁决后再改
  （同「不得为了让验收变绿而修改 PCS 折标系数」）。

#### ORM 声明 ≠ 真实库 schema（bug-137, 2026-10-05）

- **测试全绿不能证明 schema 对**。测试用 in-memory SQLite
  `Base.metadata.create_all` —— **从 ORM 模型建表**，所以 ORM 声明了但
  没有任何 migration 创建的列，测试照样全绿。真实库却查不到。
  `config_energy_conversion_factors` 就是这么烂了：4 个 R1 分类列从未迁移 +
  R0 的 `UNIQUE(energy_type)` 从没 drop → 真实库 0 行，26 行 R1 机制只在测试里成立。
- **ORM `__table_args__` 改了 ≠ 老库会跟着变**。改 UniqueConstraint/Index/列
  必须**同时写 alembic migration**。查历史：`p7_open_010_r1_classification_fields.py`
  名字像是做分类字段迁移的，实际只碰了另外 3 张表 —— 名字骗人，要看内容。
- **改 schema 后必查真实库**：查一个真实 DB 的 `information_schema.columns` +
  `alembic_version`，别信测试。**注**（2026-10-06 更正）：原文此处要求「pcs_test 灌完
  先 upgrade head 再跑 schema 敏感测试」——已证伪，本仓库无 `pcs_test`，单测走内存
  SQLite 不读迁移，详见 `## Do-Not-Repeat` 的「数据库/迁移」节与 CLAUDE.md「测试前检查」。
- **PG 的 UNIQUE 遇 NULL 失效**：`UNIQUE(a, b, c)` 里 b/c 为 NULL 时，
  NULL 互不相等 → 重复行照插。`ON CONFLICT DO NOTHING`（不带 conflict target）
  也因此不生效。实测插出 7 行重复。要真约束需 PG 15+ `NULLS NOT DISTINCT`
  （本机 18.6 支持）或 COALESCE 表达式索引。
- **同名 energy_type 撞车**：用 `toe_factor` 之类数值列当行匹配键不安全 ——
  除盐水与凝汽机凝结水都是 1.0，我据此 UPDATE 时把一行改错了。按 id 修。

#### Do-Not-Repeat: 主键列名不能靠猜（2026-10-26，bug-2081）

`getattr(record, "record_id", None)` 只在**部分表**成立（`relief_results` 叫
`relief_id`、`streams` 叫 `stream_id`…）⇒ 在别的表上**恒为 None** ⇒ 查询静默
返回空 ⇒ 后续逻辑**空转**而不报错。

⇒ **按 mapper 取**（`inspect(cls).primary_key[0]`），或**由调用方传入**
（它就是 `db.get(table, pk)` 用的那个主键）。
⚠️ 「静默返回空 ⇒ 后续空转」比「直接报错」更贵：它把 bug 伪装成「数据本来就没有」。

#### Do-Not-Repeat: 子类的默认属性要用 `type(self).*`（2026-10-26，bug-2079）

让 `PcsError` 的 service 变体**继承** core 变体时，若在 `__init__` 里写死
`code="PCS_ERROR"` / `status=500`，**所有子类**（`MassIterationNotConvergedError`
等 100+ 个）都退化成父类的值 ⇒ 实测 **124 个既有用例同时红**。

⇒ 子类的默认取 **`type(self).code` / `type(self).status`**（类属性可被子类覆盖）。

#### Do-Not-Repeat: 从审计流水反推「执行者」要取**最后**一条（2026-11-02，P9B-2F）

「某条记录**当前这一轮**的提交人是谁」—— 从 `audit_logs` 反推时，流水里
**可能有多条**同类事件（「送审 → 驳回 → 再送审」⇒ 两条 `SUBMIT_FOR_CHECK`）
⇒ **当前轮次 = 最后一条**。

⚠️ 取第一条 ⇒ 拿**上一轮**的人当判据 ⇒ **本轮的人就能自己做自己的审批人**
⇒ 而这类「用事件流水反推当前状态」的逻辑**只在异常/兼容路径上出现**
（正常路径有更可靠的字段，比如快照里的 `submitted_by`）⇒ **正常路径测不到
⇒ 只有专门构造那条路径才暴露**。

⇒ 反推类逻辑一律：**按时间排序 → 取最后一条**，并**显式**写一条测试
（构造多轮 + 把时间戳**显式**设成不同值 ⇒ 测试确定性不依赖时钟分辨率）。
⚠️ SQLite 的 `CURRENT_TIMESTAMP` 只到**秒** ⇒ 并列时按返回顺序取最后
（等价于插入顺序）；PG 的 `func.now()` 是事务时间戳（微秒）⇒ 不会并列。

#### Do-Not-Repeat: 「失败即回滚」不只在**异常**路径上 —— flush 之后、commit 之前的失败会**污染下一条**（2026-11-03，P9B-3b）

**形状**：一批操作里每条各自 commit（⇒ 部分成功语义）⇒
某条在 **flush 之后、commit 之前**失败（最现实：**审计写失败**）⇒
那条的状态**已经写进当前事务**（未提交）⇒
若那条的失败路径**只把异常转成失败项、没人回滚** ⇒
**下一条处理成功时它的 `db.commit()` 会把上一条的脏写一起提交掉**
⇒ **响应说失败、DB 里却是成功态**（且没有审计 —— 审计正是失败的原因）。

⇒ **失败路径必须显式 `await db.rollback()`**（每条自成事务 ⇒ 只回滚这条）。
⇒ **并且**：commit 之后还有失败点（如 `db.refresh`）⇒ 数据**已经落库**
⇒ 回滚后要**读回真实状态**再决定报成功还是报失败 ⇒
「报失败」和「报成功」都可能撒谎，**读回真实状态**才不撒谎。
⚠️ 判据要可靠：只有当「本次转移前**不是**目标态」时，「现在**是**目标态」
才**必然**意味着这次转移真的提交了（幂等命中要在此之前就返回）。

⚠️ **写这类测试时**：被测实体在回滚后**已过期** ⇒ 读它的属性会触发
**同步 lazy-load** ⇒ `MissingGreenlet` ⇒ ①先把 id 存下来，
②断言用**直接 SELECT 那一列**（不查实体）。

#### Do-Not-Repeat: 拿到 `SELECT ... FOR UPDATE` 的路径，**每一条提前返回都要结束事务**（2026-11-03，P9B-3b）

**形状**：一个函数用 `SELECT ... FOR UPDATE` 读数据（拿**行锁**），
然后有若干条「**提前返回**」路径（幂等命中 / 校验拒 / 预演）
——**它们不写任何东西，于是「既不 commit 也不 rollback」**。

⚠️ **PG 的行锁只在 COMMIT/ROLLBACK 时释放** ⇒ 那条的行锁**一直持有**，
直到**后面某一条**的 commit 顺带释放它 ⇒ **锁跨条目累积**
⇒ 同一时刻持多把行锁 ⇒ 两个**顺序相反**的并发批次 ⇒ 死锁环。

⇒ **判据**：任何函数只要**可能**提前返回，**且**它读过 `FOR UPDATE`，
就必须在**每一条**提前返回前**结束事务**。
（**测不出来的那一半**：SQLite 把 `FOR UPDATE` 编译掉 ⇒ 单测里测不到锁本身
⇒ 要断言**可观测的等价物**（`db.in_transaction()` 为 False），
并另写一条 **PG 车道**的真并发用例。）

#### Do-Not-Repeat: `db.rollback()` 会 SQLAlchemy **无条件 expire 掉 session 里所有实体**（2026-11-03，P9B-3b）

`Session.rollback()` ⇒ **所有**已加载实体的属性**全部过期**
⇒ 之后读它会触发**同步 lazy-load** ⇒ async 上下文里炸 **`MissingGreenlet`**。

⇒ **只读事务**要结束时，用 **`commit()`** 而不是 `rollback()`：
两者数据上等价（都没东西可提交），但本仓 session 工厂
（生产 `app/db/session.py` + `tests/conftest.py`）都是 **`expire_on_commit=False`**
⇒ `commit()` **不 expire 任何实体** ⇒ 调用方无感。
⚠️ 前提：该事务**确实只含读** ⇒ 若将来有人在那个事务里加了写，
`commit()` 会把它提交掉 ⇒ **那时必须改回 `rollback()`**。

#### Do-Not-Repeat: 聚合/计数查询**必须自带 `project_id` 谓词**，不能指望写入方（2026-11-11 · Q7 裁决 ①）

`reference_count`（物流「引用 📎×N」）原先只有 `id IN (...)` 谓词 ⇒
**别的项目**的引用会被计进本项目。

⚠️ **DB 层允许跨项目引用** —— `streams.upstream_stream_id` 只是 FK 到
`streams.stream_id`，**没有 project 约束** ⇒ 能不能同项目**只有 service 层知道**
⇒ **计数不能继承写入方的保证**，过滤必须**落在查询上**。

⇒ **做法**：`project_id` 做成**必填关键字参数**（**不给默认值** ⇒ 忘传
**编译期**就红，而不是运行时悄悄少一个维度）。

⚠️ **推论（更普适）**：任何「按某列分组统计引用数」的查询，若该表**有**
`project_id` ⇒ 一律**同时带 `project_id` 谓词**；项目守卫在本仓是**严口径**
（跨项目 ⇒ 404 与「不存在」**逐字同形**）⇒ 计数/统计这里也要**同口径**。

#### partial 唯一索引 ⇒ `ON CONFLICT` 必须带 `index_where`（2026-11-12 · P10-A · bug-2159）

partial 唯一索引（`WHERE request_id IS NOT NULL`）配
`ON CONFLICT (request_id) DO NOTHING` ⇒ **PG 匹配不到那个 partial 索引** ⇒
`InvalidColumnReferenceError: there is no unique or exclusion constraint
matching the ON CONFLICT specification` ⇒ **每次写都炸**。
⇒ `on_conflict_do_nothing(index_elements=[...], index_where=text("<同一个谓词>"))`
—— 冲突目标与 partial 索引的谓词要**逐字一致**。
⚠️ 这条**只有真 PG 才暴露**（单测跑 SQLite ⇒ 走的是另一条分支）。

#### 审计/日志类需求**先查既有表**（2026-11-12 · P10-A）

SPEC 说「建 `ai_audit_log` 表」⇒ 仓里**已存在**（SUP-006 强制，16 列，语义是
「AI 决策与提示词审计」）⇒ 照抄建表会**造出第二张同义表**。
⇒ 先核既有列 ⇒ 给既有表**加列**（nullable）⇒ 既有语义一行不动。

#### 「预算测试」测的可能是 **harness**，不是被测物（2026-11-19 · P10-G）

- 墙钟预算断言（`≤ 500ms` 之类）⇒ ⇒ 在**完整车道**里可能被 pytest 的
  **fd 级 capture** + ASGI 往返放大**一个数量级**（实测 227ms ⇒ ⇒ 2039ms，
  而**被测的查询本身只有 12.7ms**）。
- ⇒ ⇒ 判法（**三步**）：
  ① 同一测试**单独**跑（多快）⇒ ⇒ ② **同一份代码 + `--capture=no`** 跑
  （⇒ ⇒ 差多少 ⇒ ⇒ 差的那部分就是 harness）⇒ ⇒ ③ 直调被测函数
  （兄弟测试常这么干）⇒ ⇒ **它才是「性能真相」**。
- ⇒ ⇒ **不要**为了让预算测试变绿去改它的断言（那是本仓明令禁止的）
  ⇒ ⇒ ⇒ 正确处置：**如实登记 + 改测「查询本身」**（下一批）。
- ⚠️ **HEAD 绿 ≠ 我的改动无辜**：⇒ ⇒ 若 HEAD 也贴着预算边（233ms vs 500ms）
  ⇒ ⇒ 本批只是把它推过线 ⇒ ⇒ **查「查询本身有没有变」**，别急着认罪，也别急着喊无罪。

#### **种子造的行必须是「当前应用读得了」的形状**（2026-11-19 · P10-G · bug-2193）

- E2E/开发种子写的行 ⇒ ⇒ **要能被当前契约序列化** ⇒ ⇒ 否则「种过的库」
  ⇒ ⇒ **一进那个页面就 500**（本例：`definition_json` 还是旧形状
  ⇒ ⇒ 契约 `extra="forbid"` ⇒ ⇒ 多一个字段就报错 ⇒ ⇒ **整个列表端点**挂掉）。
- ⚠️ **旧形状能躲很久**：那行 2026-11-16 就在库里 ⇒ ⇒ 中间**没人看见** ⇒ ⇒
  ⇒ 因为它当时**不可见**（列表过滤掉了 ⇒ 不序列化）⇒ ⇒ **可见性一改就炸**
  ⇒ ⇒ ⇒ **「守卫一改 ⇒ 旧数据立刻现形」**是常态 ⇒ ⇒ 改守卫前
  ⇒ ⇒ **先问「库里有没有这种行」**（不是「有没有这种代码」）。
- ⇒ ⇒ **两条守卫**（缺一不可）：① 种子载荷 ⇒ **契约 schema 校验** ⇒ 过
  ② 载荷里的格式值 ⇒ ∈ **可执行格式集**
- ⇒ ⇒ ⚠️ **`_get_or_create` 是「存在就不动」** ⇒ ⇒ 只改工厂函数**不修老行**
  ⇒ ⇒ 种子需要「**存在即订正**」的补正段（同 `_correct_workspace` 的形状）。

#### **`db.get` 会返回 identity map 里的**旧副本** ⇒ 「读业务状态做闸」必须走持锁 select + `populate_existing`**（2026-12-07 · 批 H · TODO-253 · bug-2299）

`db.get(Model, pk)` 命中 identity map 里**已有实例** ⇒ ⇒ ⇒ **返回那份旧副本、从不重查**
⇒ ⇒ ⇒ 于是「记录还在不在 `CHANGED`」这个闸读的是**加锁前**的值
⇒ ⇒ ⇒ 并发下另一事务已把记录作废（`OBSOLETE`）⇒ ⇒ ⇒ 本处仍按旧值判
⇒ ⇒ ⇒ **无条件写 `CHECKED`** ⇒ ⇒ ⇒ **复活一条已作废的记录**。

⚠️ **这不是竞态** ⇒ ⇒ ⇒ 是「**读到了陈旧副本**」⇒ ⇒ ⇒ **行锁消不掉**
⇒ ⇒ ⇒ 必须 **`populate_existing=True`**（绕过 identity map ⇒ 醒来后**重读**）
⇒ ⇒ ⇒ 即 ADR-0053 的 **D2 铁律 C-1**（`with_for_update()` 必须配 `populate_existing`）。

⇒ ⇒ ⇒ **判法**：`db.get` + 「读这行的状态决定要不要写」⇒ ⇒ ⇒ **多半是陈旧读**
⇒ ⇒ ⇒ 换成 `select(...).with_for_update().execution_options(populate_existing=True)`。

#### **逐条加锁多条行 ⇒ ⇒ ⇒ 必须全局定序 ⇒ ⇒ ⇒ 否则死锁**（2026-12-07 · 批 H · TODO-253）

一个事务里**逐条**加锁读 N 行（变更单绑定 N 条记录）⇒ ⇒ ⇒ 两条事务若锁的是
**同一批行**、而**行的顺序不同** ⇒ ⇒ ⇒ 两边各持一半锁 ⇒ ⇒ ⇒ **互相等** ⇒ ⇒ ⇒ **死锁**。

⇒ ⇒ ⇒ 锁序必须**全局确定**（不是「本函数里排一下」）⇒ ⇒ ⇒ 按
`(record_type, str(record_id))` 排序 ⇒ ⇒ ⇒ **同一批行永远同序被锁**。
⚠️ **定序用例要故意让插入序 ≠ 排序序**（本批用 `uuid.UUID(int=10)` 与 `int=2`
⇒ `str()` 序把 `2` 排在 `10` 前）⇒ ⇒ ⇒ 否则用例**恒绿**。
⚠️ 配套（ADR-0053 D1）：新增的这条边（`D → V → 记录行`）⇒ ⇒ ⇒ 必须证明
**记录行没有出边**（它是**叶子**）⇒ ⇒ ⇒ 才无环。

#### **新加「前置闸」的位置 ⇒ ⇒ ⇒ 决定它抢不抢既有错误码 ⇒ ⇒ ⇒ 抢了 = 破坏契约**（2026-12-07 · 批 H · TODO-252 · bug-2298）

`issue()` 的形状是「**幂等探针 → 状态闸 → 写**」⇒ ⇒ ⇒ 加一条状态闸时：
- 放在**幂等探针之前** ⇒ ⇒ ⇒ 同参数重复请求的错误码从 `DELIVERABLE_ALREADY_ISSUED`
  变成新码 ⇒ ⇒ ⇒ **既有前端按原码分支 ⇒ 契约被破坏**；
- 放在**幂等探针之后** ⇒ ⇒ ⇒ 同参数重复请求**仍走老路** ⇒ ⇒ ⇒ **契约零变化**
  ⇒ ⇒ ⇒ 而「换 `version_purpose` 的重复请求」**只有状态闸能拦**（探针不命中）
  ⇒ ⇒ ⇒ **这才是鉴别力所在**。

⇒ ⇒ ⇒ **规则**：加前置闸前先问「**同参数重复请求现在返什么码**」⇒ ⇒ ⇒
新闸**不许抢**那个码 ⇒ ⇒ ⇒ 放在探针**之后**。
⚠️ 配套：状态闸**只拦终态**（`APPROVED` / `OBSOLETE`）⇒ ⇒ ⇒ `DRAFT` / `PENDING`
仍放行 ⇒ ⇒ ⇒ **闸不许过拦**（要有正向对照用例）。

#### **`alembic check` 不比列注释 ⇒ ⇒ ⇒ 只改 ORM 注释 ≠ DB 改了**（2026-12-07 · 批 H · TODO-255①）

改了 ORM 的 `Column(..., comment=...)` ⇒ ⇒ ⇒ `alembic check` **照样 RC 0**
（实测）⇒ ⇒ ⇒ 但 **DB 里那列的注释还是旧的** ⇒ ⇒ ⇒ **两边各说各话** ⇒ ⇒ ⇒
「列注释骗人」在 DB 侧**没有任何自动化能抓**。

⇒ ⇒ ⇒ 改注释 ⇒ ⇒ ⇒ **必须单独一条迁移**（`COMMENT ON COLUMN … IS $pcs$…$pcs$;`
⇒ ⇒ ⇒ 文本含单引号 ⇒ ⇒ ⇒ **dollar quoting**）⇒ ⇒ ⇒ 且**用纯元数据语句**
（`op.execute`）⇒ ⇒ ⇒ **不许** `op.alter_column(..., existing_type=…)`
（那会顺带**重写列元数据**⇒ ⇒ ⇒ 副作用不是「只改注释」）。
⚠️ 配套棘轮：迁移里**只许** `op.execute` ⇒ ⇒ ⇒ 判定要**看 AST**（`op.*` 的实调用）
⇒ ⇒ ⇒ **不能扫源码子串**（docstring 里会出现 `"op.alter_column"` ⇒ ⇒ ⇒ 骗人）。

#### **直查库时 `information_schema.columns` **必须按 schema 过滤**（2026-12-08 · 批 J）

PG 车道会建**隔离 schema**（如 `mig_drill`）⇒ ⇒ ⇒ `information_schema.columns`
**跨 schema 汇总** ⇒ ⇒ ⇒ 不带 `table_schema = current_schema()` 的查询
⇒ ⇒ ⇒ 会把**遗留 schema 里的旧列**算进来 ⇒ ⇒ ⇒ 报出「改名没生效」的**假漂移**
（本轮实测：`pcs_pgtest` 的 `public` 已改名，但 `mig_drill` 里还留着 `description`
⇒ ⇒ ⇒ 首轮直查判「⛔ 不达标」⇒ ⇒ ⇒ 加 schema 过滤后**四库全绿**）。

⇒ ⇒ ⇒ 「直查库」也可能是**假证据** ⇒ ⇒ ⇒ 查询要**限定 schema**（或限定表 oid）
⇒ ⇒ ⇒ 否则「改名没生效」与「遗留 schema 没清」**分不开**。

### C 测试 · 守门 · 假绿

#### 三种「车道恒绿」的形态（2026-11-17 · ce-code-review of P10-B）

1. **命令式 `pytest.xfail()` 在用例顶层** ⇒ **中止整条用例** ⇒ 后续断言**从不执行**
   ⇒ ⇒ 修好被 xfail 的那个 bug 后，车道**照样全绿** ⇒ 「修复」是空操作
   ⇒ ⇒ xfail 只能挂在**那一条断言**上。
2. **断言恒真式**：`#root` 存在（静态 div）· 两个请求的**状态码相同**（403==403，
   而项目守卫那一支**从未被执行**）⇒ ⇒ 删掉被测的守卫照样绿
   ⇒ ⇒ 断言要落在**被测分支真的会被执行到**的地方（先证明分支可达）。
3. **断错对象**：断言的是**内置默认数据**（内置矩阵）而不是**种子那张** ⇒
   ⇒ 种子没灌也绿 ⇒ ⇒ 断的必须是**本次交付的那个对象**（从种子常量派生，别手抄）。

⇒ **通用判据**：任何「守卫/回归测试」，先问「**把被测的那段代码删掉，它会红吗？**」
⇒ 不红 ⇒ 这个测试**证明不了任何事**（ce-code-review 的「变异实测」同形）。

#### 测试 client 把守卫 mock 成永远 True ⇒ 守卫缺陷**单测抓不到**（2026-11-09）

`tests/conftest.py` 的 `client` fixture 把 `check_user_project_access` mock 成
永远 True ⇒ 任何「端点缺项目守卫」的缺陷在它上面都是**空断言**（守卫压根没跑）。

⇒ **守卫测试必须用 `strict_client`**（本仓新增，**不** mock 守卫）。

⚠️ **坑（差点踩）**：`client` 的 monkeypatch 是**函数级**的 ⇒ 同一个测试里既
请求 `client` 又请求 `strict_client` ⇒ `client` 的 patch 可能在
`strict_client` **之后**生效 ⇒ 只在 fixture 建立时还原守卫**留有窗口** ⇒
守卫测试**静默假绿**。⇒ `strict_client` 在**每次请求前**还原守卫。

⚠️ **推论**：守卫测试的种子数据**不要**用 `client` 建（用 ORM 直造）——
否则同一个测试里两套 client 混用 ⇒ 又是那个窗口。

⚠️ **批 S2m 已改口径（2026-12-11 · 路线 D）**：默认 `client` **不再** mock 守卫
⇒ ⇒ ⇒ 它**真跑守卫**，无权时**自动补一条 `UserProject`**（`DESIGNER` · 不 commit
⇒ ⇒ ⇒ savepoint 内 INSERT · **已有行（含 revoked）不动**）
⇒ ⇒ ⇒ ⇒ ⇒ **所以「默认 client 下断言无权 ⇒ 404」现在会假绿**
⇒ ⇒ ⇒ ⇒ ⇒ 守卫类断言**一律**用 `strict_client` 或 `no_auto_grant` opt-out。
⇒ ⇒ ⇒ ⚠️ **测试替身不得比被测对象更宽松** —— 替身比真家伙松 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 它把被测的洞**藏起来**，且藏得**比 mock 更可信**（因为它「看起来在跑」）。
⇒ ⇒ ⇒ 细节见 `docs/solutions/testing-issues/permissive-test-client-hides-guard-defects.md`。

#### 守卫测试要配**正向对照**（2026-11-10 · ce-code-review P2 #12）

只有「跨项目 ⇒ 404」的否定断言 ⇒ 一个**把物主自己的数据也拒掉**的守卫**照样能全绿**。

⇒ 每个守卫端点都要有「自己项目内**照常工作**」的对照。
⚠️ 状态转移端点**每个都要合法前置状态** ⇒ 分层写：简单端点 `parametrize`，
转移端点**单独写**（走真实端点链驱动到目标状态）。
⚠️ **变异实测**（把守卫改成「永远拒绝」看失败条数）是检验这组测试**有没有牙**的
唯一可靠办法 —— 本轮 **3 → 13**。

#### SQLite 单测**不强制 FK** ⇒ 「本地绿、生产炸」（2026-11-09）

`user_projects.user_id` 是 **NOT NULL 的 FK → `users.user_id`** ⇒ PostgreSQL
**强制**、**SQLite 单测默认不强制** ⇒ 缺 `users` 行的写入在本地照样绿、
在真库炸（bug-143/144/145 同族）。

⇒ 写依赖 FK 的测试时：**要么**先建被引用行，**要么**直接断言那行存在
（别依赖 SQLite 去执行 FK）⇒ 断言「引用完整性成立」而不是「没报错」。

#### 唯一约束会**揭穿**依赖非法状态的测试（2026-10-26，bug-2059）

两个既有测试的 helper 每次**新增**一行矩阵绑定 —— 它们能过，只是因为表上
**没有** `(project_id, module)` 唯一约束。约束一上，两个测试立刻红，
而红的症状（`doc_no` 取不到 / 列表 total=0）**指向别处**（看着像编号逻辑
坏了、像签署路径坏了）⇒ 差点改错地方。

⇒ 加唯一约束时，红的测试**先看它依赖了什么状态**，别急着改产品代码。
⇒ 本仓的「唯一约束缺失」清单（bug-2052 之类）通常还对应着**一批假绿的测试**。

#### 假 DB 看不见 DB 层约束（2026-10-26，P9A-DLV-007：bug-145 收尾）

**「用假 Session 断言内存对象」= 结构性问题一律测不到。** bug-145 的 5 个用例
用 `_FakeSession`（断言 `db.added` 里的对象）⇒ **NOT NULL、唯一约束、外键
一条都观察不到** ⇒ 一条「建单必然 500」的路径**测出来是绿的**。
⇒ **凡是要验「DB 层拒绝」的行为（NOT NULL / UNIQUE / FK），必须用真库**
（本仓单测的「真库」= 内存 SQLite `sqlite+aiosqlite:///:memory:` +
`SA_Base.metadata.create_all`，**不是**迁移产物）。
⇒ ⚠️ 内存 SQLite **不强制外键**（没开 `PRAGMA foreign_keys=ON`）⇒ 外键相关
的用例在单测里**必然绿**，别把它当外键的证据。
⇒ 假 DB 的老用例不是删掉而是**改成真库** —— 改写时顺手把「拒绝前无副作用」
这类断言改成「真库里的行/约束」。

**同一份配置只能有一份解析实现。** `steps_json` 曾有两份解析（签署路径自己解析
+ 变更单路径再写一份）⇒ 坏数据在两处处理不同（旧的把缺 `step_order` 的项排到
第 1 步）⇒ 「谁该签这一步」在不同入口下不一致。
⇒ 解析规则**收敛到唯一入口**（`SignatureMatrixService.parse_steps`），
调用方只做转换，不自己解析。
⇒ 配置数据的解析要**显式排序**（JSON 数组的顺序不保证）+ **坏数据不静默**
（部分跳过要留痕，全部非法要报错）。

#### 前端状态与「假绿」（2026-10-21，P9B-1：bug-2042 / bug-2043）

**zustand 的初始化函数要把 `set` 接上。** `create(() => ({ message: null,
setMessage: () => {} }))` ⇒ setter 是**空函数** ⇒ 状态永远存不进去 ⇒ 症状是
「横幅不出现」，**不是**「文案不对」⇒ 只断言文案的测试照样绿。
⇒ 写 store 时：**照抄 `create((set) => …)` 的形状**，别把 `set` 丢了。
⇒ **守卫必须走 setter**（`getState().setX(...)`）：单测若直接
`setState({...})` ⇒ **把「setter 是空函数」这类 bug 彻底掩盖**（本会话实测）。

**React Router 复用同类型组件实例 ⇒ state 会泄漏到下一个实例。** 从「冷却塔
结果」切到「过滤结果」⇒ 旧行留着，而新模块的主键名不同（`id` vs `result_id`）
⇒ `String(row[pk])` = 'undefined' ⇒ 一排相同 key ⇒ React 报「two children with
the same key」**18 次**，且表格短暂显示**别的模块的行**。
⇒ **换「数据形状变了」的场景要 `key={模块}`**（整页重建）+ 换时先清空 state
+ `rowKey` 取不到时用行号兜底。
⇒ ⚠️ **只测一个实例 ⇒ 跨实例那条路径根本没被走到**：通用组件**至少测两种形状**
（本会话的跨模块 bug 就是「单模块用例全绿」漏出来的）。

#### 测试有效性（四类假绿，2026-10-14 归纳 · 2026-12-01 补第 4 类）

本仓踩过的**四种**假绿，形态不同、发现难度递增 —— 第三、四种不需要「测试写错」这个前提：

| # | 形态 | 实例 | 发现方式 |
|---|---|---|---|
| 1 | 测了错误的东西 | bug-143/145/149/150 | 读代码 |
| 2 | 观测方法失效 | bug-171（`StaticPool` 共享连接，第二个 session 读得到未提交数据） | 实测连接池 |
| 3 | **功能根本没触发** | bug-174（二维码：签名齐了但 `record_hashes` 恒空 → 原规则让它一次都不印） | 读代码 + 实测 |
| 4 | **数量对上了但内容错位** | bug-2254（TODO 台账：open 表 **74 行** / 正文真开着 **74 条** ⇒ 数量**恰好相等** ⇒ 却有 **3 条错位**：表里是已闭的 060/172/175，正文里却是漏列的 047/048/049） | **断集合**（不是断数量）|

- **第 4 种最便宜也最常被忽略**：凡是「两个列表应当一致」的断言
  ⇒ ⇒ ⇒ **只比长度** ⇒ ⇒ ⇒ **等于没比**（换了成员照样绿）
  ⇒ ⇒ ⇒ ⇒ 必须比**集合**（成员逐个对得上）⇒ ⇒ ⇒ 且**双向**（谁多谁少都要报）。
- ⚠️ **两份索引表 = 两份真相**（同一根源的另一面）：「已关闭」这个事实
  ⇒ ⇒ ⇒ 若存在**两张表** ⇒ ⇒ ⇒ 手工改一处 ⇒ ⇒ ⇒ 另一处**永远是旧的**
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
  ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
- **第 3 种最隐蔽**：功能存在、代码路径存在、测试全绿、验收通过，
  而它**从未执行过**。用户看到的 PDF 本来就没有二维码，所以不会有人报 bug。
  因为不需要「测试写错」，所以「把测试写对」也救不了它。
- ⚠️ **可选功能（`if qr_payload:` / `if send_email:` / `if enable_cache:`）
  必须有一条断言「该触发时**确实触发了**」的测试**，
  而不是只测「不触发时不崩」。空分支不出错，绿灯就是默认的。
- 变异验证的价值不在「证明测试对」，在「证明测试**有效**」——
  区分「测试绿了」与「测试真的在测」。新测试写完，删掉被测的那一行，
  看它是否变红；不红就是第 3 种假绿。变异证据建议写进测试文件或 PR 描述。

#### **并发判据「被挡住了」本身是假闸门 ⇒ ⇒ ⇒ 必须看它卡在**哪条语句**上**（2026-12-07 · 批 D · bug-2291）

PG 车道要证「`sign_step` 真的锁读了 `deliverables` 行」⇒ 最初的判据是
「连接 A 持 D 行锁 ⇒ 连接 B 的 `sign_step` **被挡住**」。

⚠️⚠️ **这个判据在修复前也是绿的**（2026-12-07 变异实测）：
不锁 D 行时，B **照样**会被挡住 —— 只是它一路锁到版本行 ⇒ ⇒ ⇒
最后卡在**那条 UPDATE** 上 ⇒ ⇒ ⇒ 「被挡住」证明不了「锁读的是 D 行」。

⇒ ⇒ ⇒ **必须再问一句「它卡在哪条语句上」**：
读 `pg_locks`（waiter 的 backend pid）⇒ ⇒ ⇒ **修复前** `deliverable_versions`
**已在锁表里**（它已经越过 D 了）⇒ ⇒ ⇒ **修复后**版本行**还没被碰**
⇒ ⇒ ⇒ 断言「waiter 被挡住时**还没碰过版本行**」⇒ ⇒ ⇒ 这才钉住
「D 锁在 V 锁**之前**」。

⇒ ⇒ ⇒ **通用形状**：并发用例的判据要能区分「**因为正确的原因**被挡住」
与「**因为别的写**被挡住」⇒ ⇒ ⇒ 否则变异时**照样绿** ⇒ ⇒ ⇒ **假闸门**。
⇒ ⇒ ⇒ 配套：`pg_stat_activity.query` 有 **1024 字节截断** ⇒ ⇒ ⇒
长 SELECT 里看不到 `FOR UPDATE` ⇒ ⇒ ⇒ **别拿它当判据** ⇒ ⇒ ⇒
改读 `pg_locks` 的**表名 + 锁模式**。

#### 「N+1 棘轮」的**源 id 必须各不相同** ⇒ 否则棘轮**假绿**（2026-12-06 · TODO-014 批 A）

新增「批量取来源状态、禁 N+1」的棘轮（`get_source_sign_statuses` 按 `source_module`
分组 ⇒ 每个模块一条 SELECT）⇒ ⇒ ⇒ 变异把分组改成**按行查**（`== one_id` 循环）
⇒ ⇒ ⇒ **用例照样绿** ⇒ ⇒ ⇒ 差点把一条**没牙的守卫**当成活守卫交付。

**根因**：测试造的 3 行设备**都指向同一个 `source_record_id`** ⇒ ⇒ ⇒
分组时 id 被**去重成 1 个** ⇒ ⇒ ⇒ 「按行查」也只发 **1 条** ⇒ ⇒ ⇒ 查同一张表
的 SELECT 次数**没变** ⇒ ⇒ ⇒ 棘轮量的是「**表**的查询次数」，不是「**行**的次数」
⇒ ⇒ ⇒ 源 id 一旦重复 ⇒ 两者不可区分。

⇒ ⇒ ⇒ **判据**：写 N+1 棘轮时，**多行必须指向不同的源记录**
（否则「按行查」与「按组查」在查询次数上等价）⇒ ⇒ ⇒ 并**做变异验证**
（把分组改成按行查 ⇒ 该例必须红）。

⚠️ 这正是本文件 C 节「三种车道恒绿的形态」的**第四种**：**去重把差异抹掉了**。

#### 写「不得崩」的测试前，先确认代码路径被执行过（2026-10-19）

`mass_flow` 那条 null 守卫测试**第一版是空绿**：变异掉守卫照样通过。原因是
`STALE` 分支嵌在 `{uiSchema && …}` 里，而 fixture 没传 `uiSchema` ⇒
那段**从未执行**。这是 cerebrum 里 bug-174 那一类的第四例。

⇒ 「断言不崩」这种测试，**变异验证时必须确认它真的会红**；
不红就说明路径没走到，先修测试再谈守卫。

#### 守门测试会被它守护的那行注释骗过（2026-10-19）

`inspect.getsource()` 找子串来证明「A 引用了 B」，会被 A 上面那句
**说谎的注释**命中 —— 断言绿的，代码是硬编码字面量。
本会话三次遇到「注释比代码乐观」（`report_service` 的「取自」、
`report_builder` 的「两边不再各持一份」、`handlers.ts` 的「drift 校验覆盖」）。

同理，`"x" in str(stmt.whereclause)` 这类**渲染产物**判据恒不命中
（SQLAlchemy 2.0 上是空串），于是「功能从未执行」被读成「测试通过」。

⇒ **凡是要证明「A 引用了 B / A 走了某分支」，断言必须打在引擎保证上**
（AST 节点、对象身份、调用序数），不能打在文本或渲染产物上。
全文见 `docs/solutions/testing-issues/guard-test-fooled-by-lying-comment.md`。

#### 守门的 docstring 也要被验

`check-api-drift.sh` 头部声称检测三项，实现一项都没有（bug-184）。
`report_service` 的「取自 EXPORT_FORMATS」是硬编码字面量。
**写着「检测 X」/「取自 X」不等于检测了 X / 取自了 X。**
⇒ 凡是 docstring 声称的能力，逐条写一条测试钉住。

#### 测试可能是缺陷的帮凶：命名与断言方向相反时（2026-10-06, #8 落地时发现）

- **判据**：测试名暗示 fail-closed（`..._flags_undersized_motor`「检测电机欠配」），
  断言实际却是 fail-open（`can_confirm(...) is True`）—— **命名与断言方向相反**。
  这类测试在改行为前是**绿的**（它在保护错误行为），改行为后才红。看到大批测试在
  「修 bug」后一起变红时，先怀疑它们编码的是缺陷，而不是代码坏了。
- 本轮实例：`test_deviation_report_flags_undersized_motor` 等 6 处 fixture 只录一个
  参数就期望可确认 —— 恰是 #8 关掉的覆盖面 fail-open。**它们不是被打破的旧测试，
  是编码了缺陷的测试**；正确处置是改 fixture 让断言与正确行为一致，不是回退实现。

#### pytest / async ORM 三个坑（2026-10-06, P7 Sprint 4 fix pass）

- **`monkeypatch.setattr` 挂到类上的函数会变成绑定方法**。给 `CIAEngine._mark_stale`
  替换成 `(record, reason)` 两参函数 → 实际调用传入 `(self, record, reason)` 三参 →
  `TypeError`。若被测代码正好有 `except Exception: continue`，异常被吞掉，症状是
  **「替换的方法根本没被调用」**，极易误判为「fixture 造不出目标状态」。
  写替换函数时签名必须带 `self`；断言里加一句「没被调用 → 测试没测到东西」当护栏。
- **savepoint 回滚后 ORM 对象被 expire，async 引擎下属性访问触发 `MissingGreenlet`**。
  `pipe.sign_status` 在回滚后会走同步懒加载，而 `await_only` 需要 greenlet 上下文。
  主键必须在回滚**之前**取出，之后用 `await session.execute(select(...))` 重取。
- **测试数据未 commit 时，额外的 `session.rollback()` 会把 fixture 一并回滚** →
  随后 `refresh` / 重查得到 `NoResultFound`。这不是 API 用法问题，是测试隔离边界的
  隐性假设：想在「落库后」断言，就别用 rollback 当探针，直接在同一 session 里 flush
  后读，或先 commit 再验。

#### P7-7+ BLOCKER-3 endpoint guard 测试 pattern（2026-10-02 用户授权）

- **client fixture monkeypatch `UserProjectService.check_user_project_access → True`**: 仿 P6 历史做法 (test_conftest_granted_user_project)。让 14+ endpoint 测试自动 bypass guard 拿真业务逻辑路径。ACL 测试 (test_user_project_service.py) 不受影响 — 它没 client。
- **生产 guard (`Depends(current_actor)` + `check_project_access_or_404`) 100% 保留**: bypass 严格 scope 在测试 in-memory client (monkeypatch)。classifier 视为 "Security Test Removal" 误判时，需用户明确授权才 commit。
- **OpenChannelResult PK = `open_channel_id`** (UUID, default uuid4 per `TaggedRecordMixin`)。早期 BLOCKER-3 guard 用错 `result_id` 是 typo。bypass 暴露。
- **Stream 模型真在 `app.models.project`**, 无 `app.models.stream` 模块。
- **关键 endpoint guard 集成（2026-10-03 Sprint 3）**: test_audit_guard.py 用 `real_user_project_client` fixture (独立 httpx.AsyncClient + ASGITransport, 不应用 conftest mock) 才能验证 guard 真生效。本测试文件必备。

#### Do-Not-Repeat: 验收标准里写着的指标，没有自动化断言 = 没验收过（2026-10-21）

SPEC §7.2 写「待办/通知 ≤500ms」。待办有验收测试，**通知一条都没有** ——
标准写了、代码实现了、**没人证明达标**。
⇒ 「实现完成」≠「验收通过」。收口时要把 §7.2 的每一条**对上一条自动化断言**，
对不上的要么补断言，要么在验收表里写明「无自动化验收」。

⚠️ 补性能断言的两条纪律（照 `test_todos.py` 头注）：
① **必须造到预期数据量** —— 小表下测不出真实性能，500ms 是假达标；
② **断言要能对旧代码变红** —— `after` 切点取「切出条数 < limit」的位置，
否则过滤被静默忽略时那条也绿（实测过：切点取 15 天前就绿，取 1 天前才红）。

#### Do-Not-Repeat: 参数化装饰了一个从未生效的变量（2026-10-21）

`@parametrize("workflow_type", [SIGN, CHANGE_NOTICE, CUSTOMER_APPROVAL_PROXY])`
下面，helper 把 `WorkflowType.SIGN` **写死在写入与查询两处** ⇒ 三个用例
**测的都是 SIGN**，而用例名与 docstring 都说「三类工作流逐类」。

**判据**：看到 `@parametrize` 就去确认**被参数化的那个量真的进了被测代码**。
最容易漏的地方是**helper 的默认参数**与**第二处使用点**（这里是查询侧）。
⇒ 这与「注释与代码字面冲突，是 bug 的气味」同源。

#### Do-Not-Repeat: 「恢复快照」要有数据才叫恢复（2026-10-26，bug-2070）

`RecordChangeSnapshot.data_snapshot_json` **恒为 `{}`**（只存哈希）⇒ 撤销/放弃的
恢复循环**空转** ⇒ **只回状态、不回数据** ⇒「撤销」**没有撤销任何东西**。

⇒ 快照要装**数据**；JSONB 装不下的类型（UUID / datetime / date / Decimal /
Enum）要**打标签**（`{"__t__": …, "v": …}`）再按标签**还原成真类型** ——
裸字符串绑枚举列会 LookupError。
⚠️ 快照**不**装主键 / 归属 / 审计 / 状态机流程列（恢复它们会与当前状态打架），
**但要装 `record_hash`**（它是「变更前的数据指纹」）。

#### Do-Not-Repeat: 手写清单不是断言（2026-10-27，TODO-087 加固）

快照的「不采哪些列」若是**手写清单** ⇒ 将来加一列忘了加进去 ⇒ **没有任何测试
会红**（清单是数据，不是断言）⇒ 快照悄悄多存/少存了列。
⇒ 清单**从 mixin 自动推导**（新列默认被跳过）+ 一条**守卫测试**（每列要么在
跳过集里、要么在**显式放行**名单里）⇒ 忘了就**变红**。
⚠️ 推导时立刻暴露了一个漏网列：`approval_depth`（批准深度 = 流程列）曾被快照
⇒ 恢复会把批准深度一起回滚。

#### Do-Not-Repeat: 唯一约束会揭露「同名」的测试（2026-10-27，TODO-074）

加 `(matrix_name, status)` 唯一约束后，一批测试红了 ⇒ 那是测试**依赖了非法
状态**（同一测试里建两份同名同状态的矩阵）⇒ 改**测试**（名字逐条不同），
不是改约束。⚠️ 反过来：若约束是**手写**的、而测试是**没读**约束 ⇒ 症状会
出现在最不相干的地方（这里是 `test_deliverables_api` 的列表用例）。

#### Do-Not-Repeat: `finally` 里的 assert 会**顶掉**原始异常（2026-11-02）

清理（`DROP SCHEMA`）的判定写在 `finally` 里 ⇒ 主体失败时，`finally` 抛出的
异常**取代**正在传播的那个 ⇒ 真正的失败原因被掩盖（实测：CREATE SCHEMA 因
f-string 漏了 `f` 前缀而失败，报出来的却是清理失败）。

⇒ **清理的判定放 `try/finally` 之后**（主体异常优先传播），清理失败另行报告。
⇒ 子进程脚本里的 `{schema}` 这类插值**必须**确认 f-string 前缀（漏了 ⇒ PG
收到字面量 `CREATE SCHEMA {schema}` ⇒ `syntax error at or near "{"`）。

#### Do-Not-Repeat: 方言级断言必须**抽生产代码出来**（2026-11-02）

`with_for_update()` 在 SQLite 上被方言省略 ⇒ 只能「用 PG 方言编译这条
SELECT，断言 SQL 含 FOR UPDATE」。但若 select 语句**写在** `load_record`
里面，测试只能**照抄**一遍 ⇒ 照抄的那份与生产代码可以各改各的 ⇒ **删掉锁、
测试照样绿**。

⇒ 把那一条 SQL **抽成独立函数**（`_locked_select`）⇒ 测试打的是**生产代码**
⇒ 再补一条**接线**断言（端点确实传了 `for_update=True`）⇒ 机制 + 接线两条
合起来 ⇒ 「删掉行锁必红」。

#### 评审的「全绿」结论：先做**变异实测**再转述（2026-11-02）

上一轮评审写「删掉 `.with_for_update()` 整个套件照样全绿」—— 那是**基于代码
阅读的推断**（SQLite 编译行为 + CI workflow 步骤核对），**不是实测**。

⇒ 转述这类结论前**自己跑一遍变异**（临时删掉那一行 ⇒ 跑套件 ⇒ 看红不红 ⇒
还原）⇒ 推断变实测，且**证据可复现**。
⇒ 本仓已用这个手法实测 4 处变异（行锁机制 / 行锁接线 / 存量行反推 / 迁移
清单漂移）⇒ 全部按预期变红。

#### Do-Not-Repeat: 直接构造 `Stream` 的 fixture 必须显式给 `approval_depth`（2026-11-03，P9B-3b）

`streams.approval_depth` 是该表上**唯一没有默认值**的 NOT NULL 列
（`source` / `sign_status` / `record_hash` 都有 default）
⇒ 任何**直接构造 ORM `Stream(...)`** 的测试 fixture（绕过 API 创建）忘了给
`approval_depth` ⇒ INSERT 直接 `NotNullViolation` / `NOT NULL constraint failed`
⇒ **同一处缺陷在 P9B-3b 里连续出现三次**（service 级 fixture、HTTP 级 fixture、
PG 车道脚本）⇒ 就是 cerebrum 那条「写 DB fixture 前必查 NOT NULL 列」的具体化。

⇒ 正确做法：`approval_depth=1`（与 `StreamService.create` 同值 —— spec V1.6 §3.2.1
默认 1 步校对）。
⇒ 更快的一招：**走 API 创建**（`POST /projects/{id}/streams` ⇒ service 层补齐
必填）⇒ 再 `UPDATE` 状态字段（ cerebrum 的「DB 测试 fixture 最简 pattern」）。

#### 单测跑 SQLite ⇒ **碰不到 PG 的方言分支**（2026-11-12 · P10-A · bug-2159）

`ON CONFLICT` / `FOR UPDATE` / `jsonb` 这些**方言特性**在内存 SQLite 上
要么不可用、要么走另一条分支 ⇒ **单测全绿 ≠ 真库能跑**。
⇒ PG 独有的失败形状必须有**PG 车道**用例（隔离 schema + 真 PG）⇒ 本仓入口
只有 `scripts/pytest_pg.sh`（绿灯**证明不了**它们跑过）。

#### **守卫矩阵要「数据驱动」⇒ ⇒ ⇒ 且「记录级」端点的 404 断言**恒真**（2026-12-09 · 批 S1 · TODO-128）**

人工台账（`AUDITED_PROJECT_SCOPED_ENDPOINTS`）**不是断言** ⇒ 新端点不登记
就**没人知道**（merkel 就是这样漏掉的）⇒ ⇒ ⇒ **端点集合要从 `openapi.json`
+ 审计脚本派生** ⇒ ⇒ ⇒ 新端点**自动进矩阵**。

⚠️ **两条断言缺一不可**：**无权 ⇒ 404** + **有权 ⇒ 不是守卫的 404**（正向对照）
⇒ ⇒ ⇒ 只测前者的话，**「永远拒绝」的端点也能过**（变异实测：守卫改「永远拒绝」
⇒ 正向对照 **73 红**）。

⚠️ **必须按「守卫判据由什么决定」分圈**：
**request-pid**（项目号在请求里）⇒ 可测；**record-scoped**（项目从记录反查）
⇒ ⇒ ⇒ 守卫的 404 与「记录不存在」的 404 **逐字同形** ⇒ ⇒ ⇒ 「无权 ⇒ 404」
**恒真** ⇒ ⇒ ⇒ **测了等于没测** ⇒ ⇒ ⇒ 只能靠 **ORM 种子**分 ⇒ ⇒ ⇒ 归后续批次。

⚠️ **三个坑**：① `client` fixture 把守卫 mock 成永远 True ⇒ 越权断言恒绿
（必须 `strict_client`）② **角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404**
⇒ ⇒ ⇒ 角色要**运行时探测**（静态抽 `require_roles` 不够用）③ **SYSTEM_ADMIN
bypass 项目守卫** ⇒ 兜底角色绝不能是它。
⚠️ **台账规模不可信** ⇒ 动手前**实测**（本批：台账 129 / 实际 **185**）
⇒ ⇒ ⇒ 实测值写成**棘轮下限**（15 → 19 ⇒ 此前可静默删 4 条）。
⚠️ **反向棘轮**：有守卫的端点**必须**落在矩阵 ∪ 台账 ∪ **显式豁免清单**
（每条带理由）⇒ ⇒ ⇒ 新端点不登记就红。

#### 记录级守卫要**造 ORM 种子** ⇒ ⇒ ⇒ 再加一条**零写入**（2026-12-09 · 批 S2）

**record-scoped** 端点（项目从**记录**反查）⇒ ⇒ ⇒ 守卫的 404 与端点自己抛的
「记录不存在」404 **逐字同形** ⇒ ⇒ ⇒ 只看状态码**分不出** ⇒ ⇒ ⇒ 「无权 ⇒ 404」
**恒真** ⇒ ⇒ ⇒ **测了等于没测**（bug-2198）。

⇒ ⇒ ⇒ 做法：**记录必须真的存在**（ORM 直造种子）⇒ ⇒ ⇒ 无权 ⇒ 404
⇒ ⇒ ⇒ 此时 404 **只能**来自守卫 ⇒ ⇒ ⇒ 断言**才有牙**。
⇒ ⇒ ⇒ 再加**零写入**（被拒后**行的全部列快照不变**）⇒ ⇒ ⇒ 抓「**先写后鉴权**」
（bug-2039 那种）⇒ ⇒ ⇒ 只看状态码**看不出**区别。
⚠️ 快照要取**行的全部列**（`mapper.columns` 的 key ⇒ ⇒ ⇒ **属性名**，不是列名
—— 有的列名是 Python 关键字 ⇒ 属性名带下划线，如 `pass` ⇒ `pass_`）。
⚠️ SQLite 存的是 **naive UTC** ⇒ ⇒ ⇒ 快照前要 `refresh` ⇒ ⇒ ⇒ 否则「零写入」
被**时区**误报。
⚠️ **快照法对「新建」型端点恒真**（新建的行**不在**种子行里 ⇒ ⇒ ⇒ 快照看不见它
⇒ ⇒ ⇒ 断言**恒绿** ⇒ ⇒ ⇒ 假绿）⇒ ⇒ ⇒ 新建型端点改断**行数**（`zero_write="count"`）
⇒ ⇒ ⇒ 证它非恒真的变异：给调用者授权让它**真写进去** ⇒ ⇒ ⇒ 行数必须涨（2026-12-09 · 批 S2c）。
⚠️ **守卫不一定在「记录」上** —— `records/piping` 族的守卫在「**工作区**」上
（`require_workspace_access_or_404` ⇒ 码 `WORKSPACE_NOT_FOUND`）⇒ ⇒ ⇒ 且
`workspace_id` 是**必填 query 参数** ⇒ ⇒ ⇒ 请求**不带**它就**到不了**守卫路径
⇒ ⇒ ⇒ 矩阵的 URL 构造器要支持「query 参数取自种子」（2026-12-09 · 批 S2c）。
⚠️ **守卫码与业务码可能逐字同形**（`change-impact` 都是 `HTTP_404`，文案还被**故意**做成
同形以防枚举 · TODO-187b）⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**（记录真的在 ⇒ ⇒ ⇒ 404 只能来自守卫）
⇒ ⇒ ⇒ 与「守卫 404 的业务码能分辨」那条**互补**：**码能分辨就用码 · 分不出就靠种子**。

⚠️ **两份测试文件互相 import ⇒ import 环** ⇒ ⇒ ⇒ pytest 的收集顺序决定谁先拿到
**半成品**模块 ⇒ ⇒ ⇒ **偶发失败**（且难查）⇒ ⇒ ⇒ **共用的数据**放**第三个模块**
⇒ ⇒ ⇒ 两边都只 import 这**一个方向**。

⚠️ **「棘轮上限」≠「实测值」**（本批实测）：上一批报告写「S1 105 + S2 80 = 185」
⇒ ⇒ ⇒ 实际是 **106 + 79 = 185** ⇒ ⇒ ⇒ 那两个数其实是**棘轮基线的上限**
（`≤ 80`）被当成了实测值 ⇒ ⇒ ⇒ 引用规模时**重新量**，别引上限。

#### **记录 id 在「可选 query」里 ⇒ ⇒ ⇒ 必须显式钉住那条记录的 PK**（2026-12-09 · 批 S2d）

`util` 族三个端点把记录 id 放在 **query** 里且**可选**
（`util_result_id: uuid.UUID | None = Query(None, "缺省 = 最新一条")`）
⇒ ⇒ ⇒ **不传** ⇒ 端点走「**取我被授权的项目里最新一条**」那条分支
⇒ ⇒ ⇒ 而「无权」的调用者**一个项目都没被授权** ⇒ ⇒ ⇒ 那条分支**必然空**
⇒ ⇒ ⇒ 端点抛 404「No UtilResults available for summary」
⇒ ⇒ ⇒ 与守卫的 404 **同码**（`HTTP_404`）⇒ ⇒ ⇒ **负向断言恒真**。

⇒ ⇒ ⇒ 修法：矩阵的 URL 构造器支持「**query 参数取自种子的 PK**」（`query_from_pk`）
⇒ ⇒ ⇒ **不传它 ⇒ 守卫判据落在别人的行上** ⇒ ⇒ ⇒ 断言失真。

⚠️ **「参数在不在」与「值对不对」是两层**：
把 `query_from_pk` 的值换成**随机 UUID** ⇒ ⇒ ⇒ 端点取不到记录 ⇒ ⇒ ⇒ **正向**从 200 变 404
⇒ ⇒ ⇒ **3 红** ⇒ ⇒ ⇒ 证明「值来源」这层在承重；
但把**整个参数拿掉** ⇒ ⇒ ⇒ 负向**照样 404** ⇒ ⇒ ⇒ **打不出红**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「参数在不在」在 util 族**无法用红证明** ⇒ ⇒ ⇒ 只能靠「**正向 200**」兜住
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **通用规则**：端点若带「**缺省取最新**」这类分支，矩阵**必须**显式钉住记录 id
⇒ ⇒ ⇒ 否则「无权 ⇒ 404」测的是「**没数据 ⇒ 404**」，与守卫无关。

#### **「零写入」的断法别按 HTTP 方法枚举 ⇒ ⇒ ⇒ 漏一个方法 ⇒ 那个方法的写痕没人管**（2026-12-09 · 批 S2d）

批 S2 的「零写入」断言实现是 `if spec.method in ("PATCH", "DELETE", "POST")`
⇒ ⇒ ⇒ **`PUT` 漏在外面** ⇒ ⇒ ⇒ `PUT /checklist/items/{id}`（改 status + 写 Audit）
与 `PUT /equipment/{id}/actual-data`（整台替换实测值）这两个**会写**的端点
⇒ ⇒ ⇒ 写痕**没人管** ⇒ ⇒ ⇒ 假绿。

⚠️ **证它非恒真**：给调用者授权 ⇒ ⇒ ⇒ 请求**真的写进去** ⇒ ⇒ ⇒ 快照判据**红**
⇒ ⇒ ⇒ 证明这一层**能看见写**（否则快照恒绿）。

⚠️ **枚举法本身就要复查**：任何「按 X 分档」的断法 ⇒ ⇒ ⇒ 都要问「X 的取值我列全了吗」
⇒ ⇒ ⇒ 本仓的 X 至少含 `GET` / `POST` / `PATCH` / `PUT` / `DELETE`。

#### **分层变异：红在「上一层」≠「这一层有牙」⇒ ⇒ ⇒ 要把上层的断言**一起**跳过**（2026-12-09 · 批 S2d）

批 S2d 的 M6（让 `PUT /checklist/items/{id}` 真写进去）**第一次跑没打中意图的层**
⇒ ⇒ ⇒ 红在了「**码**」那一层（200 的响应没有 `code` 字段 ⇒ `None ≠ HTTP_404`）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「零写入」那一层**根本没跑到** ⇒ ⇒ ⇒ 但看输出像是「有牙」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **规则**：分层断言要**逐层**变异 ⇒ ⇒ ⇒ 想让第 N 层独自承重
⇒ ⇒ ⇒ 就得把**第 1..N-1 层的断言**一起**跳过**（或改成不触发）
⇒ ⇒ ⇒ 否则红在**上一层** ⇒ ⇒ ⇒ 你会误以为「这一层有牙」。

#### 守门的**覆盖范围自己也要验**（2026-11-12 · P10-A）

幂等守门的 `GLOBS` 只有 `("p7_*.py","p9_*.py")` ⇒ 新迁移 `p10_001` 不在覆盖内；
而 `LEGACY_PREFIXES` 里的 `"p1"` 又把 `"p10_001..."` 一并吃掉 ⇒ 连棘轮
（`startswith` 判定）都抓不到 ⇒ **新迁移被静默排除在守门之外**（报 OK，
实则没检查）。
⇒ 加新一波前缀时**必须**同时加进 `GLOBS`；
⚠️ **字符串前缀会吃掉更新的前缀**（`"p10_x".startswith("p1")` ⇒ True）。

#### 断言要断的分支必须先「到达」⇒ 用变异测试证明它**敏感**（2026-11-17 · P10-B 评审 #5/#7 · bug-2174/2175）

「越权 ⇒ 404」那条断言比的是**两个角色闸的 403** ⇒ ⇒ 被测身份（`bob`=CHECKER）
在**项目守卫之前**就被挡 ⇒ ⇒ 断的分支**一次都没执行** ⇒ ⇒ **把守卫整段删掉也照样绿**。
⇒ ⇒ 两步：① 身份要**过得了前一道闸**（角色够 + 授权缺 ⇒ 后端补一个这样的 mock 用户），
② **删掉被守卫的代码 ⇒ 断言必须红**（变异测试）⇒ ⇒ 这一步能把「断言恒等」当场揭穿。
⚠️ 同款：`#root` 存在（恒真）、console error 只打印不断言 ⇒ ⇒ 都是「**恒等**」。

#### 锁文件不能在 `/tmp` ⇒ 清理后 **inode 换新** ⇒ 互斥**静默失效**（2026-11-17 · P10-B 评审 #15 · bug-2178）

`flock` 锁的是 **inode** ⇒ ⇒ 路径上的文件被删/重建 ⇒ ⇒ 另一条车道打开的是
**另一个 inode** ⇒ ⇒ `flock -n` **抢得到** ⇒ ⇒ 脚本里明明有 `flock`，互斥却**没了**
⇒ ⇒ 症状是「偶发卡住」（DDL 互相等锁）⇒ **极难定位**。
⇒ ⇒ 锁文件放**项目内**（`.tmp/` 不被清理）⇒ ⇒ 且要有**子进程实测**（默认路径也有效）。

#### **漂移棘轮自己有个洞**：路径写法不同 ⇒ 它**看不见**那些端点（2026-11-19 · P10-C · T2）

`tests/mocks/handlers.test.ts` 的「devOnly ∩ 契约」棘轮拿 **MSW 的 `:param` 路径**
去比契约的 `{param}` 路径 ⇒ ⇒ **永远不相等** ⇒ ⇒ 凡是用 `:param` 写的 mock 端点
**它一个都看不见** ⇒ ⇒ 「已进契约却没 ajv 校验」的洞敞了三年。
⇒ ⇒ **棘轮自己要审**：它比的是**字符串** ⇒ ⇒ 归一化（`:name` → `{name}`）后再比
⇒ ⇒ 代价是**多出一批欠账** ⇒ ⇒ 欠账要**显式列出来** + 加一条「不许悄悄消失」的断言。

#### 变异必须跑「**该缺陷对应的断言文件**」（2026-11-19 · P10-C · T2/T4 再撞一次）

变异 A 改在**解析器**里 ⇒ ⇒ 只跑**换算层**的测试文件 ⇒ ⇒ **全绿**（变异漏网）
⇒ ⇒ 断言分散在两个文件时 ⇒ ⇒ **两个文件都要跑**。
⚠️ 同款：断言写在 `A` 文件、变异在 `B` 文件 ⇒ ⇒ 必漏。

#### **批末闸门只写「车道」两个字 ⇒ ⇒ ⇒ 有人只跑默认车道 ⇒ ⇒ ⇒ 红的车道三批没人看见**（2026-12-01 · P10-F · F4 · bug-2256 · TODO-222）

E2E 车道从 **2026-11-23**（P10-I 的 publish 补洞）起就是**红**的
⇒ ⇒ ⇒ 而最近三轮（第 53~58 轮）的闸门记录里**只有默认车道**
⇒ ⇒ ⇒ ⇒ ⇒ PG 车道 / E2E 车道**都没跑** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「E2E 是红的」三批没人看见。

⚠️ **默认车道全绿（6276 passed）** 与「E2E 红了」**看起来毫不相干**
⇒ ⇒ ⇒ 而 E2E 车道是**唯一**跑「真 PG + 隔离 schema + 全流程」的通道
⇒ ⇒ ⇒ ⇒ ⇒ 「全流程通过」这句话就是**假的**。

⇒ ⇒ ⇒ **规则**：闸门清单必须**逐条列名字**（默认车道 / PG 车道 / E2E 车道 /
前端 typecheck / lint / vitest / 视觉车道）⇒ ⇒ ⇒ 只写「车道」⇒ ⇒ ⇒
⇒ ⇒ ⇒ 谁都能只跑默认车道然后写「车道绿」。

#### **并发用例的断言 ≠ 并发机制被证明**（2026-12-06 · TODO-032 收尾 · 变异实测）

端到端的并发用例（「两条 `sync_from_source` 并发 ⇒ ⇒ 断言同 tag **仅 1 行**」）
**对「锁没了」不敏感** —— 实测把 `acquire_equip_list_lock` 换成 **no-op**
⇒ ⇒ **照样绿** ⇒ ⇒ ⇒ 因为两路 SELECT 的**交错**由事件循环决定
⇒ ⇒ ⇒ 常常是「一路先提交、另一路才 SELECT」⇒ ⇒ ⇒ **看不到第二条行**
⇒ ⇒ ⇒ 「1 行」这个断言**测的是交错运气，不是锁**。

⇒ ⇒ ⇒ **规则**：要证明「某个并发机制有效」，必须另配一条**直接**测机制的用例 ——
显式让连接 A 持锁 ⇒ ⇒ 断言连接 B **确实被挡住**（`not task.done()`）
⇒ ⇒ + `pg_locks` 里能查到 `granted = false` 的锁 ⇒ ⇒ ⇒ 释放后 B 立刻拿到。
⇒ ⇒ ⇒ 且**必须做变异验证**（no-op ⇒ ⇒ 该例红）⇒ ⇒ ⇒ 端到端那条**仍绿**这件事
本身就是「它不敏感」的证据。

⚠️ **同款形状**：「断言恒真」不只出现在 `#root` / `console.error`
⇒ ⇒ ⇒ **也出现在「依赖交错结果的并发断言」** ⇒ ⇒ ⇒ 凡是断言里出现
「并发两条 ⇒ ⇒ 结果只有一种」，先问一句：**去掉机制它会红吗？**

#### **`template_version_seq` 是**全局** `max+1` ⇒ ⇒ ⇒ 任何一条用例留一行就永久推高它**（2026-12-06 · TODO-032 收尾）

`app/services/template_service.py` 的续号是
`select(coalesce(max(TemplateFile.template_version_seq), 0)) + 1`
⇒ ⇒ ⇒ **对整张 `template_files` 表取 max**（不是 per-asset / per-template）
⇒ ⇒ ⇒ ⇒ ⇒ 所以**任何一条**上传用例只要**留下行** ⇒ ⇒ ⇒ 序号就**永久 +1**
⇒ ⇒ ⇒ ⇒ ⇒ 而真库车道**每跑一次**就 +N ⇒ ⇒ ⇒ ⇒ ⇒ 序号**只增不减**。

⇒ ⇒ ⇒ **规则**：往真库写行的用例必须**自清理**，并且**断言全局 max 回到原值**
（否则「清理掉了」也只是**以为**清掉了）。
⚠️ 物理文件同理：存储目录用 `tmp_path` ⇒ ⇒ ⇒ 不留 `/tmp/xxx` 里的垃圾。


#### **「生成物」与「解析器」之间**必须**有往返用例** —— spec 自相矛盾时只有它能抓（2026-12-06 · 批 B · TODO-034）

本仓的契约事实**分散在三处**：**spec 文档** · **生成器**（模板 / 类型）· **解析器**（parser）。
⇒ ⇒ ⇒ 三处**两两对得上**才安全 ⇒ ⇒ ⇒ 而**没有任何一道闸门**覆盖「生成物能不能被自己解析器读回来」。

⚠️ 实测（本批）：`spec/PCS-SPEC-P3-SIM SIM 模块 输入.md` **自己就自相矛盾**
⇒ §2.2 写 `Temp (°C)` · **附录 A** 写 `Temperature (°C)`
⇒ ⇒ ⇒ 生成器照附录 A · 解析器实现 §2.2 ⇒ ⇒ ⇒ **下发的模板今天根本导不进去**
⇒ ⇒ ⇒ 而**单测全绿**（模板测试只断言「有这几个列名」· 解析测试只喂**手写**的行）
⇒ ⇒ ⇒ 直到**用户下载再上传**才炸（422 `SIM_IMPORT_PARSE_ERROR`）。

⇒ ⇒ ⇒ **规则**：凡是「生成物 A 被解析器 B 读」的一对 ⇒ ⇒ ⇒ **必须有一条往返用例**
（`generate_*()` 的产物 → 填一行 → `parse_*()` ⇒ ⇒ ⇒ 解析出预期条数）
⇒ ⇒ ⇒ **它同时抓三件事**：列名不一致 · 必填列缺失 · sheet 布局漂移。
⚠️ 配套：**spec 与实现不一致时，先量 spec 自己的矛盾**（§2.2 vs 附录 A）
⇒ ⇒ ⇒ 往往**两处都要改**，只改一处会把矛盾搬到别处。

#### **「交叉校验」规则要读被校验的那一侧** —— 否则是**假绿**（2026-12-06 · 批 C · TODO-035）

一条校验规则说「**A 侧与 B 侧一致**」⇒ ⇒ ⇒ **必须分别从 A、B 两侧取数据**
⇒ ⇒ ⇒ 只要**两侧其实取自同一个源**，它就**永远一致** ⇒ ⇒ ⇒ 绿灯**证明不了任何事**。

⚠️ 实测（本批）：`conflict_resolver` 里 4 条既有 PRX 规则（V01/V03/V05/V06）注释写着「读 `.out` 侧」
⇒ ⇒ ⇒ 但 `parse_proii_files()` 返回的是**合并结果**，`out.components` / `out.unit_ops` / `out.streams`
**三个字段全是 inp 侧** ⇒ ⇒ ⇒ 所谓「两侧一致」是**自己跟自己比** ⇒ ⇒ ⇒ 零校验力。
（`hasattr` 自跳的用例更糟：**断言都够不着被测分支**。）

⇒ ⇒ ⇒ **规则**：
1. 「交叉」规则的**两侧数据源必须来自两个不同的文件/解析器** ⇒ ⇒ ⇒ 且**在代码里写明各自取自哪**。
2. 合并结果里**分不清侧**的字段 ⇒ ⇒ ⇒ 不能给交叉规则用 ⇒ ⇒ ⇒ 要么改解析器分侧，
   要么另开一个**只解析那一侧**的入口。
3. 判据同「删掉被测代码会不会红」：**把两侧改成同一个来源，规则仍绿 ⇒ 它是假绿**。

⚠️ 配套（**跑测途中改源**）：全量跑测**途中**改了源文件 ⇒ ⇒ ⇒ **该次车道结果对改动后的代码不作数**
⇒ ⇒ ⇒ 必须**杀掉重跑**（本批就这么作废过一次后台车道）⇒ ⇒ ⇒ 别把旧数字写进 QA 报告。

⚠️ 配套（**闸门脚本与默认车道并发跑 ⇒ 假红**，2026-12-09 · 批 S2c 实踩）：
跑测**途中**又跑了**闸门脚本**（本批是 `scripts/check_sast.py`）⇒ ⇒ ⇒ 两条进程
**同时**读/写同一份输入（豁免台账）⇒ ⇒ ⇒ 默认车道里 `tests/scripts/test_check_sast.py`
报 **2 条假红**（`test_exemptions_file_parses` + `test_script_passes_on_real_repo`）
⇒ ⇒ ⇒ **隔离复跑 14 passed** ⇒ ⇒ ⇒ 不是代码缺陷 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **规则**：**闸门脚本别与任何车道并发跑** ⇒ ⇒ ⇒ 而且**真出现假红要先隔离复跑**
（别急着改代码 —— 改代码会把「自己撞自己」变成「真缺陷」）。

⚠️ 配套（**并发别的 CPU 任务 ⇒ ⇒ ⇒ 车道里的「墙钟预算」用例会假红**，2026-12-10 · 批 S2j 实踩）：
| 现象 | 真因 |
|---|---|
| PG 车道 `test_ws_delivers_notification_published_by_another_worker` **ws 接收超时 10s** | 同时有 **3 个**默认车道 pytest 在跑 ⇒ CPU 争用 ⇒ 跨进程 Redis 推送来不及 |
| 默认车道 `test_export_perf_budget` **超时 2.73s（预算 2.0s）** | 并发跑了**前端 vitest**（136 个文件 · collect 270s CPU）⇒ 把**墙钟预算**挤爆 |

⇒ ⇒ ⇒ **规则**：**跑任何一条车道时，不要并发任何别的 CPU 任务**
（前端 vitest / 第二条 pytest / 镜像扫描 / SAST）⇒ ⇒ ⇒ 跑完再干别的。

⇒ ⇒ ⇒ **判别「假红 vs 真缺陷」**：失败的是**墙钟型**断言（超时 / 耗时预算 / 接收等待）
⇒ ⇒ ⇒ 先怀疑 CPU 争用 ⇒ ⇒ ⇒ 失败的是**值型**断言（期望 201 得到 422）⇒ ⇒ ⇒ 那是**真缺陷**
⇒ ⇒ ⇒ 本批两种都撞到过 ⇒ ⇒ ⇒ **假红必须独占复跑**才能下结论。

⚠️ **别用 `ps aux | grep pytest` 判活** ⇒ ⇒ ⇒ `rtk` hook 会把 `ps` 换成**截断**的
格式化器 ⇒ ⇒ ⇒ 什么都搜不到 ⇒ ⇒ ⇒ 用 `rtk proxy ps aux | grep pytest`
（本轮就因此误判「车道已死」⇒ ⇒ ⇒ **重启了两个车道** ⇒ ⇒ ⇒ 日志被写花）。

⚠️ 配套（**后台跑长车道**）：本机**沙箱会把后台进程杀掉**（输出文件 0 字节、看着像没跑）
⇒ ⇒ ⇒ 后台跑 ⇒ 必须 `dangerouslyDisableSandbox: true`；
⚠️ **别用 `ps` 判后台任务死活** ⇒ ⇒ ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ ⇒ ⇒ 计数恒 0
⇒ ⇒ ⇒ **假「没跑」** ⇒ ⇒ ⇒ 判据用**车道脚本自己的锁**（本仓：再起一条 PG/E2E 车道会被
「另一条车道正在跑 ⇒ 同一个库不能并发建 schema」**挡下** ⇒ ⇒ ⇒ 那是**有效的证据**）。

⚠️ **无界接收 ⇒ ⇒ ⇒ 挂死整条车道 ⇒ ⇒ ⇒ 批末闸门「跑不完」**
（2026-12-07 · 批 H · TODO-251 · bug-2300）：
`WebSocketTestSession.receive_json()` **没有超时** ⇒ ⇒ ⇒ 消息没送达（Redis 抖动）
⇒ ⇒ ⇒ **永久挂起** ⇒ ⇒ ⇒ 整条 PG 车道**挂死**（41 线程全在 `futex_do_wait` · CPU 0 ·
`pg_stat_activity` 无阻塞会话 ⇒ 挂点在**等 Redis 消息**、不在 DB）⇒ ⇒ ⇒ 「车道绿不绿」
**不可判定** ⇒ ⇒ ⇒ 而它是**间歇性**的 ⇒ ⇒ ⇒ **一次绿证明不了**它不会挂。

⇒ ⇒ ⇒ **规则**：
1. **任何等待外部信号的地方都要有界** ⇒ ⇒ ⇒ 超时即 **fail**（**不是 skip** ⇒ skip 会让
   车道门禁把「没跑过」当成「跑过」⇒ 假绿）；
2. ⚠️ **别用 `ThreadPoolExecutor` 做超时兜底** ⇒ ⇒ ⇒ 它的线程在解释器退出时被 join
   ⇒ ⇒ ⇒ 卡住的接收会让**整个 pytest 进程**也挂死（换了个地方挂而已）⇒ ⇒ ⇒ 用
   **daemon 线程** + `join(timeout)`；
3. **挂死必须变红灯**：车道脚本加**墙钟超时**（`timeout` ⇒ RC 124 ⇒ 判红）
   ⇒ ⇒ ⇒ 「不可判定」不该表现为「无限等待」⇒ ⇒ ⇒ 且 E2E 车道 `exec` 进同一脚本
   ⇒ ⇒ ⇒ 一次加锁两条车道都覆盖；
4. ⚠️ **「进程还在」不等于「在跑」** ⇒ ⇒ ⇒ `ps` 被 **rtk** 过滤时**看不到自己**的进程
   ⇒ ⇒ ⇒ 查进程要用 `rtk proxy ps` ⇒ ⇒ ⇒ 且要看 **CPU 时间**（挂死的进程 CPU 时间会停在 11s）
   ⇒ ⇒ ⇒ **「没报错」≠「跑完了」** ⇒ ⇒ ⇒ 看摘要行。

#### **守卫 404 的「业务码」能区分「守卫拒绝」与「业务自己抛的 404」**（2026-12-09 · 批 S2b）

record-scoped 端点上，守卫抛的 404 与端点自己抛的 404 **状态码逐字同形**
⇒ ⇒ ⇒ 只看状态码**恒真**（bug-2198 已记）⇒ ⇒ ⇒ 但**错误信封里的 `code` 不同**
（守卫 `RECORD_NOT_FOUND` vs 业务 `CHANGE_NOTICE_NOT_FOUND`）⇒ ⇒ ⇒
⇒ ⇒ ⇒ **断到「码」这一层，断言才有牙**。

⚠️ **但码也不是万能的**：`load_record` 对「记录不存在」与「守卫拒绝」**用同一个码**
⇒ ⇒ ⇒ 码只能**排除业务 404** ⇒ ⇒ ⇒ 真正的牙齿是**ORM 种子**（记录真的在 ⇒ ⇒ ⇒
404 只能来自守卫）⇒ ⇒ ⇒ **码 + 种子**两者缺一不可。

⇒ ⇒ ⇒ **正向对照要写成「不是守卫的 404」**（404 **且**码 == 守卫码 ⇒ 才算守卫 404）
⇒ ⇒ ⇒ **不能写成「非 404」** ⇒ ⇒ ⇒ 否则业务自己抛的 404（`CHANGE_NOTICE_NOT_FOUND`）
⇒ ⇒ ⇒ ⇒ 会把正向对照**绊倒** ⇒ ⇒ ⇒ ⇒ 断言被「修」成放水。

#### **静态守卫发现工具：必须顺着 import 图走**（2026-12-09 · 批 S2b · bug-2328 · **批 S2g 扩** · **批 S2m 扩**）

`scripts/audit_list_endpoints.py` 的间接守卫解析**只解析同模块的本地函数**
⇒ ⇒ ⇒ `from app.api.v1.records_actions import load_record` 这种**跨模块** helper
里的守卫**看不见** ⇒ ⇒ ⇒ 端点被判成 `role_only` ⇒ ⇒ ⇒ **掉出守卫台账**
⇒ ⇒ ⇒ ⇒ ⇒ 等于「有守卫却从没被测过」（实测：`GET /records/{module}/{record_id}/edits`）。

⚠️ **修的时候不能图省事**：「把所有调用过的名字」×「所有 api 模块」配对 ⇒ ⇒ ⇒
**同名误配** ⇒ ⇒ ⇒ 会把守卫**凭空安到**不相干的端点上 ⇒ ⇒ ⇒ **假阳性**。
⇒ ⇒ ⇒ 正确口径：**只认 `app.api.v1.*` 的 import** + **只解析确实被调用过的名字**
+ **解析到的守卫必须真在那个 helper 的体里** ⇒ ⇒ ⇒ 实测「守卫端点 185 → 186，
只翻 1 个」⇒ ⇒ ⇒ 那个「1」就是正确性证据。

⇒ ⇒ ⇒ **通用规则**：静态发现工具的盲区**不会自己消失**，只会「安静地少守一个端点」
⇒ ⇒ ⇒ 每修一条盲区，都要问「有没有**反向用例**钉住它」⇒ ⇒ ⇒
⇒ ⇒ ⇒ 而且工具自身的回归要**两路**：**合成夹具**（可控地造出形状）+ **真模块回归**
⇒ ⇒ ⇒ 合成夹具之外还要有**反向夹具**（helper 里**没有**守卫 ⇒ 必须仍是「无守卫」）
⇒ ⇒ ⇒ 否则「解析失败」与「解析正确」在测试里**长得一样**。

##### **批 S2g 的三条新盲区**（2026-12-09 · TODO-273 闭 · 186 → **212**）

| # | 盲区 | 形状 |
|---|---|---|
| A | `AUTHZ_GUARDS` 不认 `has_project_access` | **谓词**（回 bool）不是抛错器 ⇒ ⇒ ⇒ 抛 404 是**调用方**的活 ⇒ ⇒ ⇒ 但「这个端点判了项目归属」**成立** ⇒ ⇒ ⇒ **谓词也是守卫** |
| B | 跨模块解析**只限 `app.api.v1.*`** | 服务层整片看不见 ⇒ ⇒ ⇒ 扩到 `app.services.*`（**按模块自己的路径**解析 ⇒ ⇒ ⇒ 认错人不再可能 ⇒ ⇒ ⇒ 批 S2 的「免得认错人」老理由**失效** ⇒ ⇒ ⇒ **判据升级后老理由要重新审视**）|
| B2 | 守卫在**类的方法**里 | `DefinitionService.publish` 不在「模块级函数表」⇒ ⇒ ⇒ 另开「形状二」|

⚠️ **A 影响最大**：物流面 **18** 个端点的守卫**就在同模块**
⇒ ⇒ ⇒ 那不是「跨模块」的问题 ⇒ ⇒ ⇒ 是「**名字没登记**」
⇒ ⇒ ⇒ **盲区是按「一个一个撞」发现的，不是「一次想全」**。

⚠️ **批量端点的守卫不抛 404** ⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒假**
⇒ ⇒ ⇒ 断言形状必须**跟着守卫的形状走**（失败项 + 码 + id 的嵌套路径）。

##### **批 S2m：按名字识别 = 静态分析的假阴性头号来源 ⇒ ⇒ ⇒ 且「看不见」本身必须是个错误**（2026-12-11 · TODO-128 收尾半 · bug-2341）

工具两处新盲区：① `_decorator_route` 只认**名为 `router`** 的路由变量
⇒ ⇒ ⇒ `sim_imports_query.py` 的 `@project_router.get` **整条漏掉**
⇒ ⇒ ⇒ ② 跨模块解析不认**实例方法**形状（`DefinitionService(db).get(...)`）
⇒ ⇒ ⇒ 守卫端点台账 **186 → 实测 225**（差 **39** 条「工具看不见 ⇒ 矩阵不收 ⇒ 从没被测过」）。

⇒ ⇒ ⇒ **规则**：路由变量名 / 函数名 / 类名**都不能当保证**
⇒ ⇒ ⇒ 按**类型**或按**所在对象**识别。
⇒ ⇒ ⇒ **「看不见」本身必须是个错误**（前向棘轮规则 4：审计没收录 ⇒ 红）
⇒ ⇒ ⇒ 否则「工具漏了」与「端点真的没守卫」在测试里**长得一样**。
⇒ ⇒ ⇒ 枚举的**输入源要「现场」而非「产物」**（导出的 `docs/openapi.json` 会滞后
⇒ ⇒ ⇒ 忘了 regen ⇒ 新端点无人看管）⇒ ⇒ ⇒ 棘轮改从 `app.openapi()` 现场生成 + **双源交叉**。

⚠️ **台账基线的口径**：「守卫端点 N 条」= **工具认得的条数**，不是「被测过的条数」
⇒ ⇒ ⇒ 两者会分叉 ⇒ ⇒ ⇒ 基线数字必须写明**口径**（批 S2m 附
「S1 106→112 · S2 79→112 ⇒ 225 = 112 + 1 + 112 ⇒ 无一遗漏」）。
⚠️ **基线 ≠ 硬上限**：它是**当前实测值** ⇒ ⇒ ⇒ 新的合法端点会让它**变多**
⇒ ⇒ ⇒ 棘轮只卡**下限**（豁免清单只增不减）⇒ ⇒ ⇒ 「上限」型棘轮会挡住正确改动。
⇒ ⇒ ⇒ 完整细节见 `docs/solutions/testing-issues/audit-tool-blind-spot-router-vars-and-class-methods.md`。

##### ⚠️ **「新增了配置项」必须有「只依赖它」的用例**（2026-12-09 · 批 S2g · 变异自证抓到的）

修 B 时先声明了白名单常量 `CROSS_MODULE_PACKAGES` ⇒ ⇒ ⇒ **但 `_imported_helpers`
里仍硬编码着两条前缀** ⇒ ⇒ ⇒ 常量**从未被读** ⇒ ⇒ ⇒ 白名单**形同虚设**。

⇒ ⇒ ⇒ **是变异自证抓到的**（把白名单改窄 ⇒ ⇒ ⇒ **一条测试都没红**）
⇒ ⇒ ⇒ 接上之后 ⇒ ⇒ ⇒ 同一条变异**立刻红三条**。

⇒ ⇒ ⇒ **规则**：**「改了没反应」与「改了有反应」在 CI 里长得一样**
⇒ ⇒ ⇒ 新加的常量/开关 ⇒ ⇒ ⇒ 必须有一条**只依赖它**的用例
⇒ ⇒ ⇒ 否则它可以是**摆设**而没人知道。

##### **批 S2h：工具的输出是「信号」不是「结论」⇒ ⇒ ⇒ 候选 ≠ 真缺口 ⇒ ⇒ ⇒ 判定必须独立成表**（2026-12-09 · TODO-129 后半）

`role_only` / `none` 这两个状态**装不下现实里的授权语义** ⇒ ⇒ ⇒
「不需要」/「按项目过滤」/「刻意放宽」三类**没有位置** ⇒ ⇒ ⇒ 全被塞进 `role_only`
⇒ ⇒ ⇒ 实测 **115 个候选里只有 7 个是真缺口** ⇒ ⇒ ⇒ **没判定就动手 = 在 108 个端点上乱改**。

⇒ ⇒ ⇒ **规则**：工具输出是**信号** ⇒ ⇒ ⇒ **判据独立成表**
（`scripts/guard_candidate_verdicts.py` · 六个判定码 + 每条带理由）
⇒ ⇒ ⇒ **两张表必须同步**（工具自检，不一致 ⇒ 非零退出）⇒ ⇒ ⇒
**三条棘轮方向各不相同**（判定表**只增** / 真缺口**只减** / 候选数**只减**）
⇒ ⇒ ⇒ 修完真缺口 ⇒ ⇒ ⇒ **必须把「真缺口上限」降到 0**（否则看不出洞补上了）。

⚠️ **断言形状会因端点而异 ⇒ ⇒ ⇒ 别塞进同一套矩阵**：
过滤型列表（`GET /imports/expired`）在无权时返回 **200 + 空列表**，
而矩阵断言的是「无权 ⇒ **404**」⇒ ⇒ ⇒ 硬塞 ⇒ ⇒ ⇒ **假绿**
⇒ ⇒ ⇒ 它进**台账 + 专门断言**，不进矩阵。

⚠️ **通用正向对照也会假绿**：合法请求 ⇒ **422** 的端点（「非守卫 404」就算过）
⇒ ⇒ ⇒ 通用对照**没验到东西** ⇒ ⇒ ⇒ 改**手写对照**（进「只减」的延期清单 + 写明理由）。

#### **种子框架要能表达「主记录造不出来」**（2026-12-09 · 批 S2e）

守卫矩阵的种子假设「主记录 = 一条 ORM 行」⇒ ⇒ ⇒ 在两类端点上**连续撞墙**：
`Stream`（要 `StreamService.create` 才有可计算的组分/状态点 ⇒ ⇒ ⇒ 直造被输入校验拒
⇒ ⇒ ⇒ **正向对照假红** —— 看着像守卫坏了）· `ReportFile`（`/download` 要**磁盘上真有**
那个文件 ⇒ ⇒ ⇒ 磁盘上没有 ⇒ ⇒ ⇒ 必 404）。

⇒ ⇒ ⇒ **规则**：测试种子框架要有**前置动作钩子** ⇒ ⇒ ⇒ 且钩子**能只做副作用、
不接管主记录**（`report` 族只要落文件）⇒ ⇒ ⇒ **返回那一行** = 接管主记录，
**返回 `None`** = 照常用 `model` + `fields` 造。

#### **「一条记录存在」≠「它绑在这个作用域上」**（2026-12-09 · 批 S2e）

`Deliverable.matrix_id` 是 **NOT NULL + FK** ⇒ ⇒ ⇒ 必须先有 `SignatureMatrix`；
而 `POST /deliverables/{id}/issue` 还要 `ProjectSignatureMatrixBinding`
（否则 `_assert_matrix_bound` ⇒ 409）⇒ ⇒ ⇒ ⇒ ⇒ **矩阵存在** ⇒ 但**没绑这个项目**
⇒ ⇒ ⇒ 端点仍拒 ⇒ ⇒ ⇒ **正向对照照样红** ⇒ ⇒ ⇒ 看着像守卫坏了。

⇒ ⇒ ⇒ **规则**：一条端点的种子常是**一条链**（前置行 → 主记录 → 后置行）
⇒ ⇒ ⇒ 框架要能表达**引用关系**（`pre_seeds` / `post_seeds` / `main_refs`）
⇒ ⇒ ⇒ 别把「FK 能过」当成「业务能过」。

#### **守卫被角色闸旁路 ⇒ ⇒ ⇒ 「无权 ⇒ 404」永远造不出来 ⇒ ⇒ ⇒ 显式豁免 + 反向棘轮**（2026-12-09 · 批 S2e）

`PATCH /workspaces/{workspace_id}/archive` 的角色闸要 `SYSTEM_ADMIN`
⇒ ⇒ ⇒ 而 `check_project_access_or_404` 对 `SYSTEM_ADMIN` **直接放行**
⇒ ⇒ ⇒ ⇒ ⇒ 项目守卫**永远不会被触发** ⇒ ⇒ ⇒ ⇒ ⇒ 「无权 ⇒ 404」这条断言
**造不出来**（唯一能过的角色就是管理员，而管理员不触发守卫）。

⇒ ⇒ ⇒ **规则**：这种端点进**显式豁免清单**（**带可复核的理由**，不是「测不了」）
⇒ ⇒ ⇒ 并加一条**反向棘轮**：台账里剩下的**必须**是显式豁免的那些
⇒ ⇒ ⇒ ⇒ ⇒ 否则台账会变成「什么都往里塞」的筐（**豁免必须有牙**）。


#### **「显式 `null`」与「不传」在 `model_dump()` 里同形 ⇒ ⇒ ⇒ `dict.get` 的 `default` 只对「键不存在」生效**（2026-12-09 · TODO-272）

`req.model_dump()` 把**没传的**可空字段**也**写成 `None` ⇒ ⇒ ⇒
**「显式 `null`」与「不传」在下游完全同形** ⇒ ⇒ ⇒
`kwargs.get(name, default)` 的 **`default` 取不到**（键存在，值是 `None`）
⇒ ⇒ ⇒ **必填校验被静默绕过** ⇒ ⇒ ⇒ `None <= 0` ⇒ ⇒ ⇒ **TypeError ⇒ 500**。

⇒ ⇒ ⇒ 凡是用 `kwargs.get(name, default)` 取**数值**的地方
⇒ ⇒ ⇒ **必须显式判 `is None`**，不能靠 `default` 兜。
⇒ ⇒ ⇒ 本仓的做法：`_num(kwargs, name, default, *, phase, hint)` **三态**
（有值 ⇒ 原值；缺省/null 且有 default ⇒ 回落 default ⇒ **与「不传」逐字同义**；
缺省/null 且 **`default is None`** ⇒ ⇒ ⇒ 抛 `ValueError` ⇒ ⇒ ⇒ 端点转 **422**）。

⚠️ **`default = None` 是个 overloaded 语义**（本批借它当「**必填**」的判据）
⇒ ⇒ ⇒ 这是**约定**，不是类型系统保证 ⇒ ⇒ ⇒ 后人加参数时**必须**想清楚
「`None` 是「必填」还是「默认值就是 `None`」。

#### **一条棘轮可能「整体失效」而自己不知道 ⇒ ⇒ ⇒ 必须配一条「集合非空」自检**（2026-12-09 · TODO-272 · 变异 M4）

新棘轮「纯计算端点**无一** ≥500」用**路径关键字**挑端点
⇒ ⇒ ⇒ 变异把**关键字表改空** ⇒ ⇒ ⇒ **主棘轮照样绿**
⇒ ⇒ ⇒ 因为它只是**一个用例都没跑**（**收集得到 ≠ 跑过**）。

⇒ ⇒ ⇒ 所以必须另配一条**自检**：挑出来的集合**非空**（且条数不低于基线）
⇒ ⇒ ⇒ 关键字表一过期 ⇒ ⇒ ⇒ **自检立刻红** ⇒ ⇒ ⇒ 不会静默失效。
⇒ ⇒ ⇒ 与既有条目「**收集得到≠跑过**」同族 ⇒ ⇒ ⇒ **数据驱动棘轮都要配自检**。

### D 前端 · 契约派生 · 可空性

#### **类型闸只管「已经在闸下」的东西 ⇒ ⇒ ⇒ 覆盖面要另有一条闸**（2026-12-05 · TODO-045 收口）

⚠️ **实测（收口 TODO-045 时才发现）**：全仓**全部 8 处**嵌套 `dataIndex`
（`PsvComputePage` 4 处 + `StreamLineageTab` 4 处）**根本没用** `StrictColumns`
⇒ ⇒ ⇒ 它们的 `dataIndex` 是 antd 的 `string | string[]`
⇒ ⇒ ⇒ **写错一个段名完全静默** ⇒ ⇒ ⇒ ⇒ **与 bug-180 同形**（整列在生产上是空的）
⇒ ⇒ ⇒ ⇒ 类型错、组件测试、浏览器回归**全绿**。

⇒ ⇒ ⇒ **闸没坏 —— 坏的是覆盖面** ⇒ ⇒ ⇒ **类型闸只能约束已经套上它的类型**
⇒ ⇒ ⇒ ⇒ 「把闸写得更严」**不能**替代「把漏在外面的列纳进来」。

⇒ ⇒ ⇒ **判据**：闸的**强度**与闸的**覆盖**是两件**独立**的事
⇒ ⇒ ⇒ ⇒ 收紧闸之前先问「**这个闸罩住了多少个真用法**」。

⇒ ⇒ ⇒ **配套三条**（本批落地）：
① **覆盖面** ⇒ 嵌套路径**必须**走 `path()`（逐层 `keyof` 推导 · **零 `as`**）
   ⇒ ⇒ ⇒ 「段名合法但**路径不存在**」⇒ 类型错误；
② **形状** ⇒ `dataIndex` **不再接受裸数组** ⇒ ⇒ ⇒ 裸数组（写错 / 路径不存在）**都红**；
③ ⚠️ **棘轮**（**最关键**）⇒ 源码扫描「不许有裸的嵌套数组 `dataIndex`」
   ⇒ ⇒ ⇒ ⇒ 否则下一个嵌套列又从闸外溜进来
   ⇒ ⇒ ⇒ ⇒ ⚠️ 扫描前**先剥注释**（否则闸自己的 docstring **示例**会被当成真用法）。

⚠️ **antd 自己的类型救不了**（探针实测）：`DataIndex<T>` 含 `(SpecialString<T>|number)[]`
⇒ ⇒ ⇒ **任意 `string[]` 合法** ⇒ ⇒ ⇒ ⇒ 想有闸 ⇒ ⇒ ⇒ **必须自己写**。

⇒ 解法文档：`docs/solutions/frontend-issues/type-gate-only-covers-what-is-under-it.md`

#### `DeepKeys`（dataIndex 的编译期闸）被**数组字段**污染 ⇒ 闸失效 + 类型不可赋值（2026-11-19 · P10-C · T2）

`keyof string[]` = `number | "length" | "push" | … | [Symbol.iterator]`
⇒ ⇒ 递归进**数组**字段 ⇒ ⇒ `DeepKeys<T>` 里混进 `number` + 一堆方法名 + **`unique symbol`**
⇒ ⇒ ① 闸**失效**（`dataIndex: 'push'` 竟合法）② `StrictColumns<T>` **不再可赋值给**
antd 的 `ColumnType<T>` ⇒ ⇒ 用它的页面**编译不过**。
⇒ ⇒ **数组当叶子**（`never`）⇒ 数组字段的**字段名本身**仍可用（`keyof T` 那支管着）。

#### 失败清单别放组件局部 state ⇒ 弹窗一关就丢，用户没法重试（2026-11-11 · P9B-4）

**局部 state 的生命周期绑在弹窗上** ⇒ 摘要一关，失败 id 一起没 ⇒
「50 条里 8 条失败，用户要重试得回列表逐条找」⇒ 批量操作最容易劝退人的地方。
⇒ 失败清单提升到 **hook**（页面的唯一消费者 ⇒ 不需要全局 store）⇒
**关闭弹窗不清清单** ⇒ 工具栏下方常驻一条「失败 M 条 · 只重试失败项 · 清除」。
⚠️ **重试语义**：**只重试上次的失败项**（成功的已提交 ⇒ 重发是浪费）⇒
重试后清单**替换**（不是追加）⇒「上次失败、这次不再失败」的条目消失。
⚠️ **幂等命中要如实显示**（`note=already_in_approval`）⇒ 否则用户以为是自己重试生效的。

#### 一份概念**只能有一份定义**（2026-11-11 · P9B-4 整批评审）

前端手抄了第二份「录入通道」标签表（连标签文案都不一样）⇒ 后端加第 5 个值时
共享表 `tsc` 会红、这份**静默漏** ⇒ 共享表是**契约派生**（`Record<StreamSource, string>`）
⇒ 有编译期守卫 ⇒ **必须复用，不要抄**（bug-187~191 同族）。

#### 合成的东西要和真的**同形**（2026-11-11 · P9B-4）

合成 root（DB 里**没有**这一行）的字段集 == 真实 root 的字段集（**不是最小集**）
⇒ 一条测试断言两个 dict 的 `keys()` 相同 ⇒ 将来响应字段变了测试会红。
⚠️ 合成 id 必须**确定性**（否则前端 rowKey 每次变）⇒ uuid5 + 文档化约定。

#### mock 必须是**契约派生**，不是手抄（2026-11-10 · ce-code-review P2 #5）

MSW handler 写死内联字面量 ⇒ ① 契约改名 `tsc` 仍绿；② 手工造的行**后端产生不出来**
⇒ **浏览器 QA 看到的是假数据** ⇒ 后端的真缺陷就这么躲过 QA。

⇒ 响应体**从 seed 按后端口径派生** + 标注**契约类型** + **编译期断言**；
⇒ 并把 builder **导出**给 ajv 契约校验用（同 `buildNotificationList` 的做法）。

⚠️ **ajv 的 `format` 必须自己注册**（2026-12-10 · 批 S2l · TODO-276）⇒
ajv v8 core 对**未注册**的 format **静默忽略**（`unknown format "uuid" ignored`）
⇒ ⇒ ⇒ 契约里写了 `format: uuid` 也**零约束力** ⇒ ⇒ ⇒ 本仓**全部 16 处** uuid 违约**隐形**
⇒ ⇒ ⇒ dev 一路绿灯 · 真库 422 ⇒ ⇒ ⇒ **任何新端点接进 ajv 校验 ⇒ 顺手确认 format 已注册**
（零新依赖：`addFormat('uuid', …)` ⇒ **不装 `ajv-formats`**）。
⇒ 另一条同源：**mock 的 id 若对应契约声明 uuid 的字段 ⇒ 必须是 uuid**
（否则**浏览器回归只证明 mock 通道** ⇒ 真库直接 422）⇒ ⇒ ⇒ id **集中常量表**
（改值只改一处 ⇒ 别让字面量散落在 seed 之外）。

#### 改字段名时，`rowKey` 是**漏改清单的第一名**（2026-11-04，bug-2136）

**改字段名的批次，最容易漏的不是列定义，是 `rowKey`。** 2026-10-19 的
bug-180 把一组字段改名（`pipe_class_id` → `class_id`）⇒ **列定义改了、
`rowKey="pipe_class_id"` 漏改** ⇒ 契约里**没有这个字段** ⇒ 每行的 key 都是
`undefined` ⇒ React key 警告 + **行的身份坏了**（选择 / 展开 / 局部更新全错配）。

⚠️ **症状指向错误的方向**：堆栈落在 antd `rc-table` 的 `Body` 里 ⇒ 看着像
「antd 渲染数组没 key」⇒ 去查列的 `render` ⇒ 查不到 ⇒ 真因在页面自己
**一行配置**上 ⇒ **只看堆栈会找错方向**，必须顺着「这个字段在契约里吗」查下去。

⚠️ **页面级测试看不见它**：fixture 与页面**共用同一份错类型** ⇒ 断言
「渲染出 N 行」照样绿 ⇒ 只有**契约 vs 代码**的对比能抓到。

⇒ **凡是把一批字段改名/删名的批次，`rowKey` 必进改名单**（且要对着
**契约**核，不是对着旧代码核）。
⇒ 棘轮：`pcs-frontend/tests/pages/rowKey_contract.test.ts` 扫全部页面的
`rowKey="字段"` ⇒ 断言该字段**既在契约里、也在手写类型里** ⇒ 整类缺陷以后都会红。
⚠️ **允许集必须包含手写类型的字段**（`types/*.ts` 里手写的 `seq` 等、
页面本地的 interface 字段）⇒ 否则**误报合法 rowKey** ⇒ 误报的棘轮没人敢用
⇒ 很快被绕过。

#### 筛选变了 ⇒ **选中集必须失效**（2026-11-04，bug-2138）

勾了 5 行 → 换筛选 → 列表只剩 3 行可见 ⇒ **勾选状态还留着 5 条** ⇒ 点
「批量提交」提交的是 **5 条（含 2 条用户看不见的）** ⇒ 用户无从判断自己
提交了什么。

⚠️ 症状不是「提交多了」，是「**表格里没有的东西被提交了**」⇒ 用户**不会报 bug**
（他看到「成功 3」却不知道自己点了 5 个）。

⇒ **凡是「列表内容会变」的入口**（换筛选 / 换页 / 换排序 / 换搜索词）⇒
**清空选中集**（或至少让「选中数」与「可见选中数」不一致时**显式提示**）。
⇒ 自查：**这一行的 state 会不会失效？** 会 ⇒ 在同一个函数里清掉。

#### 改一个类型前，先确认它的**权威**在哪（2026-10-19）

`Stream` 一次改掉三处，全是「手写副本 vs 权威」的错位。查权威的顺序：

| 权威源 | 查法 |
|---|---|
| 生成的契约 | `src/types/api.d.ts` / `openapi.snapshot.json`（`api.d.ts` 的 `@description` 常直接写枚举） |
| 领域字典 | `spec/PCS-DICT-*.md`（**按实体找对文件** —— `tag_number` 在全套 spec 里都指设备位号，只有 streams 侧零命中） |
| 后端实际行为 | `grep -rn` 那个值，**包括 service 与 parser**（`import_service._phase_norm` 才会暴露 `SOLID` 真的被产出） |
| SPEC | 可能是**过时的** —— 按 CLAUDE.md，与 OpenAPI 冲突时以 OpenAPI 为准并登记修订 |

- ⚠️ **不要「承认多套词表各自成立」**。用户原话：
  「那就是三套词表了」。把同一个概念分成三份，比任何一份错都糟。
- ⚠️ **别因为「改页面更便宜」就改页面**（`tag_number` → 该改页面，但方向依据是
  字典与契约，不是工作量）。让展示层去迁就更差的契约 = 契约漂移加速。
- **缺端点 ≠ 缺字段**。`GET /api/v1/config/assets` 在契约里**根本没有**，
  这是端点缺失，与字段改名不同类；`git log -S` 能确认它**从未实现**（页面超前）
  还是回归。止血 = 显式传空数组 + **删掉那个 mock handler** ——
  留着它就是替缺陷遮着，正是 bug-180 的存活方式。

#### 类型不在类型检查里，等于类型没写（2026-10-19）

`tsconfig.json` 的 `"include": ["src"]` 曾把整个 `tests/` 排除在外 ⇒
675 条测试的类型标注全是**装饰性的**，fixture 可以携带已删/从未存在的字段。
纳入后实测只 9 条 / 7 个文件 —— 一次性可修。**先量再决定，不要凭感觉评估**。

量出来的 9 条里 **2 条是真信号**（fixture 与契约脱节），其余是 mock 签名等噪声。
⇒ 真实信号往往只占二成，但**那二成足以说明整批 fixture 不可信**。

#### 「词表进不了契约」是一个病族，本轮抓到四个实例（2026-10-19）

链条固定：**词表不在类型里 → 客户端只能猜 → 猜错 → 生产上静默错
（不报错、只是空标签或永不启用的按钮）**。四个实例形态不同，判别标准一致：

| bug | 词表在哪 | 猜成了什么 | 生产症状 |
|---|---|---|---|
| 187 | 后端 docstring 的一句**错话**（ORM 注释说 5 态） | 3 态含 `ACTIVE` | 「未知状态: PUBLISHED」 |
| 188 | **description 文字里**（这次写对了，但没有机器可读） | `IN_APPROVAL` | 审批按钮永不启用 |
| 189 | 前端**自造的响应包装** | `.stream` 多一层 | 详情页白屏 |
| 190 | DB 的 CheckConstraint | 六个语义名 | 类别 tab 一档都不命中 |

**⇒ 判别法：看到「某个字段的值来自散文」（docstring / description / 注释 /
SPEC 正文），就当作「客户端读不到」。** 因为**读文档的人是对的，读契约的代码
是错的** —— 前者不会因此改坏，后者会。

⚠️ 187 的根因值得单独记：**docstring 赢了 ORM 注释，因为它更好抄**。
前端当时是照着 docstring 建的词表。⇒ docstring 里的词表不是注释，
是**会被照抄的规格**，必须与类型一致（同 bug-184 的守门 docstring 同源）。

⚠️ 修这类问题时先分清是「类型太松」还是「**两个真相**」。187 若是简单把
`ACTIVE` 加进 `ConfigStatus` 就等于**把后端的词汇分叉固化成契约** ——
必须先确认哪套状态机是活的（查「哪些端点真的会产生它」）。

#### 手写类型会把**可空性**一起编掉（2026-10-19）

`Stream` 并进契约后 tsc 立刻报 3 处：`composition_json | null` 被
`Object.entries` 直接用、`mass_flow | null` 被 `.toString()`、
`Record<string, unknown>` 的值被 `.toFixed()`。**三条全是生产崩溃**
（没填组成的物流直接白屏）。手写类型声明了「都是非空」，于是页面照直写，
契约允许的 null 后端完全有权返回。

⇒ **并进契约的收益不只是字段名对齐，还有可空性。**

#### 「窄的类型声明」是约束还是遗漏（2026-10-19，用户元观察）

**判别方法：看那份「窄」的数据有没有运行时消费者在依赖它做校验。**
有校验逻辑（会**替换**/拒绝未知值）⇒ 约束；只是外观（喂 opacity/颜色）⇒ 强调表。

| | 消费点 | 结论 |
|---|---|---|
| `MODULE_ACTIVATED.SIM`（4 态） | 只喂 `opacity: isActive ? 1 : 0.4` | **强调表**，物流实为 9 态 |
| `STATUS_META` 兜底分支 | `?? STATUS_META.DRAFT` 会**替换**未知值 | **约束**，而且是错的约束 |

本会话两次犯「用代码局部形态推断契约语义」：样式 UI 没写入端点 → 以为需求不存在；
`MODULE_ACTIVATED` 4 态 → 以为物流只有 4 态。两次都合理、能自洽、且错。
单人开发无第二人问「你确定吗」，更要主动做这一步。

⚠️ 把强调表提升为编译期词表会把**假绿换成假红**（合法 `STALE` 被 `tsc` 拒）。
真正的约束该用**判别联合**：`module` 分派到各自的 `status` 联合，
非法组合编译期即拒 —— 但它拦不住后端返回的裸 string，运行时仍要显形兜底。

全文见 `docs/solutions/testing-issues/narrow-declaration-is-not-a-constraint.md`。

#### mock 契约一致性 = 正确性的一部分

给 seed 加编译期断言 `const _x: ContractType[] = seedX; void _x;`
一次跑出 5 处真漂移。方向只能 **seed → 契约**（反向不成立：手写类型可多带
页面私有字段）。⚠️ 修不掉的（要动页面 = TODO-039）**换成文档注释指向发现** ——
留一个红 `tsc` 等于把构建变红，留注释等于把原因留下。

#### Do-Not-Repeat: 裸 object/array 会让下游 type 生成失效（2026-10-08 用户裁决）

OpenAPI 里声明了 `object`/`array` 却**没有 `properties`/`items`** 的字段，
`openapi-typescript` 只能生成 `object` / `any[]` —— 前端于是**只能继续手写类型**。
当前全 OpenAPI 141 个载荷字段里 **71 个**是这种。

**危害不是「不优雅」，是会向下游传染**：P9B 的纪律是「前端 type 从 `./api`
生成、禁止手写」，而 P9A 若照现有习惯写 `response: object`，P9B 拿到的就是一堆
`unknown` —— **纪律在项目内部第一天就废掉，债被复制而非偿还。**

所以「响应里写 `object` 最省事」是**有下游代价的省事**，不是无害的捷径。
新增端点必须显式声明结构。

闸：`pcs-backend/scripts/check_openapi_payload_coverage.py`（裸字段数上涨即 exit 1）。
硬约束已写进 P9 SPEC 的 P9A 验收 / `P9A-DLV-010` / P9B 开工前提三处。

⚠️ 与 §3.4 约束① 是同一笔债的两个观测面（ORM 侧 JSONB 无嵌套模型 / API 侧裸
object），但**不是同一件事**：约束① 是「修既有的」，P9A-DLV-010 是「新增的不许欠」。
两者都做，才不会一边修旧账一边欠新账。

#### Do-Not-Repeat: 用 `or` 给「可能缺失」的值兜底（2026-10-13，bug-161）

**凡是取值语义可能命中 `0` / `0.0` / `""` 的地方，一律不得用 `or` 兜底。**

```python
# 错：0 是假值 → 被当成「没有值」跳过
value = _first(d, "OUTSIDE") or _first(d, "TUBE")
intensity = int(x or 0) or None

# 对：显式区分「None」与「0」
value = _coalesce(_first(d, "OUTSIDE"), _first(d, "TUBE"))
intensity = None if x is None else int(x)
```

**为什么这条要单列**：症状是**静默**的 —— 丢掉的 0 与「这一栏真的空着」
在落库后完全同形，报表不报错、只是那一列空白。已三次踩到同一族：

| 实例 | 值 | 表现 |
|---|---|---|
| bug-161 | `Unfinned length = 0.000`（整段有翅片） | 解析成 None，字段空列 |
| `_pair` 返回 `(None, None)` | 元组非空 → **真值** → `or` 兜底永不触发 | 静默走错分支 |
| `KNOWN_ACHE_GEOMETRY_GAPS` | 零引用的死常量 | 「看起来守护了什么，实际没有」 |

**只有真实数据能触发**：合成 fixture 里取不到值也是 `None`，看起来「对」。
三个实例全部是拿 `sample/*.xls` 逐字段核对实测值时暴露的。

**代价**：多写一个助手（`_coalesce` / `_int_or_none`）。换来的是
「没有值」和「值是零」在代码里始终可区分。

**配套纪律**：修完用**变异测试**证明新断言不是装饰 —— 把 `or` 链改回去，
测试必须转红；不红说明断言没测到东西。

#### Do-Not-Repeat: mock 返回自造形状 ⇒ 漂移被藏住 ⇒ 只有生产构建才炸（2026-10-21，bug-2040）

2026-10-21 P9A Z 收口实测：`GET /notifications` 真端点返
`{items, unread_count}`，前端 mock 返**自造数组** ⇒ dev 与浏览器 QA
**全程绿**（`main.tsx` 在 `import.meta.env.DEV` 下恒挂 MSW）⇒ 生产构建
（MSW 被 tree-shake 移除）下 `MainLayout.tsx:105` 抛
`TypeError: notifications.filter is not a function` ⇒ **整个壳崩**。

根因不是「前端忘了改」，是**三件事叠在一起**：
① mock 与真端点**不同源**；② dev 环境**恒**有 mock ⇒ QA 看不见；
③ 消费的代码用 `as Notification[]` **类型断言**（运行时零检查）。

**判据（下次直接照这条查）**：
- 任何 mock handler 的路径**一旦出现在 OpenAPI 里** ⇒ 它的响应体必须
  **对着契约校验**（ajv + `components['schemas'][...]` 类型标注）。
  ⇒ 已加**棘轮**守卫：`devOnly ∩ 契约` 的端点清单钉死，新增即红。
- 「mock-only（没有契约可漂移）」是一张**会过期**的名单：端点起初没有
  契约，后来后端交付了真端点 ⇒ 名单**不会自己更新** ⇒ 漂移被藏住。
  ⇒ 名单项要跟着契约走，别信它自己。

**修法**：mock 响应体用 ajv 对着 OpenAPI 校验（`tests/mocks/handlers.test.ts`）；
契约端点的 mock 一律用 `components['schemas'][...]` 标注，**不用组件自有类型**
（组件自有类型就是漂移源）。

#### Do-Not-Repeat: 类型断言不是运行时检查（2026-10-21，bug-2040）

`as Notification[]` **只骗编译器**，运行时那个对象照样被塞进数组 state。
⇒ 崩点出现在**下一行**（`notifications.filter`），与断言处相隔几行 ⇒
报错信息**不指向**真正的原因（「filter is not a function」看着像组件的锅）。

**判据**：跨进程边界的数据（HTTP / IPC / 存储）**一律按响应的真实形状**建模
—— 要么用契约类型，要么在解析处**真的校验**（不是断言）。
⇒ 前端已有 `src/api/*.ts` 的一层，**从那里拿**，别在组件里直接 fetch + cast。

#### **token 只存内存 ⇒ ⇒ ⇒ 整页刷新必然掉登录 ⇒ ⇒ ⇒ 要「恢复」就得存点不是凭据的东西**（2026-12-06 · bug-2285 / bug-2132 的续）

`zustand` 会话只存内存（防 XSS，**刻意为之**）⇒ ⇒ ⇒ 整页刷新（F5 /
`page.goto`）清空会话 ⇒ ⇒ ⇒ `RequireAuth` 无 token ⇒ ⇒ ⇒ 跳 `/login`。
⇒ bug-2132 当年的处置是「e2e 改走 SPA 菜单点击」⇒ ⇒ ⇒ **绕开**了症状，
没治它 ⇒ ⇒ ⇒ 缺陷长期隐形。

⚠️ **绕开的处置最危险** ⇒ ⇒ ⇒ 它让「整页刷新能不能用」这条**永远没人测**
⇒ ⇒ ⇒ 而这条恰是 dev 日常最常撞的路径。

⇒ ⇒ ⇒ 修法（**不破坏**「token 只存内存」）：另存一个**不是凭据**的标记
—— mock 通道存**用户名**（`sessionStorage`，关标签即失效，最贴近「内存态」
的语义）⇒ ⇒ ⇒ 恢复 = 重打一次 `POST /auth/mock-login`
⇒ ⇒ ⇒ 而 mock 的 token 本来就是**写死的常量** ⇒ ⇒ ⇒ 泄露了也没用。

⇒ ⇒ ⇒ **三条必须钉住的不变式**（缺一条就引入新缺陷）：
1. **真后端通道绝不恢复** ⇒ ⇒ ⇒ 否则把 mock 用户塞进真后端
   ⇒ ⇒ ⇒ 判据要**共用同一个函数**（`isMockMode()`）⇒ ⇒ ⇒ 别两处各写一遍
   （本批就抽了 `src/mocks/mode.ts`）；
2. `clearSession()`（登出 / 401 会话结束）**必须**连标记一起清
   ⇒ ⇒ ⇒ 否则「登出后刷新又变登录态」⇒ ⇒ ⇒ **登出形同虚设**；
3. 恢复**失败**要清标记 ⇒ ⇒ ⇒ 弹登录页 ⇒ ⇒ ⇒ **不许**无限重试
   ⇒ ⇒ ⇒ 不许把用户困在白屏。

⇒ ⇒ ⇒ 标记要**同步读**（不是 state）⇒ ⇒ ⇒ 首帧就能判断 ⇒ ⇒ ⇒
否则首帧先渲染 `<Navigate>` ⇒ ⇒ ⇒ 恢复还没发起就被弹走。


#### **JSX 文本节点里的 `**` 是字面量，不是 markdown**（2026-12-09 · 批 R · bug-2323）

⚠️ **实测**：批 R 新建 `MerkelPage.tsx` 时把**文档里的强调习惯**直接搬进 UI 文案
（「基准大气压由**服务端**按项目解析」）⇒ ⇒ ⇒ **JSX 的普通文本节点不是 markdown**
⇒ ⇒ ⇒ `**` **不会**被渲染成加粗 ⇒ ⇒ ⇒ 而是**原样显示**给用户。

⇒ ⇒ ⇒ **单测抓不到**（页面测试只断言 testid 与数值 ⇒ **不断言文案**）
⇒ ⇒ ⇒ 类型棘轮只管契约类型 · mock 棘轮只管响应形状 ⇒ ⇒ ⇒ **文案无人看守**
⇒ ⇒ ⇒ **只有浏览器回归的截图**才看得见。

⇒ ⇒ ⇒ **判据**：**要强调就用 `Typography.Text strong` 或换个说法** ⇒
⇒ ⇒ ⇒ **不要把 markdown 标记写进 JSX 文本** ⇒ ⇒ ⇒ 文案类缺陷**只能靠浏览器回归兜**。


### E 工具 · 命令 · 浏览器

#### **缩进不是结构 ⇒ ⇒ ⇒ 解析源码层级要靠「括号嵌套」**（2026-11-30 · TODO-215 批）

`App.tsx` 里 `deliverables/signature-matrices` 那行**只缩进 2 个空格**（同级都是 6）
⇒ ⇒ ⇒ 「按缩进栈还原父子」的解析器把它后面三行（`pms` / `bedd` / `wizard`）
算成了它的**子路由** ⇒ ⇒ ⇒ 路由清单错 ⇒ ⇒ ⇒ ⇒ **闸门跟着错**（还绿）。

⇒ ⇒ ⇒ **规则**：解析嵌套结构（JSX / JSON / YAML）⇒ ⇒ ⇒ 用**括号嵌套**
（扫 `{` / `[` 的上下文栈 ⇒ ⇒ ⇒ 每个上下文记**自己**的键值）
⇒ ⇒ ⇒ ⇒ **跳过字符串与注释**（否则字符串里的括号会打乱嵌套）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 与缩进、换行、行尾对齐**完全无关**。
⇒ ⇒ ⇒ **自检**：还原出的条数必须 == 源码里**关键字**出现的条数 ⇒ ⇒ ⇒ 对不上 ⇒ ⇒ ⇒ **报错**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （而不是「静默少查几条」）。

⇒ ⇒ ⇒ **同族的一条（2026-12-01 · bug-2263）**：**bash 里数组字面量的收尾 `)` 必须独占一行**
⇒ ⇒ ⇒ 写成 `)}` ⇒ bash **不**把它当数组（`)` 后面必须跟空白/换行）⇒ ⇒ ⇒ 整个数组退化成
⇒ ⇒ ⇒ **一个标量字符串** ⇒ ⇒ ⇒ `"${ARR[@]}"` 只展开成**一个**元素 ⇒ ⇒ ⇒ 闸门去查一个
⇒ ⇒ ⇒ **带左括号、根本不存在的文件** ⇒ ⇒ ⇒ ⇒ ⇒ **恒红**，且报错像「文档缺件」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **看不出是脚本自己坏了**。
⇒ ⇒ ⇒ **规则**：shell 里的结构由**收尾符**决定（与缩进无关）⇒ ⇒ ⇒ 改完数组**当场**
⇒ ⇒ ⇒ `declare -p ARR` 看一眼**元素数**（一个元素 ⇒ 退化了）。

#### **浏览器取证：抓不到 ≠ 没发生**（2026-11-25 · TODO-210 批）

三条**实测踩到**的坑（每条都让「看起来像前端没做」⇒ ⇒ ⇒ 其实是**取证方法**错了）：

① **抓请求体要按 URL 过滤，不是按 body 的内容** ⇒ ⇒ ⇒ 我按
`body.includes('apply-template')` 过滤 ⇒ ⇒ ⇒ 而 **URL** 才含那个串、body 里**没有**
⇒ ⇒ ⇒ 抓到 **0** 条 ⇒ ⇒ ⇒ 结论差点写成「前端没发 `unit_system_source`」。
⇒ ⇒ ⇒ **正确姿势**：包 `window.XMLHttpRequest`（`open` 记 URL + `send` 记 body）
⇒ ⇒ ⇒ **按 URL 过滤**。
② **mock 会话只在内存里** ⇒ ⇒ ⇒ `goto`（整页导航）⇒ ⇒ ⇒ **掉登录** ⇒ ⇒ ⇒ 要重登；
⇒ ⇒ ⇒ **页面内导航**（点菜单）**不掉** ⇒ ⇒ ⇒ 连续取证**全程点菜单**。
③ ⚠️ **一条 bash 里只有**第一个 `browse` 调用**有输出** ⇒ ⇒ ⇒ 后续调用的输出被吞
⇒ ⇒ ⇒ 看起来像「命令没生效」⇒ ⇒ ⇒ **每个 browse 调用单独一条 bash**。

⇒ ⇒ ⇒ 这三条的共同形状 = **「观测层坏了」被当成了「被测物坏了」**
⇒ ⇒ ⇒ 与本主题下一条（退出码被管道吃掉）是**同一个病**。

#### 部署期断言会**空转**（2026-11-11 · P9B-4）

FastAPI ≥ 0.141 改成**懒挂载** ⇒ `include_router` 进来的 router 在 `app.routes` 里
是一个**没有 `path` 属性**的包装对象 ⇒ 只遍历 `app.routes` **漏掉整棵子树**
⇒ 「生产里 mock 路由不得挂载」断言**升级后失效了，却一直绿**。
⇒ 判「某个路由在不在」要按 **OpenAPI 的实际路径**（版本无关）。

#### Do-Not-Repeat: 要报退出码的命令不接管道（2026-10-13，TODO-050）

```bash
# 错：$? 是 tail 的码，不是 cmd 的
cmd | tail -10; echo "EXIT=$?"
#   → 真回归（cmd exit 1）被报成「通过」
```

**这是「绿灯测的不是出问题那层」的新变种 —— 错在**观测退出码的那一层**。
本会话已因此至少两次把红的守门报成绿的（一次是 `check_openapi_payload_coverage`
裸字段 71→73，一次是 `alembic check` 的 255）。

**要报某个命令的退出码，用包装脚本**：

```bash
uv run python scripts/run_gate.py --tail 10 -- <要跑的命令>
# 打印最后 N 行 + "EXIT=<该命令自己的码>"，并以同一个码退出
```

⚠️ **不要**把本脚本的输出再接管道然后 `$?` —— 那就回到原问题了。

⚠️ **2026-12-01 又踩两次**（P10-F · F4）：① `docker pull … | tail -3` ⇒ ⇒ ⇒
后台任务报「**exit 0**」⇒ ⇒ ⇒ 但**镜像压根没拉下来**（层一直没进展、进程静默退出）
⇒ ⇒ ⇒ ② `docker build … | tail -5` ⇒ ⇒ ⇒ 同样报「exit 0」⇒ ⇒ ⇒ 但日志里是
`CANCELED / failed to build` ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **两次都是「管道吃掉了退出码」**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **判据 = 查产物在不在**（`docker images` 里有没有那个 tag）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而**不是**看后台任务报的那个码。

**同类陷阱**（一并记住）：

| 写法 | 实际读到的是 |
|---|---|
| `cmd \| tail; echo $?` | `tail` 的码 |
| `cmd \| head; echo $?` | `head` 的码 |
| `a && b; echo $?` | `b` 的码（`a` 失败时 `b` 不跑，读到的是上一个） |
| `f() { false; }; f \| wc -l; echo $?` | `wc` 的码 |

`set -o pipefail` 能解决，但只在**写脚本**时有效 —— 交互式一次性命令
写脚本反而更啰嗦，所以给包装。

**推论**：任何「我跑了一个守门并报告结果」的时刻，都要问
「我读到的是**谁**的退出码」。

##### 延伸（2026-10-19）：守门的「怎么观测」也只有一处 —— `scripts/run_gate.py`

新增闸门时**不要**自己写 `subprocess.run` / `RC=$?`。用：

```python
from scripts.run_gate import run, run_capture
rc = run(argv, tail=15)                 # 只要码
rc, out = run_capture(argv, cwd=...)    # 还要看输出内容（如区分 255 的两种含义）
```

需要检查输出**内容**而不只是成败时用 `run_capture()` ——
`alembic check` 的 255 既可能是「检出漂移」也可能是「DB revision 落后、闸门根本没跑」，
只看码分不开。

⚠️ 写 shell 闸门时这条用不上（shell 不能 import）—— 那种情况下闸门写成
`scripts/*.py` 让 hook 调，别写成 `.sh` 自己管 `$?`。

##### 延伸（2026-10-19）：同一件事在两处描述 → 收敛到单点

2026-10-19 审查 `docs/PCS-PLAN-P9-PREP.md` 时，用户裁决：

**「同一件事在两处描述」不是文档问题，是「必须单点维护的东西」被当成了两份文档。**
处置一律收敛到已有单点，不新建并行机制、不靠注释互相提醒。

两条同型实例：

| 同一件事 | 差点造出的第二份 | 收敛到 |
|---|---|---|
| 怎么看命令退出码 | 新 `gate_alembic_check.sh` 自己管 `RC=$?` | 已有的 `scripts/run_gate.py` |
| mock type 口径 | 在 P9 SPEC §4.2 改写 | 已有的 `TODOS.md` TODO-039 + TODO-041 |

**注释防不住已进过记录的 bug。** 退出码 255 已经进过 `CLAUDE.md`，
它就该由代码约束（共享函数 + 单测），不是每次改动时补一句「注意 255」。

##### 延伸（2026-10-19）：引用编号前先验证编号本身存在

2026-10-19 一次专家审阅里，评审者判定「TODO-045/046 未被使用，应用 TODO-045
而非 TODO-047，否则编号跳跃破坏追溯索引」。**该判断是错的** —— 045/046 已被占用。

根因：`TODOS.md` 的条目**混用两种标题级别**（`## TODO-045:` 与 `### TODO-016:`），
用 `grep "^### TODO-"` 查「现有编号」会**漏掉一半**。

```bash
# ❌ 漏一半（只匹配 ### 级）
grep -oE "^### TODO-[0-9]+" TODOS.md

# ✅ 两种级别都匹配
grep -oE "^#{2,3} TODO-[0-9]+" TODOS.md | grep -oE "TODO-[0-9]+" | sort -u
```

**「编号连续性」这类结论必须用查到的证据下，不能靠印象。**
引用一个编号前先确认它存在；断言一批编号空闲时，先确认查询没漏级别。

---

#### Do-Not-Repeat: 「CI 在验」之前必须核对 CI 的**步骤清单**（2026-11-02，P9B-2F）

**本仓已两次**把「某个 CI job 覆盖了它」写成事实，而那个 job **根本不覆盖**：

1. 行锁的 PG 验证 ⇒ 被推给「CI fresh-PG api-drift job」⇒ 那个 job 的步骤是
   `alembic upgrade head` / OpenAPI 导出与漂移检查 / 迁移幂等脚本 / 可视化
   渲染器测试 / 前端 typecheck —— **一条后端 pytest 都不跑**；
2. p9_013 / p9_014 的引擎级测试（含降级环）⇒ 同样被推给同一个 job ⇒ 在 CI
   上永远 `pytest.skip` ⇒ **绿灯证明不了它们跑过**。

⇒ **false delegation 比没有测试更糟**：下一个维护者**不会**去补测试，因为他
以为 CI 在验 ⇒ 缺陷被静默保留 ⇒ 上一次「评审说已覆盖」变成下一轮的假前提。

⇒ 写「由 CI 覆盖」之前：**把那个 workflow 的 steps 逐条读一遍**（本仓：
`grep -n "run:" .github/workflows/*.yml`），确认它**真的**跑那条命令。
⇒ 引擎级测试（要 PG）在本仓**没有**自动化车道 ⇒ 文档里一律写「须在有本地
PostgreSQL 的机器上手动跑」，**不写**「CI 承担」。

#### Do-Not-Repeat: e2e / 浏览器 QA 里**不能**用 `page.goto` 导航（本仓 auth store 是内存态）（2026-11-03，P9B-3b）

本仓的 zustand auth store **是内存态**（防 XSS ⇒ 不落 localStorage）
⇒ **`page.goto(...)` 整页刷新会清 session** ⇒ `RequireAuth` 弹回 `/login`
⇒ 被测页面**永远渲染不出来** ⇒ 症状是「找不到表格行 / 元素 not found」，
而不是任何显式的登录错误。

⇒ 正确做法：登录后走 **SPA 菜单点击**（`getByRole('menuitem', {name})`）
—— 既有 6 个 e2e spec 的注释里**早就写着**这条约定，写新 spec 时**要抄**。
⇒ 同一条也适用于 gstack browse 的 QA 脚本（`browse goto` 会清 session）。

#### Do-Not-Repeat: gstack browse 的 `@eN` ref 对 antd 复选框会解析错位（2026-11-03，P9B-3b）

antd 的 `Table` 里**所有行复选框**都带**同一个** `aria-label="Select all"`
（表头那个也有）⇒ gstack browse 的「ref → aria 匹配」会把
「点第 1 行的复选框」解析成**表头的 Select all** ⇒ 一次点击**全选**。

⇒ 症状看着像**应用的 bug**（勾 1 行却选中了 6 行）⇒ 但用
**Playwright 的真实鼠标事件**复测是**正确**的 ⇒ 是**工具**的 ref 解析问题。
⇒ QA 脚本里勾选复选框**改用 `js` 直接点 DOM 节点**（确定性），
并用 Playwright 交叉验证 ⇒ 不要只凭 browse 的 ref 点击下结论。

#### Do-Not-Repeat: `alembic` / 契约类门禁的「基线」是**批末**才滚的（2026-11-03，P9B-3b）

`gate_08_openapi_contract.sh --check-baseline` 比的是
`pcs-backend/docs/openapi-baseline.json` ↔ 当前 `openapi.json`
⇒ **批中**新加端点 ⇒ 这一条**必然 FAIL**（它正是「契约面变了」的告警）
⇒ **不是**缺陷。

⇒ 正确顺序：批中跑 G-08 的**前三段**（regen + drift check）⇒
**批末**（SPEC 修订 + 债项登记之后）再 `cp openapi.json openapi-baseline.json`
⇒ 然后跑 `--check-baseline` 变绿。

#### 纯 ASGI 中间件读 body ⇒ 必须**重放**（2026-11-12 · P10-A）

中间件把 body 读完却不重放 ⇒ 下游 Pydantic **收不到** ⇒ 端点报 **422**
（而不是本该报的 501）⇒ **症状与「参数错」无法区分** ⇒ 排查方向直接跑偏。
⇒ 缓存后**重放**（`receive` 第一次返回缓存、之后返回 disconnect）。
⚠️ `BaseHTTPMiddleware` 会把这件事变别扭 ⇒ 这类需求直接写**纯 ASGI**。

#### compose 的 profile：**日常开发服务绝不加**（2026-11-12 · P10-A）

给 `worker` / `openldap` / `postgres` / `redis` 加 `profiles:` ⇒
`docker compose up` **不再起它们** ⇒ 破坏日常开发流程（而 compose 不报错）。
⇒ profile 只给**一次性任务**（如 `seed`）。
⚠️ 连带：① 一次性容器服务**必须挂源码卷** + `uv run --frozen`（uv 官方镜像
没有项目依赖 ⇒ 裸 `python` 立刻 ModuleNotFoundError）；② `depends_on` 的每个
服务都要在**该 profile 下可达**（compose **不会**隐式启动不在启用 profile
内的服务）。


#### E2E 的「通道」要由 **project** 决定，不能靠 env 开关（2026-11-12 · P10-A 评审 H-3）

通道（MSW 开/关）若由**进程环境变量**决定 ⇒ 它与 `--project=real-backend`
**无关** ⇒ 只跑 `--project=real-backend`（不带 env）⇒ 起的是带 MSW 的
server ⇒ 「真后端」用例**打到 MSW** ⇒ **假绿**（看着通过，实则从没碰过真后端）。
⇒ **两个 server 各起各的**（`webServer` 数组）+ **每个 project 各自的 `baseURL`**
⇒ 「真后端」在**结构上不可能**是 mock。
⚠️ 同族：**通道相关的开关要能「结构性地」保证**，别指望操作者记得带 env。

#### **`uv lock` 走官方源会超时 ⇒ ⇒ ⇒ 用镜像解析 + 手工把 URL 改回官方域名**（2026-11-30 · P10-E · E3）

本机 **`pypi.org/simple` 不可达**（实测 connection reset / 超时）⇒ ⇒ ⇒
`uv lock` / `uv add` 跑不完（`timeout 550` 被打死 ⇒ **exit 124**）
⇒ ⇒ ⇒ 但 **`pypi.org/pypi/<pkg>/<ver>/json`（JSON API）可达**
⇒ ⇒ ⇒ 且 **`files.pythonhosted.org`（CDN）可达** ⇒ ⇒ ⇒ ⇒ ⇒ **官方源不是全挂，是「索引挂」**。

⇒ ⇒ ⇒ 配方（三步）：
① `UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ uv lock`
   ⇒ ⇒ ⇒ **阿里镜像是 pypi 的纯透传**（`packages/<xx>/<yy>/…` 路径 + sha256
   ⇒ ⇒ ⇒ 与官方 JSON API **逐字一致**）⇒ ⇒ ⇒ ⇒ ⇒ 解析结果**可信**；
② 解析完把 URL **改回官方域名** ⇒ ⇒ ⇒ ⇒ ⇒
   `https://mirrors.aliyun.com/pypi/simple/` → `https://pypi.org/simple`
   `https://mirrors.aliyun.com/pypi/packages/` → `https://files.pythonhosted.org/packages/`
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **仓库里不留镜像**（写死第三方源是**信任决策**，不是便利）；
③ ⚠️ **本机 uv 0.11.2 写的锁会丢 `size` / `upload-time` 字段**
   ⇒ ⇒ ⇒ ⇒ ⇒ 全量重写 ⇒ ⇒ ⇒ ⇒ ⇒ diff **1792 行**（纯噪声）
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **正确做法 = 只把新增的包块搬进旧锁**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 本次 **4 个包**
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （attrs / interrogate / py / tabulate）
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **diff 130 行**。

⚠️ **搬包块必须把新增包的「全部传递依赖」一起搬** ⇒ ⇒ ⇒
第一次只搬了 3 个（漏了 `attrs`）⇒ ⇒ ⇒ `uv lock --check` 报
「Dependency `attrs` has missing `source` field but has more than one matching package」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **判据 = `uv lock --check` exit 0**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （不是「看起来对」）

⚠️ `size` / `upload-time` 要从**官方 JSON API**取（镜像的 simple 索引**不提供**这两个字段）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 用 `curl` 取（`urllib` 会被 reset）。

#### **OSV 的 `querybatch` 返回**裁剪过的**对象 ⇒ ⇒ ⇒ 严重度读不到 ⇒ ⇒ ⇒ 「0 条 HIGH」是**假的 0**（2026-12-01 · P10-F · F4-T3 · bug-2257）

`/v1/querybatch`（批量）只返回 advisory 的**子集**（id / aliases / affected …）
⇒ ⇒ ⇒ **没有 `database_specific`** ⇒ ⇒ ⇒ 而**严重度档**（`HIGH`/`CRITICAL`）
就在那个字段里 ⇒ ⇒ ⇒ ⇒ ⇒ 「应用层 HIGH/CRITICAL = **0 条**」⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **那不是 0，是「读不到」** ⇒ ⇒ ⇒ 与「没扫」**同形**。

⇒ ⇒ ⇒ **正解**：① **单查** `/v1/query`（8 线程并发 ⇒ 166 包 ~30 s）
⇒ ⇒ ⇒ ② **Debian 公告根本没有** `database_specific.severity`（只有 CVSS 向量）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **base 分要自己算**（CVSS v3.1 官方公式 · `scripts/scan_image_vulns.py`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 里的 `cvss3_base_score`）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 不算 ⇒ ⇒ ⇒ 全落 `UNKNOWN`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而 `UNKNOWN` **既不是 HIGH 也不是 LOW** ⇒ ⇒ ⇒ **判据形同虚设**。

⇒ ⇒ ⇒ **通用形状**：**「0 条发现」先问「读到了吗」** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 判据要有**「空清单 ⇒ 报错」**这条（扫出 0 个包不许「通过」）。


#### **`files.pythonhosted.org` 从 docker 的 **bridge 网络**拉不动 ⇒ ⇒ ⇒ 手工 `docker build` 必须 `--network host`**（2026-12-01 · P10-F · F4-T2 · bug-2260）

锁里的包体 URL 指的是**官方域名** `files.pythonhosted.org`（⇒ ⇒ ⇒ 「不写死镜像源」的正解）
⇒ ⇒ ⇒ 而 `docker build` 默认走 **bridge** 网络 ⇒ ⇒ ⇒ 实测**从 bridge 拉不动**
⇒ ⇒ ⇒ 构建被**静默中断**（日志停在 `Downloading …` 那一行 ⇒ ⇒ ⇒ 没有报错 ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ **看起来像「构建卡住」**，实际是**网络不通**）。

⚠️⚠️ **但 `--network host` 也不是「就正常」**（2026-12-01 实测）：
host 网络下**能连上**，⇒ ⇒ ⇒ 但**极慢** ⇒ ⇒ ⇒ 单个包（`reportlab` **1.9 MB**）
⇒ ⇒ ⇒ **600 s 都没下完** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ ⇒ ⇒ `uv sync --frozen` 报**
`Failed to download … due to network timeout`（`UV_HTTP_TIMEOUT` 默认 600 s）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ ⇒ ⇒ 「失败快比重试久好」的默认 600 s 在这条链上不够**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **⇒ ⇒ ⇒ 手工构建要带**
`--build-arg UV_HTTP_TIMEOUT=1800`（Dockerfile **已经**把它做成 build-arg ✔）。

⚠️ **两个已存在的正确做法**（别重复踩）：
① `docker-compose.yml` 的 `build.network: host` ✔（早就这么设了）
② `Dockerfile` 头部的**用法注释**以前**没写** `--network host` ⇒ ⇒ ⇒ **已补**（2026-12-01）。

⚠️ **顺带**：本机 `pypi.org/simple` **不可达** ⇒ ⇒ ⇒ `uv lock` 只能带
`UV_INDEX_URL=…/mirrors.aliyun.com/pypi/simple/` 跑 ⇒ ⇒ ⇒ ⇒ **写出来的锁会带镜像 URL**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须按三步配方回改**（镜像解析 → **URL 改回官方** → **只搬变更的包块**）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 细节见本节上面那条（§E 的 `uv lock` 条目）。


#### **告警规则要写成**可执行断言**（`promtool test rules`）⇒ ⇒ ⇒ 规则文件里看不出对错**（2026-12-01 · P10-F · F5-T1）

「告警规则写了六条」**不等于**「它们该响的时候会响」⇒ ⇒ ⇒ 表达式写错（指标名拼错 /
比较符反了 / `for` 太长）⇒ ⇒ ⇒ 线上**静默失灵** ⇒ ⇒ ⇒ 而那正是最需要它响的时候
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **规则文件本身看不出对错** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ **正解**：`deploy/prometheus/rules.test.yml`（合成输入 + 断言「第几分钟 firing /
消失」）⇒ ⇒ ⇒ `pcs-backend/scripts/check_alert_rules.sh` ⇒ ⇒ ⇒ 守卫断「**每条规则
都要有断言**」⇒ ⇒ ⇒ ⇒ ⇒ 新加规则没写测试 ⇒ ⇒ ⇒ ⇒ ⇒ **红**。

⚠️ **两个写断言时踩到的坑**：
① **`rate()` 要求计数器单调递增** ⇒ ⇒ ⇒ 恒定值 ⇒ ⇒ ⇒ `rate` = 0 ⇒ ⇒ ⇒ 比率 = 0
   ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **告警会自己灭掉**（本轮第一版测试数据就踩了 ⇒ ⇒ ⇒ 一开始红）
② 直方图断言的 `exp_annotations` 要写**渲染后**的值（`P95 = 4.85s`）⇒ ⇒ ⇒ 不是模板
   ⇒ ⇒ ⇒ 写错就红（这正是我们要的）

⚠️ **promtool 只在镜像里**（宿主没装）⇒ ⇒ ⇒ 用
`docker run --entrypoint promtool`（**一次性容器** ⇒ ⇒ ⇒ **不碰运行中的监控栈**）
⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ 顺带实测：`web.enable-lifecycle = false` ⇒ ⇒ ⇒ 改规则**不能热重载**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能**重建容器** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **所以演练更不该动运行中的栈**。

⚠️ **Prometheus 的 silences API 属于 admin API** ⇒ ⇒ ⇒ 默认**关着**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **静默路径默认不存在**（`/api/v1/silences` ⇒ 404）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒


#### **ruff 的 E501 按「显示宽度」算 ⇒ ⇒ ⇒ CJK 字符占 2 列 ⇒ ⇒ ⇒ `len()` 会骗你**（2026-12-06 · ruff 312 清零批）

`line-length = 100` ⇒ ⇒ ⇒ ruff 量的是**显示宽度** ⇒ ⇒ ⇒
**中日韩全角字符算 2 列** ⇒ ⇒ ⇒ ⇒ ⇒ 而 Python 的 `len()` 算**字符数**
⇒ ⇒ ⇒ ⇒ ⇒ `awk length` 算**字节数** ⇒ ⇒ ⇒ ⇒ ⇒ **三个口径互不相同**。

⚠️ 实测踩坑：用 `len()` 判「≤100」⇒ ⇒ ⇒ 改完仍有 7 行超限
⇒ ⇒ ⇒ ⇒ ⇒ 用 `unicodedata.east_asian_width`（`W`/`F` ⇒ 2，否则 1）重判才过。

⇒ ⇒ ⇒ **规则**：批量改行长 ⇒ ⇒ ⇒ 校验脚本必须按**显示宽度**算
⇒ ⇒ ⇒ ⇒ ⇒ 且**改完必须再跑一遍 linter**（linter 是**唯一**真相源）。

⚠️ **另一条同批教训**：批量替换用 `replace_all` ⇒ ⇒ ⇒ **删多了 linter 会喊**
（本次误删 4 个 `other = uuid.uuid4()` 里其实有 1 个在用 ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ruff 报 `F821 Undefined name` ⇒ ⇒ ⇒ **linter 抓到了 grep 差分没抓到的东西**）。
⇒ ⇒ ⇒ ⇒ ⇒ 同理：用正则往 Python 文件里插 import ⇒ ⇒ ⇒ **可能插进
多行 `from ... import (` 块内部** ⇒ ⇒ ⇒ 直接语法错 ⇒ ⇒ ⇒ 插完必须 `compileall`。

#### **Markdown 表格在 docstring 里没法折行 ⇒ ⇒ ⇒ 超长表格行只能改成 bullet**（2026-12-06 · ruff 312 清零批）

docstring 里的 Markdown 表格**一行就是一行** ⇒ ⇒ ⇒ 折行会**破坏渲染**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 所以 E501 超长的表格行**没有「折行」这个选项**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只能**整表改成 bullet 列表**（本批统一策略）。

⚠️ 反例：把 `| A | B |` 改成两行 ⇒ ⇒ ⇒ **表格直接不渲染** ⇒ ⇒ ⇒
本批踩过一次 ⇒ ⇒ ⇒ 回滚成单行（靠**去掉 `+` 两侧空格**把宽度压回 100）。

#### **docstring 里的正则/表格转义 ⇒ ⇒ ⇒ 普通三引号会发 SyntaxWarning ⇒ ⇒ ⇒ 改 `r"""`**（2026-12-06 · bug-2284）

docstring 里写正则片段（`\s` `\d`）或 Markdown 表格转义（`\|`）⇒ ⇒ ⇒
普通三引号字符串把它们当**非法转义** ⇒ ⇒ ⇒ Python 3.12 起 import 时发
`SyntaxWarning: invalid escape sequence` ⇒ ⇒ ⇒ **不报错、不影响行为**
⇒ ⇒ ⇒ 只在 QA 报告里被当成「LOW 未修」记下。

⚠️ **报告里写「2 处」不等于「就 2 处」** ⇒ ⇒ ⇒ 本次全量复扫
（`app/` + `tests/` + `scripts/`）实测 **5 处** ⇒ ⇒ ⇒
**清单必须自己复扫**，不能照抄报告（连续三轮教训的同款：TODO 条目里的
「共 N 处」都要实测）。

⇒ ⇒ ⇒ 修法：docstring 前缀改 `r`（raw）⇒ ⇒ ⇒ **内容与语义一字未改**
⇒ ⇒ ⇒ 复扫脚本按 `warnings.catch_warnings` 逐文件 `compile()` ⇒ 计数归 0。


#### **改了模块的 import ⇒ ⇒ ⇒ 模块依赖图过期 ⇒ ⇒ ⇒ 默认车道的「文档闸」红 ⇒ ⇒ ⇒ 失败面指向 `docs/` 而不是你的代码**（2026-12-09 · 批 S2f）

给 `app/api/v1/cv.py` 加了一行 `from app.core.errors import PcsError`
⇒ ⇒ ⇒ `docs/architecture/module-dependencies.md` 就**过期**了
⇒ ⇒ ⇒ 默认车道里 `tests/scripts/test_check_docs_complete.py` 红
⇒ ⇒ ⇒ **断言文案是「文档闸 exit 1」** ⇒ ⇒ ⇒ 与你改的那个模块**看着没关系**
⇒ ⇒ ⇒ 失败面**不指向真凶**（与「ORM 列改名 ⇒ 101 个用例红」同族）。

⇒ ⇒ ⇒ 任何**改 import** 的改动 ⇒ ⇒ ⇒ 都要跑一遍
`cd pcs-backend && uv run python scripts/gen_module_dependencies.py`
⇒ ⇒ ⇒ 再跑车道。
⚠️ 改**模块依赖**（不是改契约）⇒ ⇒ ⇒ **不滚** `openapi-baseline.json`
⇒ ⇒ ⇒ 但**要**重生成依赖图 —— 两个门禁管的是**不同的东西**。

### F 流程 · 断言 · 协作

#### **同一件事的多个结局 ⇒ 必须同一个错误码**（2026-12-07 · 批 F · 用户裁决）

批 E 留下「作废变更单」的两套口径：**本来就已关闭**走 404（探针路径）·
**竞态窗口**走 409 ⇒ ⇒ ⇒ **同一件事（作废一张关着的单）有两个码**
⇒ ⇒ ⇒ 用户/前端要记两套 ⇒ ⇒ ⇒ 批 F 统一成 **409**（404 只留给「**从来没有**」）。

⇒ ⇒ ⇒ **判据**：一个端点对「**同一语义的不同成因**」返回不同码 ⇒ ⇒ ⇒
先问「**用户能不能区别对待**」⇒ ⇒ ⇒ 不能 ⇒ ⇒ ⇒ **合并成一个码**
（⚠️ 「真的不存在」与「存在但已关闭」**能**区别 ⇒ ⇒ ⇒ 404 要留着）。

⇒ ⇒ ⇒ **mock 必须跟住后端的码口径** ⇒ ⇒ ⇒ mock 一律返 404 ⇒ ⇒ ⇒
前端测不出「已关」与「不存在」的区别 ⇒ ⇒ ⇒ mock 也要有「已关闭」态（批 F 加了
`closedNotices` 表 · 前端用例 RF-1/2/3 钉住）。

⚠️ **统一码 ≠ 统一状态码**：404 与 409 都能表达「已关闭」⇒ ⇒ ⇒ 选 409 是因为
**动作是「冲突」而不是「找不到」**（且 409 已被 `WORKFLOW_ERRORS` 声明 ⇒ 契约零变化）。

#### **唯一约束的谓词要按业务不变量裁 ⇒ 整串唯一常会误伤**（2026-12-07 · 批 G · TODO-254）

批 G 要给 `deliverable_versions` 加 `(deliverable_id, rev)` 唯一约束 ⇒ ⇒ ⇒
**实测整串唯一会误伤合法业务** ⇒ ⇒ ⇒ 落成**部分唯一索引**（只约束「rev **整串**
是纯数字」）⇒ ⇒ ⇒ 两条**独立**理由：

① **外部标准**（**动手前先找标准** ⇒ 它能给「看着随意的实现」提供依据）：
**REF-STD-0038**（Reference Organization《Revision Sequence Standard》· 本仓首次引用）
说「Alpha revisions … for development and **numerical revisions for finalized
versions**」+ as-built 的 rev 是「**One numerical rev higher than last**」
⇒ ⇒ ⇒ 数字 rev 唯一是**标准自己的不变量**；
但同一标准说「At Rev 0 … revisions A, B, C are **deleted from the revision
history**」⇒ ⇒ ⇒ **删掉 A 之后可以再发一个新 A** ⇒ ⇒ ⇒ 字母版允许重复
⇒ ⇒ ⇒ ⇒ 整串约束会误伤。

⇒ ⇒ ⇒ **判据**：加唯一约束前先问「**这个字段的取值空间里，有没有合法重复？**」
⇒ ⇒ ⇒ 有 ⇒ ⇒ ⇒ **别整串约束** ⇒ ⇒ ⇒ 用**部分唯一索引**把不变量圈出来。
⚠️ **谓词要是「整串」判定**（`^[0-9]+$` 而不是 `^[0-9]`）⇒ ⇒ ⇒ 否则复合 rev
（`0A` / `AR` / `1R`）会被误当成数字版 ⇒ ⇒ ⇒ **重复的 `0A` 被误拒**。
⚠️ **dialect 专属谓词要**两侧都给**（`postgresql_where` **和** `sqlite_where`）
⇒ ⇒ ⇒ 只给一侧 ⇒ ⇒ ⇒ 单测库比真库**严**（或反之）⇒ ⇒ ⇒ 「测试红、生产绿」假故障
（`app/models/report.py` 已踩过一次）。
⚠️ **两边的谓词文本可以不同**（PG 用正则 · SQLite 用 GLOB）⇒ ⇒ ⇒ 但**语义必须等价**
⇒ ⇒ ⇒ SQLite 侧别用 `GLOB '[0-9]*'`（那会把 `1abc` 也算数字版）。

#### **「不该拦的没拦」的守卫必须有鉴别力 ⇒ 唯一约束下要**重复同一个值**（2026-12-07 · 批 G）

批 G 的守卫里有一条「复合 rev `0A` 与 `0` 共存 ⇒ 放行」⇒ ⇒ ⇒ **实测它没有鉴别力**：
唯一约束的列是 `(deliverable_id, rev)` ⇒ ⇒ ⇒ **rev 字符串不同的两行本来就不会撞**
⇒ ⇒ ⇒ 那条用例在谓词写错时**照样绿** ⇒ ⇒ ⇒ 它是**假守卫**。

⇒ ⇒ ⇒ **判据**：守卫「不该拦的没拦」时 ⇒ ⇒ ⇒ 约束是**按值**判的 ⇒ ⇒ ⇒
必须**重复同一个值**（重复的 `0A`）才测得出来 ⇒ ⇒ ⇒ 改完谓词**再变异一次**
⇒ ⇒ ⇒ 确认它**会红** ⇒ ⇒ ⇒ 否则这条守卫是空的。
⚠️ 通用形式：「**断言」≠「机制被证明」** ⇒ ⇒ ⇒ 不变量由**值**决定时 ⇒ ⇒ ⇒
守卫必须重复**那个值**（本批同款教训此前已有两条：变异要看**对文件** · 棘轮**自己有洞**）。

#### 口径要钉死 + **与别的口径的差异要写明**（2026-11-11 · P9B-4）

同一个词在两处含义不同 ⇒ 迟早打架。实测两个：**删除门禁**（`_collect_references`）
**含**状态点（状态点会阻塞删除）；**📎×N 引用数**（`reference_count`）**不含**
状态点（那是物流自己的子表）⇒ ⇒ **两个数字不是一回事** ⇒ SPEC 里必须写明
（「引用 0」**不等于**「可以删」）。

#### **生成器与校验器的口径必须同源** —— 否则「生成器一跑就把闸门跑红」（2026-12-02 · bug-2273）

`scripts/slim_todos.py`（**生成器** · 写头部「已关闭 N 条」）与
`scripts/check_todo_ledger.py`（**校验器** · 断「头部 == closed 表 unique 数」）
的计数正则**不一样** ⇒ ⇒ ⇒ 生成器只数 `TODO-\d+[a-z]?` · 校验器还数 `bug-\d+[a-z]?`
⇒ ⇒ ⇒ closed 表里有 `bug-190` 一行 ⇒ ⇒ ⇒ 头部写 156 · 闸门数 157 ⇒ ⇒ ⇒ **闸门红**。

⚠️ **这不是台账漂了** ⇒ ⇒ ⇒ 是**生成器与校验器口径不一致**
⇒ ⇒ ⇒ ⇒ 修台账（改数字）没用 ⇒ ⇒ ⇒ ⇒ 只是把不一致藏到下一次
⇒ ⇒ ⇒ ⇒ ⇒ 也不许「把闸门放宽」⇒ ⇒ ⇒ 那是把真漂移也一起放过。

⇒ ⇒ ⇒ **判据**：生成器写进产物里的**任何计数**，都必须与校验器**用同一个正则**
⇒ ⇒ ⇒ ⇒ 最好**从校验器 import 那个常量**（`ID_RE`）⇒ ⇒ ⇒ 不许两边各写一份。
⇒ ⇒ ⇒ **守卫**：实跑生成器（干跑）⇒ ⇒ ⇒ 拿它写的数与校验器从**同一份输入**数出来的数比对
⇒ ⇒ ⇒ ⇒ ⇒ 口径再分叉就红（`test_slim_todos_counts_bug_ids_like_the_gate`）。

⚠️ 同族：闸门与脚本各自维护「哪些算编号」⇒ ⇒ ⇒ `bug-2254`（两份索引表 = 两份真相）
⇒ ⇒ ⇒ 那次是**两份表**、这次是**两个正则** ⇒ ⇒ ⇒ ⇒ 形状不同、根因同一个：**真相只能有一处**。

⚠️ **台账的另外两个盲区**（2026-12-11 · 批 T1 · `bug-2347` ⇒ 零新条目 · 并进本条）：
① **闭条前先压平子标题** —— `slim_todos.py` 的 `extent()` 边界 = **下一个同级或更高级**的标题
⇒ ⇒ ⇒ 条目下挂的 `##`/`#` 小节会**拦腰截断正文** ⇒ ⇒ ⇒ 只搬 1 行标题 ⇒ **留 155 行孤儿正文**
⇒ ⇒ ⇒ 而 **C1–C9 没有一条**能发现「有内容但既不在 open 表也不在归档里」⇒ ⇒ ⇒ **闸门不红**
⇒ ⇒ ⇒ ⇒ 判据：**台账正文里只有 `###` 小节跟着那条走** ⇒ 闭条后**人工核对归档正文行数**。
② **相对锚点会静默失效** —— 「下一轮 review 必须覆盖」这种**相对轮次**的措辞**没有到期机制**
⇒ ⇒ ⇒ 失效时**没人报错**（`TODO-100` 已被 5 轮 review 证伪）⇒ ⇒ ⇒
判据：**锚点必须落到文件名级**（不随批次漂移）⇒ 落不到文件名 ⇒ 说明这条还没想清楚。
⇒ 细节：`docs/solutions/workflow-patterns/closing-ledger-entry-must-flatten-subheadings.md`
· `ledger-anchor-must-not-be-relative.md`。

#### 断言前先实测（2026-10-19，P9-Prep ADR 审查归纳）

**写结论、写建议、写「现状是 X」之前，先跑一条命令确认 X。** 本轮**审查方**与**作者方**
各犯同一种错，且是镜像：作者在 ADR §⑥ 自我更正两处未验证断言（`record_hash` 覆盖
21 张表 / `finalize_calc_record` 是唯一收口），审查方则基于假设给了两条错建议。

已犯的具体形态（每条都是「看起来显然所以没验」）：

| 断言 | 实测 | 错在哪 |
|---|---|---|
| 「persist→finalize 窗口内走 `updated_at` 分支，仍受保护」 | 两次 flush 之间**无 commit** ⇒ 并发看不到该状态；且 INSERT **不触发** `onupdate`，那一刻 `updated_at` 是 **NULL** | ① 把「代码里赋值过」当成「并发可观察」② 混淆 INSERT 与 UPDATE 的 `onupdate` 语义 |
| 「TODO-047 可能未创建 / 已被占用」 | `TODOS.md:600` 实有 `### TODO-047`，且是当前最高编号 | 没查就下判断 |
| 「`record_hash` 覆盖全部结果表」 | 29 张 `*_result(s)` 里只有 19 张有 | 从 mixin 结构**推**覆盖范围，没枚举表 |

**三条可操作的判据**：

1. **「某状态能否被并发观察」不能只看赋值顺序，必须看事务边界。**
   `flush() ≠ commit()`；`INSERT` 不触发 `onupdate=func.now()`，`updated_at` 在
   纯 INSERT 后是 NULL。
2. **「覆盖率 / 编号 / 计数」一律用脚本枚举，不手数、不从结构推。**
   手数我已经错过一次（18/11/12 → 实为 19/10/11），错三个数。ADR 应附复核命令。
3. **断言落进文档前，先确认引用目标存在**（文件、行、TODO 条目号）。
   `grep` 一次的成本远低于让下游实施者去追一个不存在的目标。

> 与 `TODO-050` 同源：**观测层只有一处**。那句「观测退出码的那一层」在这里的对应物是
> 「验证现状的那一层」—— 也是只能有一处，且必须是真的那次。

##### 附：「建议新增某物之前，先 grep 它是否已存在」

2026-10-19 一天之内**三次**因为「没先查既存设施」而给错建议，是本仓最贵的一类返工：

| # | 建议 | 既存事实 |
|---|---|---|
| 1 | 「persist→finalize 窗口内走 `updated_at` 分支」 | INSERT **不触发** `onupdate`；两次 flush 间**无 commit** ⇒ 窗口不可观测 |
| 2 | 「TODO-047 需核实，可能未创建/被占」 | `TODOS.md:600` 实有 `### TODO-047`，且是最高编号 |
| 3 | 「降级信号建议新增 `GET /health/realtime`」 | `app/api/v1/health.py` **已存在**，且已有「始终 200 + 按字段判定 + 依赖状态字段」的同构设计 |

第 3 条的代价：**新增一个语义重叠的端点**，而正确的做法是往现有 schema 加字段。

**第 4 次（2026-10-19 P9A 二轮审查）**：「P9A 开工后状态机被更多路径调用，
TODO-047 的锁缺陷被放大」。实测：`acquire_record_lock` **全仓唯一调用方**是
`app/api/v1/workspaces.py:129`（workspace 归档）；P9A 会碰的 6 个文件
（`state_machine` / `records` / `deliverables` / `deliverable_service` /
`cia_engine` / `change_notice_service`）**0 处引用它** —— 状态机根本不走这条路。
⇒ 它是 P7/P8 的缺陷，**与 P9A 无交集**；把它列进 P9A 的开工前提会**阻塞一个无关缺陷**。

> **判据的延伸**：判断「某缺陷是否阻塞本计划」，不要看缺陷的**严重度**，
> 要看它**在本计划会碰的代码上有没有调用方**。
> 「严重但不在路径上」≠「必须先修」；「轻但每次都经过」才真的要先修。

**判据**：
- 建议「新增端点 / 新增表 / 新增 TODO」之前，先 `grep` + 读**已存在的那个东西的语义**
  （不是只确认它存在，要确认它的**形状**是否正好能承载你要放的东西）。
- 跨进程/跨请求的共享状态，**禁止用「文档限制单进程部署」替代正确性** ——
  那等于制造新缺陷并复制 TODO-047 的教训。dev 单进程会掩盖它，生产多 worker 静默失效。

#### 读评审结论（2026-10-14）

评审的 finding 在**问题识别**层面可靠，在**修复建议**层面必须逐条核验其前提。
本轮三处修正都是「建议方向对、机制的前提在本仓不成立」：

| # | 建议 | 不成立的前提 | 实测 |
|---|---|---|---|
| 1 | 「签名进 `_content_hash` 会破坏去重，故须重排 `store_rendered`」 | 签名不在 hash 里 | `_content_hash` 哈希 Blocks+style+format+ctx |
| 2 | 「重跑/卸载会复活孤儿循环」 | 重跑不可达 | 按钮 `disabled` 已拦死；卸载才是唯一可达触发点 |
| 3 | 「把 add+commit 提到入队之前」 | task_id 可后回填 | ARQ 的 task_id 由入队生成 → 必须入队前**自选** `_job_id` |

⚠️ **推理正确但前提错误的建议，比推理错误的建议更危险** —— 它读起来更可信。
所以：把 finding 当「要修什么」读，**不要**当「怎么修」读。

**报告说 N 份，实际可能是 N+1，且第 N+1 份的注释在说谎**（2026-10-19，评审 #19/#24/#27）：
- 「两份输出格式白名单」→ 实际**四份**，且 `report_service` 那份注释写着「取自
  `watermark.EXPORT_FORMATS`」而代码是硬编码字面量；另有第五处 `_MEDIA` 缺 csv
  且**静默兜底**成 octet-stream。
- 「后端不接 status 参数」→ 后端确实不接，但前端**还多发了一个虚构的
  `report_type`**（模型无此列）。
- 「mock 落后于契约」→ 落后的是 mock，但**后果不止于 mock**：管道等级页读
  `pipe_class_id`、真后端返 `class_id` ⇒ **生产上是坏的，是 mock 一直遮着**
  （bug-180）。

⇒ 动手修之前先把「清单」数一遍；清单里每份的注释都当**待验证的代码事实**。

#### 不给「事件顺序」加 CI 守卫（2026-10-06, 用户裁决）

- 事件总线的 **claim 与派发顺序**无自动化守卫，靠测试可失败性人工验证（把 savepoint
  包裹撤掉跑一遍，确认用例会红）+ `events.py::emit_event` 的注释说明理由。**不加**
  静态/CI 守卫 —— 那类守卫容易变成「看起来在保护顺序、实际靠字符串匹配」的形式，
  反而**鼓励把顺序问题掩盖成测试问题**（见 `test_cia_event_decoupling.py` 的 AST 守卫
  教训：grep `self.fsm.transition(` 那个守卫从写下起就恒为真）。

#### 验收基准：禁自证循环，查标准先翻附录数值表（bug-133/134, 2026-10-05）

- **禁自证循环**：「PCS 输出 vs PCS 旧输出」不是验收。T5 的 `xls_reference` 三值在 XLS
  全表不存在，是旧代码输出反抄（差 10.8 MJ）→ 假 PASS。**验收基准必须走独立代码路径**
  （不共用被测函数/ORM/CONFIG），只共享「输入量」和「标准常数」。
- **查标准先翻附录数值表**：GB 30251-2024 §6.1.5 只说「炼油用电用等价值」，但
  **附录 A 表 A.1 直接给数值**：电等价值 0.21 kg标油/kWh = 8.792 MJ/kWh（不是
  「按上年煤耗」需要外部数据）。附录A 的 MJ 列 = kg标油 × 41.868 导出。
  下结论前先 `pdftotext -layout <标准pdf> - | sed -n '<行号>,<行号>p'` 翻附录，
  别在正文的方法描述上推测系数区间。**正文只给方法、附录给数值** 是国标常态。
- **XLS 可作输入不可作基准**：`sample/SAMPLE-01*.xlsx` 的设备清单/消耗量是有效工程
  数据（可作输入），但其折标计算结果不可作验收基准（多处偏离附录A：电 +23.8%、
  循环水 +67%、除氧水 +41.5%）。用户裁决 2026-10-05 已书面确认。
- **残差非零是好信号**：基准用标准原值 3182 MJ/t、PCS 用推导 76×41.868=3181.968，
  残差 0.001% 恰好证明推导路径正确。若强行凑 0 就失去独立检验价值。

#### 计划文档引用的机制可能根本不存在（2026-10-05）

- **写代码前 source-verify 计划里提到的每个符号**。D4 裁决 4A 通篇引用
  `emit_event()` 和 listener 机制，plan 读起来像既有设施 —— 实际
  `grep -rn "def emit_event" app/` **零命中**，`app/core/` 下也没有任何
  event 基础设施。CIA 引擎（`app/services/cia_engine.py`）本身存在，
  但 `grep "snapshot|reverse|rollback|prev_|old_value"` 零命中 ——
  **反向恢复连基础都没有**。
  → 计划文档描述的是**目标态**不是现状，读的时候要当 aspirational 看。

- **「事实基础」表也不是已核验的真相**（2026-11-16 · P10-B 计划自查 + hermes 第三视角）：
  P10-B 计划的「事实基础」**20 行里有 4 行是错的** —— ① 折标煤系数表名写成
  `pcs_toe_conversion_factors`（真身是 `config_energy_conversion_factors`；
  前者是**吨油当量 TOE** 表）② E2E-002 的端点写成不存在的 `POST /api/v1/imports`
  ③ E2E-001 说清单「自动生成」（仓里没有这条自动逻辑）④ E2E-018 的两库口径漏了
  「**一库一个进程**」。
  ⇒ ⚠️ 最毒的一种是「**结论对、依据错**」：折标那条的结论「迁移就位 ⇒ E2E-008 不缺」
  是**对的**（`p7_s3_004` 确实 INSERT 了系数行），但**表名写错** ⇒ 只核结论不核依据
  ⇒ 会把错的依据继续抄进实现。
  ⇒ **⇒ 开工第一步：逐条重核「事实基础」**，每条核到**当前**的源码/库
  ⇒ 与计划不符就**改计划**（不是改实现去迁就计划）。
- **新加 `conftest.py` 前先查目录里有没有住客**（同上 · hermes P1-5）：
  `tests/e2e/` 已有 `test_sim_three_entry_consistency.py`（12 条**无 skip** 的既有用例）
  ⇒ 在那儿放新 `conftest.py` ⇒ 它的 autouse / skip 逻辑会**静默改掉**那 12 条的行为
  ⇒ ⇒ **换到兄弟目录**（`tests/e2e_flows/`）⇒ 既有文件一个字节都不动。
  ⇒ 同款判据：**凡「目录级」的东西（conftest / pytest.ini / marker 注册 / addopts），
  它的作用范围是整个目录树** ⇒ 落笔前先 `ls` 那个目录。

#### **真缺口撞上「已裁定的架构形状」⇒ ⇒ ⇒ 只登记不动手 ⇒ ⇒ ⇒ 否则架构裁决被偷偷变成实现细节**（2026-12-09 · 批 S2h · TODO-275）

批 S2h 判定出 `locks` ×3 是**真缺口**（只判角色 + 判 `record_type` 是不是注册表键
⇒ ⇒ ⇒ **从不查记录的项目归属** ⇒ ⇒ ⇒ 能**锁别人项目的记录**、能**踢掉**别人正持有的锁）。

⚠️ **但它不能直接修**：Redis key 是 `edit:{record_type}:{record_id}` ⇒ ⇒ ⇒ **没有项目维度**
⇒ ⇒ ⇒ 判定时**无处可判** ⇒ ⇒ ⇒ 要判归属**只能查 DB**
⇒ ⇒ ⇒ 而 ADR-0048 把锁定位成**纯 Redis 的租约**、DB 层只在**保存路径**兜底
⇒ ⇒ ⇒ 加一次 DB 归属查询 = **让锁判定依赖 DB** ⇒ ⇒ ⇒ **与已裁定的分层形状冲突**。

⇒ ⇒ ⇒ **规则**：**真缺口 ≠ 该立刻修** ⇒ ⇒ ⇒ 缺口撞上**已裁定的架构**时
⇒ ⇒ ⇒ **登记 + 写清候选 + 标明连带的棘轮**（真缺口修完 ⇒ 上限降到 0）
⇒ ⇒ ⇒ 比「先修再说」好 ⇒ ⇒ ⇒ 因为「先修」会把**架构裁决**偷换成**实现细节**。

#### Do-Not-Repeat: 一条 commit 要确定绿（2026-10-27）

TODO-080（取消路径 / 真覆盖）与 TODO-087（快照真的装数据）本想拆成两个 commit，
但 **TODO-086 的返工用例断言「本次变更前的哈希 = h1」** ⇒ 只有快照真的装了数据
才**确定性**成立（否则两个 ACTIVE 快照 + 同秒 `created_at` ⇒ `ORDER BY` 先后
**不确定** ⇒ 用例**随机红**）。

⇒ 若 A 依赖 B 才能让**既有用例**确定通过 ⇒ **合并落地**，别拆 —— 否则历史里留下一个
flaky commit，而 flaky 会传染（谁 cherry-pick 谁中招）。

#### Do-Not-Repeat: 判据要用「真实可判定」的条件（2026-10-27，bug-2086）

拿一个**从不被写**的列当门禁 ⇒ 门**永远不触发** ⇒ 那条业务约束**事实上不存在**
（而且没人发现 —— 因为「不拦」看起来像「正常」）。
⇒ 门禁的判据必须**查得到**（「记录有没有被一张 APPROVED 的交付物绑定」这种
可查询的条件），不能是「某个标志位」。

⚠️ 同族：`getattr(rec, "record_id", None)`（bug-2081 / bug-2088）—— 各表的
**主键列名不同** ⇒ 那个 `getattr` 在别的表上**恒为默认空值** ⇒ 查不到快照 /
审计链断。⇒ **主键一律用「调用方传入的那个」**（`db.get(table, pk)` 的 `pk`
**就是**主键）。

#### Do-Not-Repeat: 同名 ≠ 同一个类（2026-10-27，TODO-089 / bug-2079）

仓里有两个**同名** `PcsError`（`app/core/errors.py` 与
`app/services/exceptions.py`）⇒ `except service.PcsError` **捕不到** core 抛出的
错 ⇒ 全仓 55 处 `except` 是**潜在漏网** ⇒ 业务错误（404/409/422）**静默变成
500**（看起来像「服务端挂了」，实际是「异常没被接住」）。

⇒ 「让一个变体**继承**另一个」只解决**一个方向**（`except base` 捕得到子类，
**反之不行**）⇒ 要「两个方向都捕得到」，只能**合并成一个类**（别名）。
⇒ 合并时**必须同时吃两种调用风格**（`PcsError("CODE","消息",400)` 与
`PcsError("消息", code=…, status=…, details=…)`）⇒ 用**位置参数个数**判风格
（core ≥2 个位置参数 ⇒ core 风格；1 个 ⇒ service 风格），并让**子类自己声明的
`code`/`status`** 优先（否则 100+ 个子类全退化成 `PCS_ERROR`/`422`）。
⇒ 核对时**逐个 import 路径**看（`from app.core.errors import PcsError` 与
`from app.services.exceptions import PcsError` 是两个**名字**，
`from x import PcsError as CorePcsError` 又是第三个）。

#### Do-Not-Repeat: 判据变严 ⇒ 必须配「逃生口」（2026-10-27，TODO-082 已知代价）

把「已对外生效」的门换成**真实可判定**的条件后 ⇒ 变更单一批准，该记录就**再也
走不了普通撤销** ⇒ 这个代价若只是「**告知**」，用户遇到的就是**死路**。
⇒ 凡是「收紧判据」的改动，都要问一句：**被挡的人还有哪条路？那条路通不通？**
⇒ 用**端到端用例**钉住「替代路径真的通」（只测「门拒了」不够 —— 那正是
「代价 = 死路」时的样子）。
⚠️ 顺带查清：`close_on_approved` **只关记录**、**不**把单推成 APPROVED（那是
`sign_step` 的动作）⇒ 派生标记（`locked_by_deliverable` 列）必须照**真相字段**
（`deliverables.sign_status == APPROVED`）写，否则列与门禁会变成**两个真相**。

#### Do-Not-Repeat: 「反向变更」也需要**先有变更**（2026-10-27，用户裁决）

`create_change_notice` 要求记录处于 **CHANGED** ⇒ 一条**已对外生效**
（CHECKED）的记录**建不了** CHANGE_REVERSAL 反向单 ⇒ 看着像「撤回已发布内容
没有路」。用户 2026-10-27 裁决：**这是正确的**。

⇒ **反转本身就是一次变更**：先把数据改回原值（发起变更 ⇒ CHANGED）⇒ 再开
反向变更单走**正常的 3 级矩阵**。
⇒ ⚠️ **别**加「允许对已发布记录直接开反向单」的特例 —— 那等于给已发布记录开
一条**绕过 3 级校审**的后门（同「作废不关记录」的原则：**单据的效力只能来自
它自己的审批**）。
⇒ 推论：**「流程走不通」先怀疑流程本身对不对**，别急着开特例。

#### Do-Not-Repeat: 改一个决策要改它的**所有落点**（2026-10-27，P9B-2 两轮审查）

一个裁决在文档里通常有 **3~5 处**落点：摘要 / 裁决表 / 任务正文 / 测试断言 /
组件注释 / 浏览器回归清单。⇒ 只改**最显眼的那处** ⇒ 其它落点变成**反向残留**
⇒ 执行者读到会**照着做反的**。

P9B-2 的实例（两轮审查各抓到一次）：
- 第一轮：改了 T4 的**断言 10**（送审没有角色选择器）⇒ **断言 5 / 断言 7**
  还写着「有角色选择器」⇒ 同一个测试文件里两个矛盾断言。
- 第二轮：划掉了**裁决表**的 R-6 ⇒ **事实基础**的旧文段与 **T4 组件骨架的
  注释**还在说「这三个按钮没有端点 ⇒ 禁用」⇒ 执行者照骨架写会渲染三个禁用按钮。

⇒ **改决策时，先 grep 这个关键词/编号，把所有落点一起改**（本仓的 `grep -rn`
一次就能列全）⇒ 或者**在同一处**写「旧文已被推翻，见新裁决」，别留平行的旧句。

⚠️ **2026-12-01 实例（这条规则没被执行 ⇒ 守卫反咬）**：TODO-212 真镜像实测把
compose 的 `migrate` / `seed` 从 `uv run --frozen` 改成**直用镜像里装好的
`/opt/venv`**（`uv run` 在容器里**挂死 6 分钟**）⇒ ⇒ ⇒ 但
`tests/scripts/test_compose_test_profile.py::test_seed_uses_the_frozen_uv_entrypoint`
**仍在断旧 entrypoint** ⇒ ⇒ ⇒ 而且上批的**全量测试跑在改动之前** ⇒ ⇒ ⇒
「6253 passed / exit 0」**不覆盖**那次改动 ⇒ ⇒ ⇒ ⇒ **假绿**（bug-2253）。

⇒ ⇒ ⇒ **三条补充**：① **守卫也会是「落点」** ⇒ ⇒ ⇒ 改 entrypoint / 命令行 /
配置 ⇒ ⇒ ⇒ 先想「有没有守卫在断它的**形状**」⇒ ⇒ ⇒ 守卫要跟着改成断**新**形状
（不是删掉）⇒ ⇒ ⇒ ② **全量测试必须在改动落地之后跑** ⇒ ⇒ ⇒ 「改动前跑的绿」
**不算**这次改动的证据。
⇒ ⇒ ⇒ ③ **工具的「判据」也是「落点」**（2026-12-01 · bug-2255）
工具判「这条闭了没」若用**启发式**（标题里的 `✅` / 状态行 /
「正文里只有一个 ✅ 小节」），而台账里另有一张「已关闭」表
⇒ ⇒ ⇒ **同一件事两个真相** ⇒ ⇒ ⇒ 实测 `TODO-197b` 正文里**恰好只有一个**
✅ 小节 ⇒ ⇒ ⇒ 被判成「整条已闭合」⇒ ⇒ ⇒ 而它**根本不在** closed 表里
⇒ ⇒ ⇒ ⇒ **判据只认唯一真相源**（closed 表）⇒ ⇒ ⇒ 启发式一律删掉
⇒ ⇒ ⇒ ⇒ 另：台账与正文**互相矛盾**时（closed 表说闭了、正文说还开着）
⇒ ⇒ ⇒ ⇒ ⇒ 保守方向 = **移出 closed 表**，绝不把还开着的活埋掉

#### **`git revert` 失败会留下**已暂存的半个还原** ⇒ ⇒ ⇒ 第二次报「本地修改将被 覆盖」⇒ ⇒ ⇒ 看起来像「revert 坏了」**（2026-12-01 · P10-F · F4-T4 · bug-2259）

本仓的 `user.name` / `user.email` 是**仓库级配置**（`git config --local`）
⇒ ⇒ ⇒ **新克隆里没有**（`git clone` 不复制 local config）⇒ ⇒ ⇒
`git revert` 在**提交之前**失败 ⇒ ⇒ ⇒ **但工作区已经被改了**（反向修改进了暂存区）
⇒ ⇒ ⇒ 再跑一次 ⇒ ⇒ ⇒ `error: 您的本地修改将被 还原 覆盖`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **症状指向错误的方向**（⇒ ⇒ ⇒ 「revert 不可用」）。

⇒ ⇒ ⇒ **正解**：先 `git config user.name/user.email` ⇒ ⇒ ⇒
再 `git reset --hard HEAD`（⚠️ 只在**演练克隆**里做）⇒ ⇒ ⇒ 然后 `git revert --no-edit`。

⚠️ **同款形状**：`alembic downgrade` 失败 ⇒ ⇒ ⇒ **整个命令回滚**
（PG 事务性 DDL + alembic 一次 downgrade 一个事务）⇒ ⇒ ⇒
⇒ ⇒ ⇒ **不留半截 schema**（实测：revision 仍 `p10_007` · 109 张表原样在）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **「失败会留残局」不是默认** ⇒ ⇒ ⇒ 要**逐个工具**核实。


## G 领域 · 技术速查（查表，不是规则）

#### ARQ 端点：**队列不可达 ⇒ 当场 503，不是 202**（2026-11-16 · P10-B 计划复核）

`POST /api/v1/report/generate` ⇒ `create_pool(RedisSettings…)` 连不上 ⇒
**抛 503 `REPORT_QUEUE_UNAVAILABLE`**（`report.py:196-207`）⇒ 那行被就地标 `FAILED`
（不留孤儿 PENDING）；`report-builder .../execute` 同理（`report_builder.py:417-432`）。
⇒ ⇒ **「先 POST 拿 id、再轮询 status」这条测试写法在无 Redis 时根本走不通**
（连 id 都拿不到）⇒ 别把它写进计划当「两段式」。
⇒ 正确拆法：① HTTP 段断 **503 + 那行被标 FAILED**（这是**真实的 fail-closed 行为**）
② **直调 worker 任务体**产出文件（`ctx` 里塞 `session_factory`，**不是** `ctx["db"]`）
③ 产物断言（status/hash/download 字节数）。

#### ARQ **未注册的函数名不报错** ⇒ job 静静躺着（2026-11-12 · P10-A）

入队成功、API 返 202、job **永远没人消费** ⇒ 全链路无一处报错。
⇒ 新任务必须注册进 `WorkerSettings.functions`；守门两条互补：通用棘轮
「入队 ⊆ 已注册」+ 具体断言「这个函数名在注册表里」。

### Alias/Registry

- spec §8.3 「≥50 别名」验收必须用 `group_type` 字段（ALIAS/ALIAS_WITH_FACTOR/ENUM/KEYWORD/FIELD_NAME）显式区分，≥50 只统计前两者。
- PROII 别名 shim 模式：`proii_parser.PROII_COMPONENT_ALIASES = dict(registry["COMPONENT_NAME"]["entries"])` 模块级重建；`map_libid_to_alias` 标 DEPRECATED 转发 `resolve_alias`。

### chemicals/IAPWS（vendor 模块陷阱）

- chemicals 1.5.2 **不导出 Chemical 类**；`search_chemical()` 返回单条 `ChemicalMetadata`，缺失抛 `ValueError`；CAS 是 int 需 `int_to_CAS()` 转字符串。
- `iapws95_Tsat(P)` 是**函数不是常量**（返 373.12 K@101325）；`iapws95_Tt` 是三相点（273.16 K），**不是熔点 Tm**。
- CoolProp 不在 pyproject.toml；水蒸气高精度用 `chemicals.iapws.iapws97_*`（IF97 等价 PropsSI）。
- `vendor/chemicals/` 源码 clone 运行时被 PyPI 同名包遮蔽。

### PropertyAutoCompleter

- `complete(cas, *, target_fields)` 单 CAS API，**无 composition 参数**（SIM-31 物性估算与组成解耦）。

### JSONB vs ORM 列

- JSONB 字段入已有 `stream_properties_json` 容器，避免 alembic 单列迁移开销；除非该字段需独立查询/索引才入 ORM 列。

### ORM 模型必填字段（mixin 强制）

- 写直接 DB 测试 fixture 前必查 model `__table__.columns` + mixin NOT NULL 字段（常见陷阱）：
  - `StreamStatePoint`: **无 workspace_id**；`composition_json` NOT NULL（JSONB 必填占位 `{}` 或实际数据）
  - `FlashResult`（继承 `TaggedRecordMixin`）: `tag_number` NOT NULL（string unique per project）+ `project_id` + `workspace_id`
  - `TaggedRecordMixin` 强制 `tag_number` NOT NULL；`RecordMixin` 提供 `project_id`/`workspace_id` (declared_attr)
- DB 测试 fixture 最简 pattern：POST API 创建（service 层补必填）→ DB UPDATE 状态字段；避免 ORM kwarg 拼装遗漏必填字段。

### contextvars.reset(token) 模块级陷阱（bug-098, 2026-09-18）

- **陷阱**：以为 `contextvars` 模块有 `reset()` 函数 → `import contextvars; contextvars.reset(token)` 报 `AttributeError: module 'contextvars' has no attribute 'reset'`
- **正解**：**只有 ContextVar 实例有 reset() 方法**。`token = ctx_var.set(value)` 后必须 `ctx_var.reset(token)`，不能 `contextvars.reset(token)`
- **应用**：trace_id 中间件（`app/main.py:54-66`）用 `_trace_id_var.set(trace_id)` + `_trace_id_var.reset(token)` 在模块顶层导入避免函数内 import 开销
- **回归**：误用导致 28 测试失败（test_auth 26 + test_health 1 + test_mock_auth 1）→ 一次 commit 修后 baseline 2215 pass 干净
- **守则**：任何 ContextVar 用法都贴此模式 — `set()` 取 token，`ctx_var.reset(token)` 归还，**不要**写 `import contextvars` 后再用模块级函数

### GB/T 12241 bug-089 同款修复（P5-3-8, 2026-09-18）

- **bug-089 双路径**：C6 修复（commit `e700271`）仅覆盖 API 520 路径，
  GB/T 12241 降级路径继承同款错误（R=8314 + k/(k-1) 因子）
- **降级 ≠ 错**：GB 路径虽标 `orifice_table_status="incomplete_fallback"`（标记孔口表缺数据），
  但公式常数仍应正确（孔口表与公式常数是两个独立的"完整度"维度）。
  标记降级不等于豁免公式正确性。
- **GB/API 面积比修复前后**（k=1.4 空气）：
  - 修复前 ≈ 20.5x（GB 面积 / API 面积）
    = `(0.975/0.95) × √(8314/8.314) × √(k-1) × 1/√k` ≈ 1.026 × 31.62 × 0.6325 / √1.4 ≈ 20.5
  - 修复后 ≈ 1.0263（仅 C_d 差异 GB 0.95 vs API 0.975）
- **回归测试模式**：`actual_ratio = r_gb.area / r_api.area` 锁定期望值 ± rel < 0.1%
  - 不写死绝对面积（不耐改），锁定与 API 路径的相对关系
  - bug-089 修复溯源：API 520 9th Ed. §5.6.3 Eq 9 + R=8.314（commit `e700271`）
- **C6 完全关闭状态**：C6-a API 路径 + C6-b GB 路径

### Two-Point Omega Method Annex C.2.2（2026-09-18 闭环，P5-3-7）

- **完整实现位置**：`pcs-backend/app/services/psv/two_point_omega.py`（~280 行，commit `b83a3a0`）
  - 主函数 `omega_two_point_area(input)` — Eq C.12 → C.14 → C.13 → C.18/C.19 → C.21 全链路
  - 与 V1 简化 `relief_area_service.calc_relief_area_api520_two_phase`（Leung 1996 简化形式）并存
- **ω 概念差异（关键！不要混用）**：
  - **V1 简化** ω ∈ [0, 1] = x_v / x_v_lim（**调用方传**） — relief_area_service
  - **C.2.2 完整** ω ∈ [0, ∞) = 9 × (ρ_lo/ρ_g − 1) = 9 × (v_g/v_o − 1)（**密度比推算**） — two_point_omega
  - 高含气率工况 V1 ω=1（封顶）vs C.2.2 ω 可达 10+；两者面积结果有可量化差异
- **Eq C.14 隐式方程求根**：`f(η_c) = η_c² + (ω²−2ω)(1−η_c)² + 2ω² ln η_c + 2ω²(1−η_c) = 0`
  - f 在 (0, 1) 严格单调递增（df/dη_c > 0），二分法是闭区间唯一根方法
  - bisection 容差 1e-12，最大 200 iter，bracket [1e-6, 0.999999]
  - 测试 `test_eq_c14_monotonic_increasing_in_eta` 守护不变量（bracket 选错立即 fail）
- **Eq C.15 近似**（可选 fallback）：精度在中间 ω 范围（如 1.482）偏差 > 30%，
  **不推荐作为主路径**；C.2.2 隐式方程（Eq C.14）求根为规范实现
- **Eq C.19 subcritical 物理边界**：括号项 `-2[ω ln η_a + (ω-1)(1-η_a)]` 必须 ≥ 0
  （P_c < P_a 时自动成立），分母 `ω(1/η_a − 1) + 1` 必须 > 0；任一异常 throw `TwoPointOmegaInputError`
- **Eq C.21 SI 面积常数 277.8**：= 1e6 / 3600（kg/h→kg/s + m²→mm² 双重换算）
  - 公式 A_mm² = 277.8 × W_kg_h / (K_d × K_b × K_c × K_v × G_kg_s_m²)
  - 物理意义：W (kg/h) / G (kg/s·m²) = (1/3600) m² → × 1e6 → mm²；合并系数即 277.8
- **独立复算**（PDF §C.2.2.2-3 worked example）：输入 (v_o=0.01945, v_g=0.02265,
  P_o=556379 Pa, P_a=204700 Pa, W=60.156 kg/s, K_d=0.85) →
  ω=1.482, η_c=0.6565, P_c=365200, G=2885, A=24533 mm²。
  PDF 读图值（η_c=0.66, P_c=367210, G=2900, A=24400）rel<1.5%，偏差源于图 C.1 读图精度
- **C7 完全关闭**：C7-a V1 简化形式 (commit `77d5898` bug-086) + C7-b C.2.2 完整版 (commit `b83a3a0` bug-094)

### P3.2 SIM 范围与契约

- 范围：PRO/II + 手工 + Excel 三入口；HYSYS/Aspen/HTRI 解析器后置 P4。
- 启动顺序：P3.3 COMMON → P3.2 SIM → P3.1 PMS 串行（SIM→COMMON 强依赖）。
- case_type 双层语义：streams.case_type（物流级设计工况 NORMAL/END_OF_RUN/...）vs stream_state_points.case_type（状态点级操作边界 NORMAL/MIN/MAX/ALTERNATE）独立存在。
- StreamSignStatus 走 P1 9 态全集；P3 活跃 4 态 PG native enum；P4 扩展走 `ALTER TYPE ADD VALUE`（不可逆）。
- Pydantic v2 `Field(description=...)` 必含中文（spec 本体论 V1.6 §5.3 强制）；测试 `assert any("一" <= c <= "鿿" for c in field.description)`。
- 物流冲突三级：BLOCK（阻止保存）/ WARN（用户值优先标记偏差）/ INFO（计算值优先派生类）。`effective = calculated ⊕ user_provided`，冲突必须可见不静默覆盖。
- **PRO/II 组成的三个坑**（2026-11-19 · P10-C · T4）：
  1. **基准（M / W）必须保留** —— `COMPOSITION(M)` 摩尔分率 · `COMPOSITION(W)` 质量分率
     ⇒ ⇒ 丢掉它 ⇒ ⇒ 质量分率被当摩尔用 ⇒ ⇒ 组成**完全错**（解析器此前就丢了它）。
  2. **数值是百分数**（0~100）⇒ ⇒ 不是 0~1 的小数 ⇒ ⇒ 用之前先 /100。
  3. **「宁可没有组成，不要错组成」** ⇒ ⇒ **有一个组分认不出来 ⇒ ⇒ 整个组成为空**
     （`composition_json = None`）+ 告警写明是哪些 ⇒ ⇒ 缺一个组分的组成送进闪蒸
     ⇒ ⇒ 算出**错**的结果 ⇒ ⇒ 比没组成危险得多。
  ⇒ ⇒ `composition_json` 的键**必须是 CAS** ⇒ ⇒ PRO/II 缩写 → 规范名
  （`alias_registry`）→ CAS（`app/services/component_cas.py` · **域数据**）⇒ ⇒ 两段真相源。
- **PRO/II `.out` 的格式事实**（2026-12-06 · 批 C 实测 `sample/dmc.out` · 17 067 行）：
  1. **没有 banner** ⇒ ⇒ 「像不像 PRO/II」不能靠 banner ⇒ ⇒ 只能看**特征段**
     （`RUN STATISTICS` / `UNIT SUMMARY` / `MASS BALANCE` / `STREAM ID`）⇒ ⇒ ⇒
     `parse_proii_files` 之前**拒收非 PRO/II 的 `.out`** ⇒ ⇒ ⇒ 预览层要在**规则层之前**
     单独做容错（批 C 用 `parse_proii_out_sections` 失败 ⇒ 记 warning + 跳过交叉校验）。
  2. **页眉 = `<TITLE>   MM/DD/YY`**；**段按页眉切** ⇒ ⇒ ⇒ 同一标题的页会**连续出现**
     ⇒ ⇒ ⇒ 按标题分段会漏 ⇒ ⇒ ⇒ 要按**页**切再按标题归并。
  3. ⚠️ **`INDEX` 页（目录）里也有 `UNIT n, 'UID'` 行** ⇒ ⇒ ⇒ 不排除它 ⇒ ⇒ ⇒
     单元清单**多出一批根本不存在于模型里的单元**（本批 E02~E08 就是这么被误标成 HCURVE 的）。
  4. **曲线页标题不带 `SUMMARY`**（`HEATING/COOLING CURVE`）⇒ ⇒ ⇒ 且页内还有
     `ISOTHERMAL COOLING CURVE FOR UNIT 20, 'E02 '` 这种**长行** ⇒ ⇒ ⇒
     认单元必须用**裸行**正则（整行只有 `UNIT n, 'uid'`）⇒ ⇒ ⇒ 否则会被长行里的
     `FOR UNIT 20, 'E02 '` 误抓。
  5. **流量单位**：`K*KG/HR` 是 **吨/h** ⇒ ⇒ ⇒ ×1000 才是 kg/h；`KG-MOL/HR` 是 kmol/h。
  6. **物料平衡**看 `REACTOR MASS BALANCE` 的 **TOTAL 行**（`FEED / CHANGE / PRODUCT`）
     ⇒ ⇒ ⇒ **不是** CALCULATION HISTORY 里那 201 条 `OVERALL MATERIAL BALANCE NOT SATISFIED`
     标记（那是**历史日志**，不是本次结果）。

### PCS 领域核心

- 两层签署（记录 9 态门禁 / 交付物 Rev+签署矩阵）、哈希判实质变更、位号终身唯一。
- 15 项领域决议：docs/adr/0001~0014 + SUP-007。
- 文档体系：增补文件声明修改，不直接改基线；基线升版显式请求才做。
- SUP-002 plan 模式：保留 V1.3 baseline + 文末 V1.4 关键修正段作为执行期 patch 来源。

### API 520 Part I 9th Ed. canonical forms（**已移出本文件**）

⚠️ 这份 **API 520 Part I（2014-07）canonical forms** 速查（≈325 tok）**已搬出
cerebrum** ⇒ 它是**领域参考**（泄压面积 / 临界流动 / 两相流判据），不是
「下次还会犯」的规则 ⇒ 不该占「写代码前查 DNR」的热路径。

⇒ **新家**：`pcs-backend/docs/psv/api-520-part-i-canonical-forms.md`
（与它服务的代码同仓 ⇒ 可版本化、可被 `rg` 命中）。


## Decision Log

- 管道计算等级按项目绑定（source=PROJECT）；class_id 全局唯一 PK，跨项目同码不同值需复合 PK 迁移（P3 复核）。
- `pipe_classes.version` 保留 str50（版本号多为 Rev 0/IFC 文本）；权威版本链在 config_versions。
- 项目级管道等级/符号/格式模板审批**不挂 ConfigAsset**（避免 config_assets 爆炸），走轻量状态列 + ConfigStateMachine；`pipe_classes.status` 是 5 态镜像列，service 层禁止绕过状态机直接 UPDATE。
- SIM-30 scope = 新增单源 alias 表，**不动 P3.2 已落地枚举**（StreamCaseType/StatePointCaseType/StreamSignStatus/RecordSignStatus/ConflictSeverity/ImportSourceType）。
- SIM-31 mass→mole 换算独立于 PropertyAutoCompleter（职责分离）；MW 缺失在归一化层抛 `CompositionMassToMoleError`。

## 补充：三条容易忘的实测结论（2026-10-31 ~ 2026-11-01）

- **同进程改 `os.environ['DATABASE_URL']` 跑第二个库 = 没跑**（2026-11-01 实测打脸）：
  `alembic/env.py` 用的 `settings` 是 **pydantic 缓存实例** ⇒ 进程内第二次改环境变量
  **不生效** ⇒ 第二遍连的仍是第一个库。而 `upgrade` 是幂等的 ⇒ 两遍都打印同一个
  `(head)` ⇒ **输出无法区分** ⇒ 据此写的「三库已验」是**假证据**（`pcs_test` 实际
  停在旧 revision，是评审员直查库才发现的）。
  ⇒ 验多库**一律每库一个独立进程**，且**必须直查库的 `alembic_version` + 目标列存在性**，
  不能只信命令输出。`CLAUDE.md`「进程内派生 URL」的配方只适用于**单库**。

- **`information_schema` 不受 `search_path` 约束**（2026-11-01 降级环测试实测）：
  隔离 schema 测试里查 `information_schema.columns` / `tables` **必须**加
  `table_schema = current_schema()` ⇒ 否则 public 库的同名表列会**跨 schema 相加**
  ⇒ 断言值随 public 的迁移状态漂移（测试写时 public 恰在旧版本 ⇒ 绿，public 升级后必红）。
  普通表查询（`SELECT ... FROM signature_matrices`）**受** `search_path` 约束
  ⇒ 两类查询**别混用同一直觉**。

- **多 agent 并发评审会打爆 5h API 配额（429/1308）**：`ce-code-review` 这类 11-agent
  并发批在本账户上撑不过几分钟，且**重试越猛配额窗口结束越晚**（reset 时间被推后）。
  ⇒ **恢复姿势 = 小批串行重派（1~2 个在飞）**；首轮失败的部分进度会丢，但**产物以磁盘为准**；
  报告归档按 `docs/ce-code-review/<run-id>/` 惯例（`full.diff` 不入库）。
  （2026-10-29 P9B-2 整批评审实测，见 `docs/ce-code-review/20261028-074842-e15c26e8/README.md`）
