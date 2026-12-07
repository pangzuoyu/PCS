# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **85** 轮 · **批 L** =
> **解决批 K 残余 4 条** —— TODO-260 / 261 / 262 / 263）
> ⇒ 台账还开 **55** 条 · ⚠️ **批 I / J / K / L 都未 push**（批 G+H 已 push · `origin/main` = `ad708033`）。
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 85 轮 · 批 L · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **裁决** | 用户 2026-12-08 裁三点：**L-D1**（TODO-260）基准大气压 ⇒ **接项目 BEDD 气压**（`bedd_json["meteorology"]["pressure"]`，kPa，缺省 101.325）· **L-D2**（TODO-263）相态词表 ⇒ **额外允许中文**（气相/液相/固相）· **L-D3**（TODO-261）⇒ **加单位提示**（SIM-V03 消息：「press 是 MPaG；填 kPa 请 ÷1000」）|
| **① L-1 错误信封收敛**（TODO-262）| `PcsError.__str__` 回落 `self.message`（**根上**堵住 core 风格 `str()` 为空）· 新 `app/api/v1/_errors.py::to_http_error` = **唯一真源**（消息取 `.message` 再回落 `str(err)`）· **15 个路由**删掉本地副本改 `from app.api.v1._errors import to_http_error as _to_http`（`cost_est` 保留自己的默认码薄壳但**委托**共享实现）⇒ **一处修 ⇒ 全网生效**。⚠️ **台账写「6 份」是错的 ⇒ 实测 16 份**（另 10 份是多行写法 ⇒ 字面 grep 漏掉）|
| **② L-2 基准大气压接 BEDD**（TODO-260）| 新 `app/services/atmosphere.py`（纯函数 `atmosphere_pa_from_bedd` + DB 包装 `resolve_atmosphere_pa`）· `pressure_unit.py` 的 3 个换算函数加 **keyword-only** `atmosphere_pa`（**缺省 = 标准 ⇒ 向后兼容**）· **8 个换算边界**接入 · 批量路径**循环外解析一次**（防 N+1）。⚠️ **`bedd_json` 是嵌套的**（`{"meteorology":{"pressure":90}}`）⇒ **不是**扁平 `{"meteorology.pressure":90}` |
| **③ L-3 相态词表单真源**（TODO-263）| 新 `app/services/phase_vocab.py`（`L`/`LIQUID`/`液相` · `V`/`VAPOR`/`气相` · `S`/`SOLID`/`固相` + `OUT_OF_VOCABULARY_KNOWN = {M,MIXED}` —— Excel 无两相组成列 ⇒ **显式报错不静默丢**）⇒ 解析层与落库层**都从这里取**⇒ 词表进 NOTE §4 + 手册 §3.2.2 + Excel 模板「模板信息」sheet |
| **④ L-4 压力单位提示**（TODO-261）| `conflict_resolver.py` 加模块级 `PRESSURE_UNIT_HINT` ⇒ **SIM-V03 消息**拼接 ⇒ 422 信封的 `message` 里**当场**看见 · 手册 §3.2.1 标注 MPaG |
| **测试** | 后端 **+114 例**（默认 6797 − 批 K 6683 ⇒ **逐个对齐** 42+49+19+4）· 前端 **vitest 1193 passed**（无前端改动）· **变异自证 6 组全部被观察到变红**（恒返回标准 ⇒ 3 · 去掉透传 ⇒ 1 · 删中文 ⇒ 10 · 解析层塞回私表 ⇒ 1 · 落库层不委托 ⇒ 5 · 去掉单位提示 ⇒ 3）|
| **闸门（车道逐条列名）** | 默认 **6797 passed**（205 skipped · 8 deselected · 1 xfailed · 802 s / 13:22）· **pcs_test 103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** · 前端 typecheck 0 · lint 0 · **vitest 1193 passed**（135 files）· ruff 0 · SAST 0 · 裸字段 71 ≤ 71 · `--check-baseline` **无漂移**（契约未变）· 迁移幂等 0 violations / 152 · 文档闸 + 台账闸 RC=0（**还开 55 / 已闭 183 / 归档 160**）· 模块依赖图已重生成（348 模块）· 告警规则 RC=0 · 镜像扫描 RC=0（应用层未处置 0）· **两库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_013` + `projects.bedd_json` 在列|
| **浏览器回归** | login 200 + dashboard 渲染 + `/sim/streams`（**压力列标签 = 「压力 (MPaG)」** ✓）+ `/bedd` + `/sim/import` + `/util/cooling-water` + `/results/cost-est` 各 200 · 控制台**无** antd/React/TS 错误 · 网络**无** 404 |
| **文档** | `docs/PCS-NOTE-批L-压力基准大气压与相态词表-2026-12-08.md`（新）· `docs/solutions/workflow-patterns/enum-vocabulary-must-have-one-source.md`（新）· `physical-constant-must-come-from-project-data.md`（新）· 手册 §3.2.1 / §3.2.2 · 计划 §执行结果 · 台账闭 4 条 + **新开 TODO-264** |
| **提交（未 push）** | `85c86e99` feat(backend · 代码+测试) · docs(batch-l) |

**更早**：第 84 轮批 K = **TODO-260~263 的来源批**（K-1 压力单位契约 · K-2 `sequence_name` 前端 · K-3 Excel 拒 BLOCK · K-4 PRX-V03 · K-5 STDPRES）· 第 83 轮批 J = **245/246/247/258** · 第 82 轮批 I = **255/256/257** · 第 81 轮批 H = **252/253/251** · 第 80 轮批 G = **254** · 第 79 轮批 F = **250** · 第 78 轮批 E = **248+249** · 第 77 轮批 D = **230+233** · 第 76 轮批 C = **035** · 第 75 轮批 B = **034** · 批 A = **014**。

---

## 🚀 Next quest

1. ⏭ **TODO-264（批 L 新开）**：基准大气压**事后可改** ⇒ 历史存量 `MPaG` 含义**静默漂移**⇒ 真正的解 = **写入时钉死基准**（快照列）或**禁止改 BEDD 气压**⇒ **独立批次 + 迁移**（先写计划）。
2. ⏭ **批 L 的 3 条遗留**（低）：① 其它模块仍有写死的 `101325 Pa`（`psychro/schemas` 入参默认值 · `flash/saturation_helper` · `cool_tower/merkel` 的 `_P_ATM_PA` · `physical_semantics` 的 `"atm"`）② **两套 BEDD 形状并存**（嵌套 `bedd_json` vs `config_domain` 注释里的扁平 `分组.字段` ⇒ 照注释写会**静默回落标准大气压**）③ L-1 让 core 风格错误的 `message` 从空串变真消息 ⇒ **发布说明要提一句**。
3. ⏭ **批 K 的剩余 5 条**：K-4 是 **WARN ⇒ 不拦入库**（要拦须另裁）· K-2 只做了交付物进度页（项目配置页未做）· K-6 只做了文档核对（「手动 rev 有效序列」**无运行时校验**）· PG 车道有一条时序敏感 ws 用例 ⇒ 车道**顺序**跑 · 未 push。
4. ⏭ **TODO-069 冲突**（「一条记录只有一张变更单」⇒ 与「重发一版」不兼容）⇒ D-4 已裁「不做」⇒ **旧裁决未被推翻** ⇒ 要改**须先写计划**。
5. ⏭ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ **未裁决**）。
6. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
7. ⏭ **TODO-259**：`.wolf/cerebrum.md` 清退（≈44k → ≤24k token）⇒ **专门的清退会话**（逐条判断「是否仍适用」⇒ 不在「落一批」的会话里顺手删）。
8. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
9. ⚠️ **推送**：**批 A~H 已 push**（`origin/main` = `ad708033`）⇒ ⇒ ⇒ **批 I / J / K / L 未 push** ⇒ ⇒ ⇒ **需用户授权**才推。
10. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **PG 车道有一条时序敏感的 ws 用例** ⇒ **别与默认车道并发解读 PG 读数**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**。
  ⚠️ **后台跑测试要用 `run_in_background` 且别接 `| tail`**（管道缓冲 ⇒ 输出文件到结束才落盘；看着像「死了」）。
  ⚠️ **`ps aux` 看不全别的会话的进程** ⇒ 用 `pgrep -af`。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）⇒ 后台跑测试要**显式 `cd`**；
  `check_openapi_payload_coverage.py` 同理（仓库根 ⇒ `ModuleNotFoundError: app`）⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **ORM 改列名 ⇒ 先跑 AST 扫描**（判据落在**类名**上）⇒ ⇒ ⇒ **AST + grep 缺一不可**（字符串里的代码 AST 看不见）。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上**（别打到「模块能不能导入」上 ⇒ 那报的是 collection error；也别打到「同名的第一个出现」上）。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实（批 L：6 ⇒ 实测 16）。
- ⚠️ **`.env` 口令不要写命令行** ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**（`information_schema` **跨 schema** ⇒ 按 `table_schema = current_schema()` 限定）。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
