# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-15（第 **118** 轮 ·
> **裁决实施批 B 落地完毕**（3 个任务 + 整分支评审**修复轮** + 批末车道抓到的一条夹具缺陷）⇒ 四条车道全绿
> ⇒ **CRITICAL 0 · HIGH 0** ⇒ 台账 **还开 28 条** / **已闭 246 条**
> ⇒ ⚠️ **只在 `main`（本地）· 未 push**
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

✅ **裁决实施批 A / B 两批都已落地并通过批末闸门** ⇒ ⇒ ⇒ **下一段 = 剩余实施批**：

1. ⭕ **实施批 · 有序依赖**：`TODO-238` →（`TODO-240` 新增发布端点并挂闸）⇒ **顺序 238 → 240**
2. ⭕ **实施批 · 配置面**：`TODO-206` 挂 config 资产（**须定 `ProjectTemplate.status` 与 `ConfigAsset.status` 的单一真相源**）·
   深审代录闸 ⇒ 落地 `customer_approval_config`（按项目配置）· `TODO-219` 开 autoescape（**连带删 `sast_exemptions.json` 那条豁免**，否则 C2 红）
3. ⭕ **实施批 · 大件（要单独排时间窗）**：`TODO-220` 升 react-router v7（**必须连带浏览器回归**：路由逐条 200）·
   `TODO-287` 换 **trixie**（两个 Dockerfile + 重解 digest + **全量回归**；按 **trivy** 口径）·
   `TODO-026` 按仓内 **12 类**全做 `data_sheet_json`（**须登记 SPEC 修订**）· `TODO-040` 图形层 + 拓扑持久化端点
4. ⭕ **实施批 · 镜像**：`TODO-292` 构建镜像**排除 vendored Rust GUI 目录**（+ 扫描闸说明）· `TODO-293` pip 自身 6 条 CVE
5. ⭕ **实施批 · 存量回填**：`TODO-297` 存量 `report_files.file_sha256` 一次性回填脚本（**不得重写文件**）
6. ⭕ **实施批 · 夹具收敛**：`TODO-141` 全量测试迁 `strict_client`（**棘轮只许降**：102 ⇒ 用 `client` 的文件数）·
   `TODO-288` `spec/` 的 `source_type` 词表 ⇒ 代码 13 值 · `TODO-289` 68 个手写类型迁契约派生 ·
   `TODO-290` 真实 LDAP 登录前端入口 · `TODO-284` / `TODO-283` 词表失真
7. ⭕ **交人残留（**非代码**）**：`TODO-224` 备份（**RPO 无界 = 已知接受的风险**）·
   `TODO-225` 告警（维持现状 ⇒ **SPEC 第 6 条验收不达成**）· `TODO-226` 应急联系人（**只填角色 · 实名不许代填**）·
   `TODO-148` 内网网段 · `TODO-150` AI 权限（**等 ADR-0050 落地** ⇒ 串行）·
   `TODO-299`（矩阵的目的 vs 具体版本无约束 · **待产品定词表**）
8. ⭕ **另立一轮**：`TODO-280` PG 车道 WS 用例**偶发红**（偶发率未量）· `TODO-167` 余 `src/mocks/` 36 + `env.ts` 4 ⇒ 保留 ·
   `TODO-300`（批 B 评审 4 条 MINOR · 延后）· `TODO-286`（RBAC/限流下沉 `services` · 裁决维持现状）

---

## ✅ Done（第 118 轮 · **裁决实施批 B** · 2026-12-15 · **本地未 push**）

| 段 | 落地 |
|---|---|
| **Task 1**（`TODO-291` #9）| 签署矩阵闸：**只比 `doc_type`**（`DELIVERABLE_MATRIX_TYPE_MISMATCH` · 409）⇒ `version_purpose` **降级为描述**（矩阵词表 ≠ 交付物 13 值版本目的词表 ⇒ 硬卡 = 拦下真实数据）⇒ 删 `DELIVERABLE_MATRIX_PURPOSE_INVALID` ⇒ commit `9b70cc9` |
| **Task 2**（`TODO-296`）| 导入向导确认步**三个计数全显示**（零值也显示 · 非零高亮）⇒ 纯前端、无契约变更 ⇒ commit `1a38286` |
| **Task 3**（`TODO-298`）| 批 A 评审 7 条 MINOR 全修（404 写法 · 前端错误信封 · 词表 f-string · 同码多站点 message 确定性 · mock 404 契约覆盖 · 契约 404 体 schema ⇒ **滚基线 + 重生成 `api.d.ts`**）⇒ commit `31b56bbc` |
| **整分支评审** | 范围 `6fb6748..31b56bb` ⇒ **3 Important / 4 Minor / Critical 0** ⇒ 三条 Important **同一趟修完**（每条先红后绿）|
| **① Important ①** | 矩阵闸的第二道比对拿**交付物的 13 值版本目的词表**卡**矩阵的目的列** ⇒ 拦下真实数据（E2E 种子 `vp=DESIGN`）⇒ 该列只描述不判定 · 码删除（RED：2 failed → GREEN：23）|
| **② Important ②** | `doc_type` 是**自由文本** ⇒ 改它会让所有已绑定的交付物**永久签不出去** ⇒ `SignatureMatrixService.update_matrix` 加**写入侧闸**（409 `SIGNATURE_MATRIX_DOC_TYPE_IN_USE`）（RED：PcsError 未抛 → GREEN：23）|
| **③ Important ③** | M-4 的「众数优先」把通用码 `HTTP_400` 选成「空文件」⇒ 复制粘贴一处 raise 就能翻转已发布词表 ⇒ `_pick_message` 改**最长优先** → 最长组内众数 → 同频字典序最小（RED：'空文件' ≠ 'v1 和 v2 不能相同' → GREEN：23）|
| **④ 批末车道抓到** | 批 B 新建的守卫文件用了 `client` fixture ⇒ ① 口径闸红 ② **棘轮反弹**（103 > 102）⇒ ⇒ ⇒ **不抬棘轮**（抬 = 放松守卫）⇒ 改**迁到 `strict_client`**（真跑项目守卫）+ `auth` 夹具显式 `grant_actor_project("test-user", …)`（RED：默认车道 2 failed → GREEN：17）|
| **⑤ 批末闸门** | 车道 **4 条全 exit 0**（见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-15-ruling-batch2.md`）⇒ **闸门 9 条 + 契约门 G-08 全 0** ⇒ 前端 typecheck/lint 0 · vitest **150 文件 / 1308** · 浏览器 55 路由可达 |
| **⑥ 台账/留痕** | `TODOS.md` **还开 28 / 已闭 246**（`check_todo_ledger.py` exit 0 · `slim_todos.py` 归档 2 条）⇒ 新登记 **`TODO-299`**（矩阵目的 vs 具体版本 · 待产品裁决）· **`TODO-300`**（批 B 评审 4 条 MINOR）⇒ 实施台账逐字复制进 **`docs/ce-decisions/2026-12-14-ruling-batch2-implementation-ledger.md`**（`.superpowers/` 是 gitignore ⇒ 删工作区即丢记录）|
| **⑦ 收尾** | 批末默认车道**最终复跑** **7717 passed / exit 0**（含新增 `test_slim_todos.py` 4 例）⇒ 缺陷补记 **bug-2381**（`slim_todos.py` 静默吞手写段落 · `726ee847`）· **bug-2382**（批 B 守卫文件误用 `client` ⇒ `6b09c9fb`）⇒ 本批 SDD 工作区**已删**（记录在仓内台账）|

---

## Context

- 分支 `main` · **本地未 push**（`origin/main` 仍 `4aa24eaf`）⇒ 两批共 40+ commits 待推。
- ⚠️ **PG 车道与 E2E 车道互斥**（同一库 `pcs_pgtest`）⇒ **严格串行**（PG 先 · E2E 后）⇒ 入口**只有**
  `scripts/pytest_pg.sh` / `scripts/pytest_e2e.sh`（`pg`/`e2e` 标记在默认车道被**静默 skip**）。
- ⚠️ **pytest 输出被重定向时块缓冲** ⇒ 日志**落后**真实进度 ⇒ **像卡住其实在跑**（本会话误判过）。
  ⚠️ 且 **`setsid nohup … &` 起的进程会被杀** ⇒ 长跑车道用 Bash 工具的 `run_in_background`（别用 setsid）。
- ⚠️ **跑车道时别并发别的 CPU 任务**（假红都是**墙钟型** ⇒ 先怀疑争用；**值型断言 ⇒ 真缺陷**）⇒ **假红必须独占复跑**
  ⇒ **闸门脚本别与车道并发**；只读文档检查不碰 DB ⇒ 可并发。**跑测试时别改源码** · `.env` 口令**不上命令行**。
- ⚠️ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程改 `DATABASE_URL` 不生效 ⇒ **假绿**）
  ⇒ 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库** · **永不用** `Config.set_main_option('sqlalchemy.url', …)`。
- ⚠️ **改 ORM 列 ⇒ 重生成 `docs/schema_compact_orm.md`**（否则默认车道红）· **改契约 ⇒ 滚 `openapi-baseline.json`**
  · **改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **新写 `tests/api/v1/**` 的文件 ⇒ 用 `strict_client` 而不是 `client`**（`client` 把项目守卫 mock 成永远 True
  ⇒ 测不出守卫缺陷）⇒ ⇒ ⇒ `strict_client` **不补授权** ⇒ 必须显式 `grant_actor_project("<token 的 sub>", project_id)`
  ⇒ ⇒ ⇒ 否则 404。⚠️ **用 `client` 的文件数是只许降的棘轮**（`test_client_fixture_usage_guard.py` · `CLIENT_FILE_BASELINE = 102`）
  ⇒ ⇒ ⇒ **不许抬它来消红**。
- ⚠️ **规则类知识在 `.wolf/cerebrum.md`** ⇒ 按主题查别通读 · 新教训并进已有条目（**零新条目**）· **归档 ≠ 作废** · **别用行号引用**。
