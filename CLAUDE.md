# OpenWolf

This project uses OpenWolf for context management. The always-on rules live in `.claude/rules/openwolf.md`; the hooks handle bookkeeping (anatomy index, memory log, read tracking) automatically.

For the full operating protocol (session handoff, memory discipline, bug logging), load the `openwolf` skill, or read `.wolf/OPENWOLF.md`. Regenerate the session handoff with `/handoff`.

# 知识库

- `docs/solutions/` — 已记录的问题解法（缺陷、最佳实践、工作流模式），按 `problem_type`
  分目录，带 YAML frontmatter（`module` / `tags` / `problem_type` / `severity`）。
  在已记录领域做实现或排障时相关；新增解法后回写一份，别只留在提交信息里。
- `CONCEPTS.md` — 共享领域词汇（实体、具名流程、状态概念）。熟悉代码库或讨论领域概念时的
  起点。它是词汇表，不是规格书。

# 测试前检查

- **单元测试（pytest）**：免前置。`tests/conftest.py` 用 `sqlite+aiosqlite:///:memory:`
  + `SA_Base.metadata.create_all` 建表 —— 从 ORM metadata 建，**不读 Postgres，不读
  迁移产物**。`.env` 的 `DATABASE_URL` 指向 `pcs`；无 `.env.test`。
- ⚠️ **`pcs_test` 库存在**（与 `pcs` 同机同实例，`pcs` 用户可连）。它**不是**单测用的 ——
  单测跑内存 SQLite。2026-10-07 实测它曾长期停在 `p7_s4_001`（落后 3 个 revision、
  多一张已被 p7_s5_001 删除的 `equipment_lib`），已补 `alembic upgrade head` 对齐到
  `p7_s5_007`。**改迁移后若要验证「迁移在另一个库上也成立」，显式指定它**：
  ⚠️ **只能靠 `DATABASE_URL` 环境变量**（口令**不要**写在命令行，会被权限分类器拦）。
  推荐**单进程内**做，口令既不落盘也不进命令行：

  ```python
  import os, re
  from dotenv import dotenv_values
  from alembic import command
  from alembic.config import Config

  url = dotenv_values('.env')['DATABASE_URL']
  os.environ['DATABASE_URL'] = re.sub(r'/pcs(\?|$)', r'/pcs_test\1', url)  # 进程内设
  cfg = Config('alembic.ini')
  command.upgrade(cfg, 'head')
  command.current(cfg)
  command.check(cfg)          # exit 255 = 真有漂移；0 = 一致（且要确认它真跑了）
  ```

  ⚠️⚠️ **不要用 `Config.set_main_option('sqlalchemy.url', ...)`** ——
  `alembic/env.py:18` 会 `config.set_main_option("sqlalchemy.url",
  settings.database_url)` **覆盖**你设的值 ⇒ 所有命令照旧跑在**开发库**上。
  2026-10-20 实测踩过：`pcs_test` 当时停在 `p9_006`，而这条路径下 `current`
  打出 `p9_007 (head)`、`check` 打出 `No new upgrade operations detected`
  ⇒ **exit 0 却根本没在 `pcs_test` 上跑**（与下面读法 ③ 同一形状）。
  ⇒ 换库后**先 `current` 确认 revision 真的变了**，再信 `check` 的结论。
  第二个库停在旧 revision 是产生困惑漂移结果的常见来源。
- ⚠️⚠️ **验多个库 ⇒ 一库一个进程**（2026-11-01 实测打脸，见 `.wolf/cerebrum.md`）：
  alembic 的 `settings` 是 **pydantic 缓存实例**（`alembic/env.py:18`）⇒ **同一进程内
  第二次改 `os.environ['DATABASE_URL']` 不生效** ⇒ 第二遍连的仍是第一个库。而
  `upgrade` 是幂等的 ⇒ 两遍都打印同一个 `(head)`，**输出无法区分** ⇒ 上一轮 QA 报告
  据此写下「pcs / pcs_test 两库都已到 head 且 check exit 0」—— 那是**假证据**
  （`pcs_test` 实际还停在旧 revision，是评审员直查库才发现的）。
  ⇒ 上面的「进程内派生 URL」配方只适用于**单个**库；要验多个库 ⇒
  **每库起独立进程**，且**必须直查库的 `alembic_version` + 目标列存在性**，
  不能只信命令输出。
- **Postgres 版本**：**18**。开发库是 apt 集群 `18-main`（5432，实测 18.6）；
  `docker-compose.yml` 与 CI 已于 2026-10-07 对齐到 18，CI 首次以 18 跑即全绿。
  历史：16 是 2026-09-16 为 `btree_gist` 有意装的旧集群（`docs/adr/signatures/dba-btree-gist-install-request.md`），
  后被 18 抢占端口 —— **16 → 18 那次数据迁移在仓库里无记录**。
- **⚠️ 漂移盲区**：迁移改了 schema 而 ORM 未跟随时，**单测照绿、真库会炸**。缺表会红（可见），
  漂移会绿（不可见）—— 后者没有自动化能抓。改任何 `alembic/versions/*` 时必须**手动核对
  ORM 列同步**（历史上 `config_energy_conversion_factors` 4 个 R1 分类列从未迁移，
  bug-137；见 `.wolf/cerebrum.md`）。
- **人工守门动作**：`uv run alembic check`（检测 ORM vs 迁移漂移）。四条读法，缺一条就会误判：
  1. **先确认它跑了**。DB revision 落后 code head 时它直接拒绝（"Target database is not up to
     date"）——那是**检查失败**，不是通过。先 `uv run alembic current` 对比 `uv run alembic heads`。
     2026-10-07 的 bug-143/144 藏了很久，直接原因就是有个已提交未应用的迁移把守门整个堵住了：
     **守门没报，是因为它根本没跑。**
  2. **退出码是 255，不是 1**。按 `== 1` 写的封装会把真实检出当通过。
     （`scripts/check_migration_idempotency.py` 才用 1 —— 两个工具别混。）
  3. **⚠️ 它只在「当前连接的那个库」上成立。** 命令比的是 ORM ↔ 你连上的
     schema，**不是** ORM ↔ 迁移应该造出的 schema。任何跨库漂移（`pcs` 有、
     `pcs_test` 没有的约束/列/索引）根本不在它的视野里。
     2026-10-07 记的「43 条 → 0，exit 0」**只在开发库 `pcs` 上为真**：
     那次是照着开发库补 ORM 声明，而开发库里那些约束本来就存在。
     2026-10-14 把 `pcs_test` 对齐到 head 后，同一条命令在它上面是
     **exit 255 + 1 条真实漂移**（`future_dated_forbidden_chk`）。
     ⇒ **要声称「迁移在别处也成立」，必须在每个库上各跑一次。**
     否则对着 `pcs` 看到 exit 0 就以为两个库都干净，是本仓最容易复现的假绿。
  4. **"无输出"不等于"一致"**。反过来也一样：`remove_constraint` 的字面意思
     （「DB 多余、ORM 要删」）与正确处置**恰好相反** —— 实测那 39 条全是
     「DB 有安全网、ORM 漏声明」，照字面删会把 DB 保护删掉。
     **`exit 0` 现在是真实状态**（2026-10-07 起 43 条全清，仅限开发库，见第 3 条），所以
     exit 255 一律是真缺陷，不需要再对「已裁决残留」做豁免。
     ⚠️ ORM 里写 `ForeignKey(..., use_alter=True)` **不会自己生成迁移** ——
     那条延迟迁移得有人手写，否则 DB 上压根没这个约束（`projects` 曾整表零外键，
     bug-146）。

## 计算函数的**落库约定**（血缘 + 哈希 · TODO-023）

⚠️ **实测口径**（2026-12-01 复核）：`@lineage()` **装饰器在 `app/` 里零使用**
⇒ ⇒ ⇒ 生产里计算结果的收口**只有一条路** ⇒ ⇒ ⇒ **`finalize_calc_record`**
（`app/services/calc_lineage.py`）：

```python
await finalize_calc_record(
    db,                       # ← AsyncSession（**同一个**事务）
    record,                   # ← 刚落库的 ORM 行（**已 flush** ⇒ hash 才算得对）
    source_stream_ids=[...],  # ← 本次计算读了哪些物流（血缘的「上游」）
    formula_version="...",     # ← 公式版本（进 change_diff）
)
```

⇒ ⇒ ⇒ 它做**三件事**：`record_hash`（并发令牌）· `data_lineage` 血缘行 ·
审计列（`stale_resolution_path` / `hash_changed` / `changed_fields`）
⇒ ⇒ ⇒ **ADR-0031 唯一的收口入口** ⇒ ⇒ ⇒ 别的路径**不许**自己算 hash。

⚠️ **必须先 flush 再收口** ⇒ ⇒ ⇒ hash 读的是**库里的值**（不是内存里的旧值）
⇒ ⇒ ⇒ `record` 刚 `add` 完就调 ⇒ ⇒ ⇒ 算出来的 hash **是错的**。

⚠️ **缺 `record_hash` 列的表会被拒** ⇒ ⇒ ⇒ 抛带模型名的 `TypeError`
（不是裸 `AttributeError`）⇒ ⇒ ⇒ 新表要接收口 ⇒ ⇒ ⇒ **先补列**
⇒ ⇒ ⇒ ⇒ 注册表 `RECORD_TYPE_REGISTRY` **只是「名字 → 类」的映射**
⇒ ⇒ ⇒ ⇒ **在表里 ≠ 能收口**（见 `calc_lineage.py` 的 docstring）。

⚠️ **多步来源**用 `lineage_ctx(sources=..., parent_lineage_id=...)`
⇒ ⇒ ⇒ **没有** `db` / `target_type` / `target_id` 三个位置参数（旧计划文档里
那一段是**旧形状**）⇒ ⇒ ⇒ 且 ctx 块内写的血缘行**随事务一起回滚**
⇒ ⇒ ⇒ **不要手写清理**（见 `app/services/lineage.py::lineage_ctx`）。

## 物流面项目守卫（部署前置 · 2026-11-09 起）

物流的 **20 个端点/路径**已补上**项目级访问守卫** ⇒ **任何没有 `UserProject`
授权行的用户访问物流端点都被拒**（与「不存在」**逐字同形** ⇒ 枚举不出 UUID）。

⚠️ **形状按端点族分两种**（2026-11-10 修订 · ce-code-review 报告的 residual risk ·
**2026-12-14 再修订** · TODO-294 · 裁决实施批 A）：
- **单对象端点**（`GET/PATCH/DELETE /streams/{id}`、状态点、属性、六个状态转移端点、
  血缘三端点）⇒ **404**，与「不存在」**逐字同形**；
- **批量端点**（`POST /streams/batch-submit`、`POST /equipment-list/bulk-sync`）
  ⇒ 批次里有**「不存在 / 跨项目」**条目 ⇒ **整体 404**（**响应体不变** ⇒ 仍是
  批次结果 `succeeded[]/failed[]`），跨项目条目以**失败项**
  （`reason=SIM_STREAM_NOT_FOUND` / `error_code=SOURCE_RECORD_NOT_FOUND`）表达
  ⇒ 与「真不存在」的失败项**逐字同形** ⇒ 枚举向量被守住。
  ⚠️ **失败清单按请求顺序** ⇒ 顺序不携带信息；⚠️ **前端必须自己收 404**
  （axios 默认只收 2xx ⇒ 抛异常 ⇒ 失败清单整份丢失）。
  ⇒ 登记：`docs/PCS-NOTE-SPEC-batch-endpoint-404-2026-12-14.md`。

⇒ **每个环境上线前**跑一次（幂等）：

```bash
cd pcs-backend
uv run python scripts/seed_user_project_access.py --username <用户名> --project <项目 UUID>
```

⚠️ **mock 登录不落 `users` 表**（ADR-0046 §③b）⇒ seed 脚本会**建行**（`roles=[]`）
⇒ dev 环境的 alice / bob / carol / dan **必须**靠它拿到授权 ⇒ 否则 dev 前端
**全站 404**（连 `/sim/streams` 列表页都空）。
⇒ `POST /projects` 会**自动授权创建者**（无需手动 seed 自己建的项目）。


## 发布前检查（必做）

<!-- GATE-LIST:BEGIN -->
- [ ] `alembic check` 在两库（pcs / pcs_test）各 exit 0 —— ⚠️ 必须**独立进程**跑，
      见 cerebrum「alembic settings 缓存」；且**直查库**确认 revision 与目标列
- [ ] `scripts/pytest_pg.sh`〔判据=退出码〕〔env=any〕 —— 覆盖 `tests/alembic/` 的引擎级用例与并发类用例
- [ ] `check_openapi_payload_coverage.py`〔判据=退出码〕〔env=backend-venv〕（裸字段 ≤ 基线）
- [ ] `pcs-backend/scripts/check_migration_idempotency.py`〔判据=退出码〕〔env=any〕
      （⚠️ **在 pcs-backend/scripts/ 下** ⇒ 仓根裸跑会报 No such file ⇒ ⇒ ⇒ **路径要带 pcs-backend/ 前缀**）
- [ ] 前后端全量测试绿
- [ ] 部署前确认**没有**遗留账号行：`SELECT count(*) FROM users WHERE user_id <> uuid5_derived(username)` = 0
      ⇒ > 0 ⇒ 先按 TODO-137 迁移（授权转到派生 id），否则 legacy 用户**处处 404**
      （`ensure_user_row` 只认派生 id ⇒ 建行撞唯一约束 ⇒ 显式 409 `USER_ID_CONFLICT`）
- [ ] **每环境的部署前置清单**跑完 ⇒ ⇒ 见 **`docs/deploy-prerequisites.md`**
      （① 遗留账号迁移 · ② seed 授权行 · ③ 两库各跑一次 `alembic check` · ④ 遗留账号行数 = 0）
<!-- GATE-LIST:END -->

⚠️ 第 1 条验「迁移与 ORM 一致」，第 2 条验「迁移在**真实 PG** 上跑得通 + 并发语义正确」
⇒ 两者**不互相替代** ⇒ 「只跑 alembic check」不算发布前检查通过。

⚠️ PG 车道（`scripts/pytest_pg.sh`）是**唯一**入口：`pg` marker 的用例平时被
`pytest.skip` 静默跳过 ⇒ 绿灯**证明不了**它们跑过 ⇒ **不得**在别处教
「也可以直接 `DATABASE_URL=... pytest`」。

# 前端 UI 规范

前端所有 UI 以 `docs/PCS-UI-SPEC.md`（V1.0 冻结）为唯一编码依据。字段/枚举/权限/错误码以 OpenAPI + meta API 为准；与 SPEC 冲突时以 OpenAPI 为准并登记 SPEC 修订。

# Per-Batch QA Gate（每批落地强制浏览器回归）

原流程只写在全局 `~/.claude/CLAUDE.md`，**新克隆 / 换机器即失效**，
实际靠人脑维持 —— 2026-10-02 之后三批（Sprint 3 / Sprint 4 / Sprint 5 前置）
落地时都没跑过 QA 报告。此处入库，使闸门随仓库分发。

## 何时跑

每批 sprint 的**最后一个 commit 落地后**，开下一批之前。

## 流程

1. **定位批末 commit**：`git log --oneline -20 | grep '<本批前缀>' | head -1`
2. **后端车道**（**逐条列名** ⇒ 每条都要写出「**跑没跑 + 多少 passed**」——
   ⚠️ **不许**只写「车道绿」⇒ 那样等于没跑）：
   - `cd pcs-backend && bash scripts/pytest_default.sh`（**默认车道 · 唯一入口**）
   - `cd pcs-backend && bash scripts/pytest_pg.sh`（**PG 车道 · 唯一入口**）
   - `cd pcs-backend && bash scripts/pytest_e2e.sh`（**E2E 车道 · 唯一入口**）
   - `cd pcs-backend && uv run pytest -m visual`（视觉车道）
   - ⚠️ **PG 车道与 E2E 车道互斥** ⇒ ⇒ ⇒ **不许并发跑**（同一个库 ⇒ DDL 等锁）
   - ⚠️ `pg` / `e2e` 标记的用例平时被 `pytest.skip` **静默跳过** ⇒ ⇒ ⇒
     **默认车道的绿灯证明不了它们跑过** ⇒ ⇒ ⇒ ⇒ 必须走上面两个脚本
   - ⚠️ **默认车道的结论必须写 skip 数**（`pytest_default.sh` 末尾会打
     `skip 数 = N（预算 M）`）⇒ ⇒ ⇒ 并与**上批**对比 ⇒ 「skip 变少 = 有用例
     从跳过变成跑过 ⇒ 那是**加覆盖**，不是退化」⇒ ⇒ ⇒ skip 变多 ⇒ **必须解释**
     （TODO-319：批 E 的默认车道前 3 轮「绿」里 8 个用例一直 skip ⇒ 那 8 条
     **从来没真跑过** ⇒ ⇒ ⇒ 绿灯**不携带信息**）
3. **闸门**（改动相关时才跑，但**每个批末都要过一遍**）：
   <!-- GATE-LIST:BEGIN -->
   - `bash scripts/check_docs_complete.sh`〔判据=退出码〕〔env=any〕
     （含台账闸 + 路径闸 + 语义闸 ⇒ ⇒ ⇒ 三个守卫都在里面 ⇒ ⇒ ⇒ 跑这一条就够）
   - `scripts/check_claude_md_gate_paths.py`〔判据=退出码〕〔env=any〕
     ⇒ 清单里的路径**逐条核对存在性** ⇒ ⇒ ⇒ 免得清单漂成「照抄 ⇒ 文件不存在 ⇒ 闸门假绿」· TODO-285
   - `scripts/check_claude_md_gate_semantics.py`〔判据=退出码〕〔env=any〕
     ⇒ 清单里关于脚本的**说法**（判据形态 · 用哪个解释器）**逐条对着源码核对**
     ⇒ ⇒ ⇒ 免得清单漂成「照抄 ⇒ 按错说法判 ⇒ 闸门假绿」· bug-2363
     ⇒ ⇒ ⇒ ⚠️ **判据形态只由〔判据=…〕标注承载** ⇒ ⇒ ⇒ 散文里写判据会被打红
   - `scripts/check_sast.py`〔判据=退出码〕〔env=any〕（⚠️ **仓根** `scripts/` ⇒ 不是 `pcs-backend/scripts/`）
   - `scripts/scan_image_vulns.py --image <tag>`〔判据=退出码〕〔env=any〕（⚠️ 同上 · **仓根** `scripts/`）
     ⇒ ⚠️ **两个镜像都要扫** ⇒ ⇒ ⇒ `pcs-backend:local`（烤应用层 ⇒ ⇒ ⇒ 应用层的闸**对它有效**）
     ⇒ ⇒ ⇒ 与 `pcs-backend:worker`（**不烤应用层** ⇒ ⇒ ⇒ 依赖运行时现装 ⇒ ⇒ ⇒
     ⇒ ⇒ ⇒ ⇒ ⇒ 应用层清单为空是**事实** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **必须加 `--system-only`**）
     ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 否则「空清单」会被当成「扫漏了」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 报错 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
     ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⚠️ **`--system-only` 不许被当成「这个镜像干净了」的证明**（它只证明**扫过了**）
   - `scripts/check_base_image_pin.py`〔判据=退出码〕〔env=any〕
     ⇒ **基础镜像的 digest 钉法逐处核对**（**每个** `pcs-backend/Dockerfile*` 的 `FROM` 必须钉
     ⇒ ⇒ ⇒ 且**全部**钉**同一个** digest ⇒ ⇒ ⇒ 且每个 Dockerfile 都**被 compose 用上**）
     ⇒ ⇒ ⇒ 免得只钉一处 / 两处分叉 / 有镜像没人构建 ⇒ ⇒ ⇒ 缝还留着 · TODO-221
   - `bash pcs-backend/scripts/check_alert_rules.sh`〔判据=退出码〕〔env=any〕
   - `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py`〔判据=退出码〕〔env=backend-venv〕
     （⚠️ **要用后端 venv 的解释器** —— `app` 只装在那个 venv 里 ⇒ 别的解释器 ⇒ `ModuleNotFoundError`；
      ⚠️ **跟 CWD 无关**（`app` 是 editable 装进 venv 的）⇒ ⇒ ⇒ 关键在**哪个解释器**；仓根**裸** `uv run` 不行 —— 仓根没有 `pyproject.toml`；
      ⇒ ⇒ ⇒ 裸字段超基线时它会失败 ⇒ ⇒ ⇒ 逐条读输出是为了看**欠账数**，不是判成败）
   <!-- GATE-LIST:END -->

4. **前端回归**（先 `npm run dev` 起 vite，端口 5173）：
   - `npm run typecheck` clean（= `tsc --noEmit`）
   - `npm run lint` clean（自带 `--max-warnings 0` 与 `.` 范围，**别用裸 `npx eslint src/` 替代**）
   - `npm run test` ≥ 上批 baseline（= `vitest run`）
   - 浏览器：login 200 + dashboard 渲染 + 各 Page 路由可达
   - 控制台：无 antd / React / TypeScript error
   - 网络：核心 mock 端点（mock-login、meta 5 端点）无 404
5. **报告**：`.gstack/qa-reports/qa-report-pcs-backend-YYYY-MM-DD-<batch>.md`
   （后端批）· `…-pcs-frontend-…`（纯前端批）⇒ ⇒ ⇒ **关键结论同步进 `TODOS.md`**
6. **CRITICAL / HIGH 必修完**才能开下一批；MEDIUM / LOW 登记到 `TODOS.md` 延后

⚠️ **为什么车道必须逐条列名**（TODO-222 的教训）：2026-11-23 起**连续三批**的
E2E 车道是红的 ⇒ ⇒ ⇒ 而「批末闸门」清单里**没有 E2E 车道** ⇒ ⇒ ⇒
⇒ **红了三批才被发现** ⇒ ⇒ ⇒ ⇒ 清单**漏一条 = 漏三批** ⇒ ⇒ ⇒ ⇒ 故现在：
**车道逐条列出 + 每条写「跑没跑 + 多少 passed」**。

## 注意事项

- **`.gstack/` 已在 `.gitignore` 中，报告只落本地不进仓库** ——
  这是设计取舍（截图体积大），但代价是**报告无法随仓库分发给同事或后续会话**。
  关键结论应同步进 `TODOS.md` 或提交信息，别只留在报告里。
- **不要用 `git checkout <commit> --detach`**。历史上为「测批末精确状态」用过，
  但 agent 会话里切换 HEAD 有把会话卡死的风险（本项目已发生过 worktree 被删
  导致隔离守卫援引不存在路径、会话永久无法 Edit/Bash 的事故，见 `.wolf/STATUS.md`）。
  正常流程下 main 就是批末，直接在 main 上跑即可。
- 工具：`~/.claude/skills/gstack/browse/dist/browse`（Linux 下需 `CI=1`）。
  `Skill gstack-qa` 需在 `~/.claude/settings.json` 设为 `"on"` —— 2026-10-07 实测已开。

## 现有报告

- `.gstack/qa-reports/qa-report-pcs-frontend-2026-11-12-p9b4-review-fixes.md`（最新 · P9B-4 评审修复批 · 批末 HEAD `4032617`）
- `.gstack/qa-reports/qa-report-pcs-frontend-2026-11-04-p9b4.md`（P9B-4 体验批 · ⚠️ 批末 HEAD 早于真实批末两个提交 ⇒ 已被上一份取代）
- `.gstack/qa-reports/qa-report-pcs-frontend-per-batch-2026-09-16.md`
- `.gstack/qa-reports/qa-report-pcs-frontend-2026-10-02-sprint2-batch.md`
