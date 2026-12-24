# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-24（第 **142** 轮 ·
> **BEDD / BOD 多格式导入 + 字段扩展 + 版本审批** · 提交 `a9d3e300` · **未 push**）。
> ⇒ 规则类知识在 `.wolf/cerebrum.md`（按主题查，别通读）。

---

## 🚀 Next quest

⭕ **等待用户验收 BEDD 导入 / 版本审批，或指定下一步**

- 新增：`/bedd` 支持导入现有 BEDD / Basis of Design 的 PDF、DOCX、XLSX；扫描 PDF 经本机 PaddleOCR 兜底；已有数据时先高亮差异预览再确认；所有变更（含手工保存）生成待审批 `BeddRevision`，最终批准才写入 `projects.bedd_json`。
- 关键文件：`app/services/bedd_import.py`、`bedd_import_rules.py`、`bedd_version_service.py`、`record_submission.py`、`app/api/v1/bedd.py`、`scripts/bedd_ocr.py`、`alembic/versions/p10_039_bedd_revisions.py`、`src/pages/bedd/BeddPage.tsx`。
- 尚未解决 / 部署前提：
  - 扫描 PDF OCR 样本耗时约 853s（超时默认 1800s）；需在运行机配置 `BEDD_OCR_PYTHON` 指向含 PaddleOCR 的解释器（本机为 `/home/pangzy/miniconda3/bin/python3`），否则返回 422 `BEDD_IMPORT_OCR_UNAVAILABLE`。
  - 导入版本只存文件名、提取文本与告警，不保存原始附件；如需留档另行批准存储方案。
  - 导入规则对无边框/合并表格的还原精度依赖 OCR 行列重建，后续可按样本继续调规则。
- 本地提交：`a9d3e300 feat(bedd): 支持多格式导入、字段扩展与版本审批`（**未 push**）。

---

## ✅ Done（第 142 轮 · 2026-12-24）

| 段 | 落地 |
|---|---|
| **后端数据/审批** | 新增 `BeddRevision`（表 `bedd_revisions`）与 `p10_039` 迁移；9 分组字段扩展；手工保存与导入均创建待批版本，审批通过才发布到 `projects.bedd_json` |
| **导入解析** | PDF（pypdf 文本层 / 扫描件 PaddleOCR）、DOCX、XLSX 解析；单位换算、合并语义、警告与 `source_extract_json`；20MB / 30 页限制与 422 错误码 |
| **前端** | 导入 Modal + 差异高亮表 + warnings；待审批横幅、版本历史、通用 `RecordActions` 审批；MSW stateful mock 与 seed 同步 |
| **修复** | 旧 `CHECK_REJECTED` 版本在新版本批准后仍被当成 pending（后端/前端/mock 统一只看最新版本）；守卫矩阵支持真 multipart 请求 |
| **验证** | 五条车道全 exit 0：默认 **8402 passed / 392 skipped / 1 xfailed**（预算 395）· PG **67** · E2E **56** · `pcs_test` **104** · 视觉 **4**；前端 `typecheck`/`lint`/`api:check` 0，vitest **173 files / 1505 tests passed**；仓内闸门全 exit 0；两库迁移/`alembic check` 独立进程验证（均 `p10_039`）；浏览器 mock 5174 回归 0 console error / 0 非 200；QA 报告 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-24-bedd-import.md` |

---

## Context

- 分支 `main` · 最新提交 `beae27d7`（`test_schema` 表数 111）· **未 push**（按用户指令）。
- ⚠️ **默认车道 skip 预算 = 395**（`pcs-backend/scripts/default_lane_skip_baseline.txt`）⇒ 只许减不许涨；本批 multipart 矩阵纳入后从 402 降至 392。
- ⚠️ **新增项目守卫端点要进 `tests/api/v1/test_guard_matrix_strict.py` 的 `POSITIVE_CASES`**，并更新 skip 预算（只降不升）；multipart 端点已由 `_send` 发真 multipart，不再进 `DEFERRED_DENIED`。
- ⚠️ **PG 与 E2E 互斥**；入口只有 `scripts/pytest_pg.sh` / `pytest_e2e.sh` / `pytest_pcs_test.sh`；**跑测途中不改源**；判退出码不接管道；不 `git checkout --detach`。
- ⚠️ **一库一个进程**（alembic settings 缓存）⇒ 退出码 255 不是 1 · 直查库 · 从未用 `Config.set_main_option('sqlalchemy.url', …)` · 口令不上命令行。
- ⚠️ 新增 ORM 列/模型后：迁移、`docs/schema_compact_orm.md`、`docs/architecture/module-dependencies.md`、前端 `meta.state-machine.json`、`RECORD_TYPE_REGISTRY` 计数守卫都可能漂移，需一起同步。
- ⚠️ 前端全量测试用 `npm run test -- --maxWorkers=4`（默认并行偶发慢测超时）；`npm run lint` 自带 `--max-warnings 0`。
