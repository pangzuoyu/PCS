# SDD ledger — plan: docs/superpowers/plans/2026-12-14-ruling-implementation-batch2.md

Pre-flight: no shared interfaces (Task 1 后端矩阵闸 / Task 2 前端导入计数 / Task 3 七条 MINOR 三者互不消费对方产物)
Task 3 的 M-7 滚契约产物（openapi.json · openapi-baseline.json · 前端 api.d.ts）⇒ 排在 Task 2 之后 ⇒ 不动 Task 2 的类型

Fact-gathering（实施前已跑，只读）：
- 存量矩阵比对（裁决 §3 的止损点）⇒ 交付物 0 行 · 矩阵 2 张 · `version_purpose` 不匹配 0 · `deliverable_type != doc_type` 0 · 未绑定 0
  ⇒ 严格闸不打断任何现有数据（RECORD 矩阵 vp=PUBLISHED / TPL 矩阵 vp=DRAFT 都**未被交付物引用**）
- 唯一建交付物的路径 = `change_notice_service.create_change_notice`（deliverable_type=CHANGE_NOTICE · vp=ISSUED_FOR_CHANGE · 矩阵 CHANGE_NOTICE_3_LEVEL doc_type=CHANGE_NOTICE vp=ISSUED_FOR_CHANGE）⇒ 天然匹配
- RECORD 矩阵（vp=PUBLISHED）只被**记录签署流**消费（`resolve_project_matrix`），**不经 Deliverable.matrix_id** ⇒ 不受影响
Task 1: complete (commits 6fb6748..9b70cc9, tests: uv run pytest tests/api/v1/test_deliverable_matrix_scope_gate.py tests/api/v1/test_deliverable_issue.py -q → 29 passed, 3 warnings in 13.93s)
Task 1: Ruling: 矩阵闸的第二道比对**不比**「矩阵的 version_purpose == 本次请求的 version_purpose」——既有契约 `test_second_purpose_gets_rev_two`（同一交付物换目的 ⇒ rev 递增）要求换目的合法 ⇒ 严格相等 = 把合法流程拦死（裁决自己写的「错则代价」）⇒ 改成「矩阵声明的目的必须在 13 值版本目的词表内」（PUBLISHED / DRAFT 是矩阵词表的值、不是版本目的）—— 代价：矩阵的 purpose 与**具体版本**之间仍无约束（同一张矩阵可签多种目的）⇒ 若产品要求「一张矩阵只服务一个目的」，需另立一条 TODO
Task 2: complete (commits 9b70cc9..1a38286, tests: npx vitest run tests/pages/sim/ImportWizardPage.counts.test.tsx tests/pages/sim/ImportWizardPage.import.test.tsx tests/pages/sim/ImportWizardPage.test.tsx →    Duration  2.44s (transform 163ms, setup 335ms, collect 4.11s, tests 1.12s, environment 723ms, prepare 208ms))
Task 3: complete (commits 1a38286..31b56bb, tests: uv run pytest tests/services/test_meta_error_code_message_quality.py tests/api/v1/test_batch_endpoints_404_contract.py -q → 12 passed, 3 warnings in 3.83s)
Task 3: 前端侧同批验证（tests: npx vitest run → 150 files / 1308 passed；npm run typecheck clean；npm run lint clean）
Task 3: Ruling: M-6 的用例**另起文件** `tests/mocks/batch-submit-404.test.ts`（计划写的是「在 `tests/mocks/handlers.test.ts` 加一条」）—— 理由：该文件已 700+ 行且聚合了 meta / 契约 / 源码扫描三类守卫；M-6 需要**驱动 handler 真跑**（`handler.run()`）与**同源 URL**（msw 拿绝对 URL 比路径）⇒ 独立文件更清楚 —— 代价：`handlers.test.ts` 里看不到这条守卫 ⇒ 将来若有人重构 mock 目录结构，需同步迁移该文件
Task 3: Ruling: M-3 / M-4 的实现**先于**测试落地 ⇒ 用 `git stash push app/services/meta_service.py` 把实现撤掉、跑新测试**看到红**（9 failed / 1 passed）、再 `stash pop` ⇒ 回到 GREEN ⇒ ⇒ ⇒ 保持了「先红后绿」的实质，但**顺序**是补的

Final review: 整支评审（review-package · base 6fb6748 · head 31b56bb）⇒ 3 条 Important + 4 条 Minor ⇒ Critical 0
Final: fixed Important ① —— 矩阵闸的第二道比对拿**交付物的 13 值版本目的词表**去卡**矩阵的目的列** ⇒ 矩阵词表（DESIGN / PUBLISHED / DRAFT）与之**不同** ⇒ E2E 种子矩阵（vp=DESIGN）会被拦 ⇒ E2E 车道直接红 ⇒ ⇒ ⇒ 该列**只描述、不判定**、删掉 `DELIVERABLE_MATRIX_PURPOSE_INVALID` ⇒ 闸只比 `doc_type`（RED：2 failed（200≠409）→ GREEN：23 passed）
Final: fixed Important ② —— `doc_type` 是**自由文本**、可随手改 ⇒ 改完之后**所有**用这张矩阵的交付物**永久签不出去**（唯一恢复办法 = 把矩阵改回去）⇒ ⇒ ⇒ 在 `SignatureMatrixService.update_matrix` 加**写入侧闸**（409 `SIGNATURE_MATRIX_DOC_TYPE_IN_USE`，只拦「`deliverable_type` 与新 `doc_type` 不一致」的那些）（RED：PcsError 未抛 → GREEN：23 passed）
Final: fixed Important ③ —— M-4 的「众数优先」规则把通用码 `HTTP_400` 选成「空文件」（窄场景短句重复两次）⇒ ⇒ ⇒ 复制粘贴一处 raise 就能翻转已发布词表 ⇒ ⇒ ⇒ `_pick_message` 改为**最长优先** → 最长组内众数 → 同频字典序最小（对复制粘贴免疫）（RED：'空文件' ≠ 'v1 和 v2 不能相同' → GREEN：23 passed）
Final: minor (deferred): #5 `http` / `ui_behavior` 仍取「先扫到的」⇒ 依赖 `glob` 顺序（文案已不受影响）
Final: minor (deferred): #6 `DELIVERABLE_MATRIX_NOT_FOUND` 实际不可达（矩阵 NOT NULL + FK）+ 409 语义偏硬 + 未被断言
Final: minor (deferred): #7 契约的 404 体（`oneOf`）与守卫的批次结果体**形状不一致** ⇒ 需通用 `ErrorResponse` schema（TODO-096）
Final: minor (deferred): #8 导入结果**恒显示**成功 Alert（裁决 §6「下一步做什么」未落地）· 跳过色用 gold 而非计划里的 grey · `color` prop 未验证
Fix-pass 追加（批末**默认车道**抓到 · 非评审项）：`tests/api/v1/test_deliverable_matrix_scope_gate.py`（批 B Task 1 新建）用了 `client` fixture ⇒ ⇒ ⇒ ① **口径闸**红（缺 `# client-ok:` 理由）② **棘轮反弹**（用 `client` 的文件 **103** > 上限 **102**）⇒ ⇒ ⇒ 默认车道 **2 failed**（其余 7711 passed）
Fix-pass 追加: Ruling: **不抬棘轮**（把 `CLIENT_FILE_BASELINE` 从 102 抬到 103 = 放松守卫）⇒ ⇒ ⇒ 改**迁到 `strict_client`**（真跑项目守卫 · 不 mock）⇒ 并让 `auth` 夹具显式 `grant_actor_project("test-user", project_id)`（`strict_client` 不补授权 ⇒ 没授权就是 404）—— 代价：`strict_client` 的 app 是**裸 FastAPI**（无 `client` 那套中间件/依赖覆盖）⇒ ⇒ ⇒ 若将来某个端点依赖 `client` 夹具独有的注入，本文件会 404 ⇒ ⇒ ⇒ 届时需单独处理（RED：默认车道 2 failed → GREEN：17 passed · `test_deliverable_matrix_scope_gate.py` + `test_client_fixture_usage_guard.py`）
Fix-pass 追加（批末**台账更新**时踩到 · 工具级缺陷）：`scripts/slim_todos.py` 剥旧「还开着的条目」索引块时是「从 `## 📋` **一路跳到下一个 `#` 开头的行**」⇒ ⇒ ⇒ ⇒ **表格之后、下一个标题之前**的**手写段落**（本轮的「进展摘要」）被**一起删掉**⇒ ⇒ ⇒ ⇒ 脚本**不报错** · 闸门照样绿 ⇒ ⇒ ⇒ ⇒ **静默丢内容** ⇒ ⇒ ⇒ 修：只剥「空行 · 表格行（`|` 开头）· 工具自己的说明行」⇒ ⇒ ⇒ 手写内容保留（守卫 `pcs-backend/tests/scripts/test_slim_todos.py` · 4 例 · RED → GREEN）—— 代价：剥的范围**依赖工具自己那行说明的前缀**（`_GENERATED_INDEX_NOTE_PREFIX` = `⚠️ **正文里只有还开着的条目**`）⇒ ⇒ ⇒ 若将来改那行措辞 ⇒ ⇒ ⇒ 旧说明行会留在文件里（幂等性退化）⇒ ⇒ ⇒ 届时改脚本里的那个常量

批末闸门（2026-12-15 · 四条车道**逐条列名**）：默认 `uv run pytest` → **7717 passed / 385 skipped / 8 deselected / 1 xfailed · exit 0**（19:52）· PG `bash scripts/pytest_pg.sh` → **63 passed / 8044 deselected · exit 0**（87.70 s）· E2E `bash scripts/pytest_e2e.sh` → **56 passed / 8051 deselected · exit 0**（24.69 s）· 视觉 `uv run pytest -m visual` → **4 passed / 8103 deselected · exit 0**（8.92 s）⇒ ⇒ ⇒ 仓内闸门 **9 条 + 契约门 G-08 全 exit 0** ⇒ ⇒ ⇒ 前端 typecheck/lint clean · vitest 150 文件 / 1308 · 浏览器 55 路由可达 ⇒ ⇒ ⇒ **CRITICAL 0 · HIGH 0**
