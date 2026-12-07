# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-08（第 **82** 轮 · **批 I** =
> **TODO-255 / 256 / 257** · 版本序列落地）
> ⇒ 台账还开 **57** 条 · ⚠️ **批 I 未 push**（批 G+H 已 push · `origin/main` = `ad708033`）。
> ⚠️ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 82 轮 · 批 I · 2026-12-08 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **⛔ 先量后动** | 批 H 的结论「三条是规格已定 · 实现债」**继续成立** ⇒ 批 I 落地 SUP-004 §3.1/§3.2/§3.5 的**产出者**（不是猜产品需求）⇒ 三个裁决点由用户 2026-12-07 定：**D-1** 不产 X 版（作废只写作废附记）· **D-2** Rev 0 不 trim（照 SUP-004「可选 · 默认 false」⇒ **现状合规** ⇒ 不改代码）· **D-3** 正式 rev 从 `'1'` 起（`'0'` = 草稿位 ⇒ 差异**只登记**）|
| **① I-1 · rev 序列器**（TODO-255 主体）| 新模块 `app/services/revision_sequence.py`（**纯函数 · 零 `app.*` import** ⇒ 不触分层棘轮）⇒ `parse_rev` / `next_rev` / 目的分类（开发 4 · 正式 6 · 竣工 · 信息参考 · 作废）⇒ `DeliverableService._next_rev` 改为**委托** ⇒ 产出 `A`/`B`/`C`… · `1A`/`1B` · `1-INFO` · `1R` ⇒ ⚠️ **`'0'` 是草稿位不是 rev** ⇒ 开发段首版是 `A`（**不是** `0A`）|
| **② I-2 · 死配置变活配置**（TODO-255②③）| `projects.version_sequence_*` **第一次有消费者**：`allowed_purposes` ⇒ 409 `VERSION_PURPOSE_NOT_ALLOWED` · `skip_alpha_versions` ⇒ 409 `VERSION_ALPHA_DISABLED` · **新列** `special_suffixes` ⇒ `R` 后缀 ⇒ ⚠️ **旧词表必须先清**（`DRAFT`/`PUBLISHED`/`CHANGE_NOTICE` 不在 13 值里 ⇒ 不先订正 ⇒ 历史项目**每一次签发全被拒**）⇒ 迁移 `p10_012` 整体置 **NULL**（不是逐元素过滤）|
| **③ I-3 · 作废附记**（TODO-256 · D-1）| `issue` 拒 `VOID` ⇒ 409 `DELIVERABLE_VOID_NOT_ISSUABLE` ⇒ **零版本行** · `deliverables.void_note`（Text）由 `cancel_change_notice` 写「原因 + 操作人 + 时间戳」· `DeliverableResponse.void_note` 进契约|
| **④ I-4 · 版本说明 + 客户批准日**（SUP-004 §4.1）| `deliverables.version_description`（String(200) · 签发时写入 · **截断 200**）⇒ 进契约 · `deliverable_versions.customer_approval_date`（**今天的死列**）⇒ 代录路径**一并写** · ⚠️ 「正式版必填」判据 = **矩阵含 `sign_role == 'CUSTOMER'` 的必需步骤**（**不是**按版本目的 ⇒ 否则内置矩阵会把每一次批准都拒）⇒ 签该步骤时**自动记日期** ⇒ 批准前仍无 ⇒ 409 `CUSTOMER_APPROVAL_DATE_REQUIRED`|
| **⑤ I-5 · 文档 + 台账** | **SPEC 修订登记** `docs/PCS-NOTE-SPEC-SUP-004-版本序列口径-2026-12-07.md`（**七处口径差异**）· ⚠️ **批次方案统一**（原先对照表 §五 与 TODO-257 正文**两套 `B-1~B-5`** ⇒ 重写为 `I-1~I-5` + 遗留 `B-5`）· 闭 **TODO-255 / 256 / 257**（正文逐字进归档）|
| **🔴 本批自己打回自己**（bug-2301 · 高）| `p10_012` 写了 **`op.Column`** ⇒ **alembic 的 `op` 没有 `Column`**（列构造器是 `sa.Column`）⇒ ⇒ ⇒ **四个真库 `upgrade head` 全炸** ⇒ ⇒ ⇒ 而**单测全绿**（内存 SQLite 从 ORM 建表 ⇒ **不碰迁移**）⇒ ⇒ ⇒ 且对这条迁移的断言**全是静态的**（AST **看不见「调不存在的 API」**）⇒ ⇒ ⇒ 修法 = 改 `sa.Column` + **新增运行时棘轮**（`upgrade()`/`downgrade()` **真跑一遍** · 假 `op` 录参数）⇒ 变异自证 **2 例红**|
| **🔴 旧用例钉的是旧口径**（bug-2302 · 中）| `test_second_purpose_gets_rev_two` 断言 `'2'` ⇒ 实际 `'1A'`（批 I 的「目的 → rev 类」映射）⇒ ⇒ ⇒ **用例没坏，是口径变了** ⇒ ⇒ ⇒ 分清**语义锚点**（6 处引用 ⇒ 「不同目的 ⇒ rev 递增」）与**字面值** ⇒ ⇒ ⇒ 原用例第二个目的改成正式类（`ISSUED_FOR_USE` ⇒ 语义与名字都保住）**+ 另加**一条用例钉 `1A` ⇒ 覆盖率不降|
| **测试** | **+42 例**（序列器纯函数 25 · 版本序列/闸 17）· 变异自证 **9 组**实测全红（删 rev 分类 11 红 · 退回 `max+1` 9 红 · 去 allowed_purposes 1 红 · 去 skip_alpha 1 红 · 去 VOID 闸 1 红 · 去 `-INFO` 3 红 · 去客户批准闸 1 红 · 闸挪探针前 1 红 · **迁移退回 `op.Column` 2 红**）|
| **闸门（车道逐条列名）** | 默认 **6571 passed**（205 skipped · 8 deselected · 1 xfailed · 776.03 s · **第 3 次**才有效）· **pcs_test 103 passed**（27.66 s）· PG **56 passed**（66.28 s）· E2E **40 passed**（17.35 s）· 视觉 **4 passed**（5.15 s）· 前端 typecheck 0 · lint 0 · **vitest 1188 passed**（135 文件）· ruff 0（**第一次 4 条 ⇒ 修完复跑**）· SAST 0 · 裸字段 **71 ≤ 71** · OpenAPI `--check-baseline` **无漂移** · 迁移幂等 0 violations / **151**（批 H 150 ⇒ +1）· 文档闸 + 台账闸 RC=0（**还开 57 / 已闭 175 / 归档 152**）· 模块依赖 `--check` RC=0 · 告警规则 RC=0 · 镜像扫描 RC=0 · **四库** `alembic check` **各独立进程** rc=0 + **直查库**确认 `p10_012` + 三列 + 旧词表 0 行 |
| **提交（未 push）** | `de9984ca` 代码 · `2f99c558` 台账 + SPEC 修订登记 · （第 3 个 = `.wolf` 交接）|

**更早**：第 81 轮批 H = **TODO-252 / 253 / 251** · 第 80 轮批 G = **TODO-254** · 第 79 轮批 F = **TODO-250** · 第 78 轮批 E = **TODO-248 + 249** · 第 77 轮批 D = **TODO-230 + 233** · 第 76 轮批 C = **TODO-035** · 第 75 轮批 B = **TODO-034** · 批 A = **TODO-014** · 更早见 `git log`。

---

## 🚀 Next quest

1. ⏭ **TODO-258**（产品裁决）⇒ 「已批准的交付物要**重发一版**」⇒ 须先**重开被绑定的记录**（`CHECKED` → `CHANGED`）⇒ **机制不存在** ⇒ ⇒ ⇒ **先裁「要不要支持重发」** ⇒ 再定 TODO-252 闸的宽窄 ⇒ ⚠️ 与已归档 **TODO-069**（「一条记录只有一个变更单」）**冲突**。
2. ⏭ **批 I 的遗留工程债**（**只登记 · 未做** · 对照表 §七 7 条）⇒ **T-08 / B-5**（purpose ↔ rev 类 ↔ 签署要求的映射表 + 签发时校验 ⇒ **大改 · 须先写计划 + 用户批准**）· **T-02**（A 的语义随项目变 ⇒ PCS 单目的字段能否承载 ⇒ **未裁决**）· §3.5 其余 5 项（`alpha_start`/`numeric_start` 与 D-3 **相冲** ⇒ 不做成配置项）· 版本代码**手动指定** · `-INFO` 前端展示 · R 项目的数值唯一性靠应用层。
3. ⏭ **TODO-245 / 246 / 247**（批 C 新开）⇒ 需**用户裁决**：PRO/II 导入**只提示不拦截**，还是 commit 时**拒 BLOCK**？
4. ⏭ **P10-D 压测**（⚠️ 无细计划 ⇒ **须先写计划 + 用户批准**）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **推送**：**批 A~H 已 push**（`origin/main` = `ad708033`）⇒ ⇒ ⇒ **批 I 未 push** ⇒ ⇒ ⇒ **需用户授权**才推。
7. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 队列消费者 / 定时任务一旦持锁 ⇒ 须**修订 ADR-0053** ⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
8. ⚠️ **SUP-004 §3.5 的 `allow_void: true` 在 PCS 不实现**（D-1）⇒ 已登记在 SPEC 修订文档 ⇒ 将来若产品改口径 ⇒ 须同步改闸 + 迁移。

---

## Context

- main。**不要建 worktree** · **不要 `git checkout <commit> --detach`**。**不得擅自 push**。
- ⚠️ **五条车道**（每条单独跑；`pg`/`e2e`/`pcs_test` 在别处被静默 skip ⇒ 绿灯证明不了）：
  默认 `uv run pytest`（内存 SQLite）· `bash scripts/pytest_pcs_test.sh`（`pcs_test` @ :5433）·
  PG `bash scripts/pytest_pg.sh`（`pcs_pgtest`）· E2E `bash scripts/pytest_e2e.sh` · 视觉 `uv run pytest -m visual`
  ⇒ ⚠️ **PG 与 E2E 互斥**（同一库 ⇒ DDL 锁）⇒ **顺序**跑。
- ⚠️ **有两个不同的 `pcs_test`**（`:5432/pcs_test` 与 `:5433/pcs_test`）⇒ 核迁移时**说清是哪个**。
- ⚠️ **改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红**；**改契约 ⇒ 滚 `openapi-baseline.json`**。
- ⚠️ **默认车道跑起来时不要改源码** ⇒ 那次结果**不可信** ⇒ **杀掉重跑**（批 I 因此**跑了三次**）。
- ⚠️ **`uv run pytest` 必须在 `pcs-backend/` 下跑**（仓库根会落到 conda 的 py3.13 ⇒ `INTERNALERROR` ⇒ 574 errors）⇒ 后台跑测试要**显式 `cd`**；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码是 0** ⇒ 别用退出码判它成功。
- ⚠️ **改迁移 ⇒ 必须真跑一次**（`sa.Column` 不是 `op.Column`）⇒ 静态 AST 断言**看不见**「调不存在的 API」⇒ 用**运行时**棘轮（`upgrade()` 真跑一遍）。
- ⚠️ **「ps」被 rtk 过滤** ⇒ 看不到自己的进程 ⇒ 用 `rtk proxy ps`；且「进程还在」≠「在跑」⇒ 看 **CPU 时间**⇒ **「没报错」≠「跑完了」** ⇒ 看摘要行。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红**。
- ⚠️ **「台账里的规模」不可信 ⇒ 动手前先量** ⇒ TODO 标题只是线索，不是事实。
- ⚠️ **`.env` 口令不要写命令行** ⇒ **一库一个进程**（alembic settings 是 pydantic 缓存实例）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ **接线断言 spy 的是「消费方模块自己的」绑定名**（bug-2131）· 新测试文件**不许自建 ASGI client**。
- ⚠️ **规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md`** ⇒ 按主题查，**别通读**。
