# 部署前置清单（每个环境各跑一次 · P10-C · T0-5）

> 面向**运维动作**（不是开发步骤）。完整清单为 ⓪~⑨，**按文末「有序部署命令序列」执行** ⇒ ⇒ 顺序错会白做。
> ⚠️ **口令不要写命令行** ⇒ ⇒ 下面所有脚本都从 `.env` 的 `DATABASE_URL` 读。

## 📋 有序部署命令序列（概要）

1. **冻结写库**：停 API + worker，记录关键表行数基线。
2. **留恢复点**：`backup_restore_drill.py --keep-dump`（见 ⓪）⇒ 确认 dump 留存。
3. **阻断预检（不过就停）**：
   - `alembic current` / `alembic heads` 无漂移（升级前应为 `p10_027` → 单 head `p10_035`）；
   - 每个目标库 pgvector 扩展可用：`SELECT 'v'::vector;` 成功（见「附 · pgvector 扩展」）；
   - `document_chunks` 坏 embedding 行 = 0（`embedding_vector` 非 NULL 且不是数组 ⇒ 停）；
   - `version_purpose` 预检（三张表）词表外值 = 0（见 ③ 前预检）；
   - 备份 dump 留存、镜像/闸门证据齐全。
4. **迁移**：`cd pcs-backend && uv run alembic upgrade head`（单 PG 事务）。
5. **迁移后验证**：revision、`embedding_vector` 类型、`version_purpose` 词表、新列存在（见「部署后验证」）。
6. **数据回填 / seed（顺序依赖迁移先完成）**：
   `backfill_atmosphere_pa.py` → `backfill_calc_results_atmosphere_pa.py` →
   `backfill_calc_results_atmosphere_source.py` → `seed_equip_list_issuance_matrix.py --all` →
   `backfill_data_sheet_json_record_hash.py`（先 `--dry-run` 再真跑）。
7. **启动新 API + worker 镜像**。
8. **部署后 5 分钟内复核**：`/api/v1/health`、`/metrics`、日志与就绪审计（见「部署后验证」）。

---

---

## ⓪ 先留恢复点（**不可跳过** · 评审 #12）

**为什么**：① 那个迁移是**删行式**的（遗留行被删 ⇒ ⇒ 引用转走 ⇒ ⇒ 闸才绿）
⇒ ⇒ ⇒ ⇒ **不可回滚** ⇒ ⇒ ⇒ ⇒ 而同批交付的 `backup_restore_drill.py`
⇒ ⇒ ⇒ ⇒ **产不出可留存的备份**（dump 落在临时目录 ⇒ ⇒ ⇒ 演练完连恢复点都不剩）

⇒ ⇒ ⇒ **一条命令同时得到「演练」与「恢复点」**（`--keep-dump`）：

```bash
cd pcs-backend
mkdir -p ../backups
uv run python scripts/backup_restore_drill.py \
    --keep-dump ../backups/pcs-$(date +%F-%H%M%S).dump
```

⇒ ⇒ ⇒ ⚠️ **演练期间停掉写库的应用**（否则行数结论作废 ⇒ ⇒ ⇒ 脚本会自己报）
⇒ ⇒ ⇒ ⚠️ 恢复点**保留到 ① 做完并复核通过**为止（那是唯一的退路）
⇒ ⇒ ⇒ ⚠️ 迁移脚本另外把 `旧 id → 新 id` 的映射落盘
⇒ ⇒ ⇒ ⇒ （`pcs-backend/.tmp/legacy_user_id_mapping.tsv`）⇒ ⇒ ⇒ 万一漏改一列
⇒ ⇒ ⇒ ⇒ ⇒ 映射还在 ⇒ ⇒ ⇒ ⇒ 可事后修。

---

## ③ 前预检 · `version_purpose` 与 embedding 阻断项（不通过就停）

**版本目的词表**：`signature_matrices` / `deliverables` / `deliverable_versions`
三列的 `version_purpose` 只允许 13 值词表（`INTER_DISCIPLINE_CHECK` /
`INTERNAL_REVIEW` / `CUSTOMER_REVIEW` / `RE_CUSTOMER_REVIEW` /
`ISSUED_FOR_DESIGN` / `ISSUED_FOR_PURCHASE` / `ISSUED_FOR_CONSTRUCTION` /
`ISSUED_FOR_USE` / `ISSUED_FOR_BID` / `ISSUED_FOR_CHANGE` / `AS_BUILT` /
`INFORMATION_ONLY` / `VOID`）以及迁移 `p10_029` 可归一的旧值
`DESIGN` / `PUBLISHED` / `DRAFT`；**其余值出现任意一条 ⇒ 停止部署**。

```sql
-- 每个目标库各跑一次：以下三类查询都必须返回 0 行
SELECT 'signature_matrices' AS tbl, matrix_id AS id, version_purpose
  FROM signature_matrices
 WHERE version_purpose IS NOT NULL
   AND version_purpose NOT IN ('INTER_DISCIPLINE_CHECK','INTERNAL_REVIEW','CUSTOMER_REVIEW',
     'RE_CUSTOMER_REVIEW','ISSUED_FOR_DESIGN','ISSUED_FOR_PURCHASE','ISSUED_FOR_CONSTRUCTION',
     'ISSUED_FOR_USE','ISSUED_FOR_BID','ISSUED_FOR_CHANGE','AS_BUILT','INFORMATION_ONLY','VOID',
     'DESIGN','PUBLISHED','DRAFT')
UNION ALL
SELECT 'deliverables', deliverable_id, version_purpose
  FROM deliverables
 WHERE version_purpose IS NOT NULL
   AND version_purpose NOT IN (/* 同上 16 值 */)
UNION ALL
SELECT 'deliverable_versions', version_id, version_purpose
  FROM deliverable_versions
 WHERE version_purpose IS NOT NULL
   AND version_purpose NOT IN (/* 同上 16 值 */);

-- p10_028 之前：非 NULL 且非 JSON 数组的 embedding 行必须为 0；>0 ⇒ 停并人工清理
SELECT count(*) FROM document_chunks
 WHERE embedding_vector IS NOT NULL AND jsonb_typeof(embedding_vector) <> 'array';
```

⚠️ 迁移 `p10_029` 的 `downgrade()` 是空操作（旧 `DESIGN`/`PUBLISHED`/`DRAFT` 无法靠 alembic 恢复）。

---

## ① 遗留账号迁移（TODO-137）

**为什么**：登录用的 id 是**派生值**（`uuid5(NAMESPACE_DNS, username)`）⇒ ⇒
若某个用户名被一条 **`user_id` ≠ 派生值**的遗留行占着 ⇒ ⇒ 登录时建行撞唯一约束
⇒ ⇒ 显式 409 `USER_ID_CONFLICT` ⇒ ⇒ ⇒ 那个用户**处处 404**。

```bash
cd pcs-backend
# 先干跑（只读）：把要迁的行列出来
uv run python scripts/migrate_legacy_user_ids.py --dry-run
# 真跑（幂等）
uv run python scripts/migrate_legacy_user_ids.py
```

**做完必须复核**（发布闸）：

```sql
SELECT count(*) FROM users WHERE user_id <> uuid5_derived(username);  -- 必须 = 0
```

⚠️ 脚本的判据用**应用层的** `derive_user_id`（`app/services/token_issuer.py`）
⇒ ⇒ 复核时**不要**另抄一份 uuid5 公式 ⇒ ⇒ 用脚本自己的输出：

```bash
uv run python scripts/migrate_legacy_user_ids.py --dry-run   # 输出「没有遗留账号」= 通过
```

⚠️ **迁移会删掉遗留行**（引用全部转走后删 ⇒ ⇒ 闸才绿）⇒ ⇒ ⇒ **先干跑**。

---

## ② seed 授权行（TODO-131）

**为什么**：物流面加了**项目级守卫** ⇒ ⇒ 任何没有 `UserProject` 授权行的用户
访问物流端点都 **404**（与「不存在」逐字同形 ⇒ ⇒ 枚举不出来，但**用不了**）。
⇒ ⇒ 每个环境都要给**实际使用者**授权：

```bash
cd pcs-backend
uv run python scripts/seed_user_project_access.py --username alice --project <项目 UUID>
```

- 该脚本**幂等**（同 `(user_id, project_id)` 重复跑覆盖角色）⇒ ⇒ 可重复执行。
- 用户**不在 `users` 表**时脚本会**建行**（`roles=[]`）⇒ ⇒ mock 登录的用户
  （alice / bob / carol / dan）也能拿到授权。
- ⚠️ 生产库的用户**必须先在 `users` 表里存在**（FK 约束）⇒ ⇒ 走真实登录路径即可。

---

## ③ 迁移与 ORM 一致（**两库各跑一次**）

```bash
cd pcs-backend
uv run alembic current     # 打印当前 revision
uv run alembic heads       # 打印 code 侧 head
uv run alembic check       # ORM ↔ 迁移 的漂移检查
```

⚠️ **四条读法，缺一条就会误判**：

1. **先确认它跑了** —— DB revision 落后 code head 时 `check` 直接拒绝
   （"Target database is not up to date"）⇒ ⇒ 那是**检查失败**，不是通过。
2. **退出码是 255**，不是 1。
3. **它只在「当前连接的那个库」上成立** ⇒ ⇒ `pcs` 与 `pcs_test` **各跑一次**。
4. **「无输出」不等于「一致」** ⇒ ⇒ ⇒ `exit 0` 才是。

⚠️⚠️ **一库一个进程**（alembic 的 `settings` 是 **pydantic 缓存实例**
⇒ ⇒ 同一进程内第二次改 `DATABASE_URL` **不生效**）⇒ ⇒ ⇒ 两库各起独立进程。

⚠️ 换库的方式**只能靠环境变量** ⇒ ⇒ 进程内派生（口令不落盘也不进命令行）：

```python
import os, re
from dotenv import dotenv_values
url = dotenv_values('.env')['DATABASE_URL']
os.environ['DATABASE_URL'] = re.sub(r'/pcs(\?|$)', r'/pcs_test\1', url)
```

⚠️ **不要**用 `Config.set_main_option('sqlalchemy.url', ...)` ⇒ ⇒
`alembic/env.py` 会用 `settings.database_url` **覆盖**你设的值
⇒ ⇒ ⇒ 所有命令照旧跑在**开发库**上（⇒ ⇒ exit 0 却根本没在目标库上跑）。

⚠️ **前置**：`p10_028`（`embedding_vector` ⇒ `vector`）要库里有 `vector` 类型
⇒ ⇒ ⇒ 判定 + 处置见 **「附 · pgvector 扩展」**（本节末尾）⇒ ⇒ ⇒ **先看它**。

---

## ④ 无遗留账号行（发布闸）

```bash
cd pcs-backend
uv run python scripts/migrate_legacy_user_ids.py --dry-run   # ⇒ 「没有遗留账号」
```

⇒ ⇒ > 0 ⇒ ⇒ 先做 ①。

---

## ⑤ 冻结存量行的基准大气压（批 M · TODO-264 · **幂等**）

```bash
cd pcs-backend
uv run python scripts/backfill_atmosphere_pa.py --dry-run   # 先看要冻结多少行
uv run python scripts/backfill_atmosphere_pa.py              # 真跑（幂等 ⇒ 可重复）
```

**为什么必须跑**：迁移 `p10_014` 只**加列**（`atmosphere_pa` 可空）⇒ ⇒ ⇒
**存量行**的列是 `NULL` ⇒ ⇒ ⇒ 读时回落「项目当前基准」
⇒ ⇒ ⇒ **改了项目 BEDD 气压之后，存量行还是会漂移** ⇒ ⇒ ⇒ 本脚本把存量行
**冻结**成**当前**的项目基准 ⇒ ⇒ ⇒ 从此不再漂移。

⚠️ **口径差（已知）**：冻结的是「**迁移时刻**的项目当前基准」⇒ ⇒ ⇒
若某项目在批 L 之后、跑本脚本之前改过 BEDD 气压 ⇒ ⇒ ⇒ 那批行的绝对含义
与当初换算时用的基准**差 ≤ 11.25 kPa**（改不动 —— 当初的基准**没落库**）。

⚠️ **回填不在迁移里**（迁移**不能** import app 代码 ⇒ ⇒ ⇒ 老库重跑行为会变）
⇒ ⇒ ⇒ 必须**每个环境各跑一次**（上面 ①②③④ 也是同样口径）。

⚠️ 脚本**只处理 `atmosphere_pa IS NULL` 的行** ⇒ ⇒ ⇒ **重复跑无害**。

---

## ⑥ 冻结存量**计算结果行**的基准大气压（批 Q · TODO-269 · **幂等**）

```bash
cd pcs-backend
uv run python scripts/backfill_calc_results_atmosphere_pa.py --dry-run   # 先看要冻结多少行
uv run python scripts/backfill_calc_results_atmosphere_pa.py              # 真跑（幂等 ⇒ 可重复）
```

**为什么必须跑**：迁移 `p10_015` 给 `psychro_results` / `cooling_tower_results`
**同批**加列（`atmosphere_pa` 可空）⇒ ⇒ ⇒ **存量行**的列是 `NULL`
⇒ ⇒ ⇒ 读时回落「项目当前基准」⇒ ⇒ ⇒ 改了项目 BEDD 气压之后存量行还是会漂移
⇒ ⇒ ⇒ 本脚本把存量行**冻结**成**当前**的项目基准。

⚠️ **口径差（已知 · 与批 M 同一口径）**：冻结的是「**迁移时刻**的项目当前基准」
⇒ ⇒ ⇒ 当初算的时候用的基准**没落库** ⇒ ⇒ ⇒ 改不动（≤ 11.25 kPa 的常数差）。

⚠️⚠️ **本脚本还会重算两表的 `record_hash`** ⇒ ⇒ ⇒ 因为
`compute_record_hash` 遍历**全部**列 ⇒ ⇒ ⇒ **加列** ⇒ ⇒ ⇒ 存量行的哈希载荷
变了 ⇒ ⇒ ⇒ 不重算 ⇒ ⇒ ⇒ 首次 STALE_RESOLVED 会**误报** `hash_changed`
⇒ ⇒ ⇒ **必须跑**（脚本里已含这一步）。

⚠️ **回填不在迁移里**（迁移**不能** import app 代码 ⇒ ⇒ ⇒ 老库重跑行为会变）
⇒ ⇒ ⇒ 必须**每个环境各跑一次**（上面 ①②③④⑤ 也是同样口径）。

⚠️ 脚本**只处理 `atmosphere_pa IS NULL` 的行**；`record_hash` 重算本身幂等
⇒ ⇒ ⇒ **重复跑无害**。

---

## ⑦ 补齐存量**计算结果行**的基准来源（批 S2j · TODO-271 · **幂等**）

```bash
cd pcs-backend
uv run python scripts/backfill_calc_results_atmosphere_source.py --dry-run   # 先看要补齐多少行
uv run python scripts/backfill_calc_results_atmosphere_source.py              # 真跑（幂等 ⇒ 可重复）
```

**为什么必须跑**：迁移 `p10_016` 给 `psychro_results` / `cooling_tower_results`
**同批**加列（`atmosphere_source` 可空 · 取值 `PROJECT_BEDD` / `STANDARD`）
⇒ ⇒ ⇒ **存量行**的列是 `NULL` ⇒ ⇒ ⇒ 事后答不出「这行算的是项目 BEDD
还是标准回落」⇒ ⇒ ⇒ 本脚本按**各项目当前**的 BEDD 气压来源补齐。

⚠️⚠️ **本脚本还会重算两表的 `record_hash`** ⇒ ⇒ ⇒ 因为
`compute_record_hash` 遍历**全部**列 ⇒ ⇒ ⇒ **加列**（`p10_016` 加了 5 列）
⇒ ⇒ ⇒ 存量行的哈希载荷变了 ⇒ ⇒ ⇒ 不重算 ⇒ ⇒ ⇒ 首次 STALE_RESOLVED 会
**误报** `hash_changed` ⇒ ⇒ ⇒ **必须跑**（脚本里已含这一步）。

⚠️⚠️ **存量行的 `merkel_integral` 复算不了** ⇒ ⇒ ⇒ 存量行**没有 Merkel
入参**（那 4 列是批 S2j 才加的）⇒ ⇒ ⇒ 只能**保留原值**
⇒ ⇒ ⇒ 脚本会**报告**这批行数（`merkel_integral_unrecomputable`）
⇒ ⇒ ⇒ 这是**已知的口径差**（与批 M / 批 Q 同族）⇒ ⇒ ⇒ **不是缺陷**。

⚠️ **回填不在迁移里**（迁移**不能** import app 代码）⇒ ⇒ ⇒ 必须
**每个环境各跑一次**。

⚠️ 脚本**只处理 `atmosphere_source IS NULL` 的行**；`record_hash` 重算本身幂等
⇒ ⇒ ⇒ **重复跑无害**。

---

## ⑧ 设备一览表**签发矩阵绑定**（批 2 Task 6 · TODO-308 · **幂等**）

**为什么必须跑**：裁决 2026-12-17 A1③ ⇒ 设备一览表**走交付物签署矩阵发布**
⇒ ⇒ ⇒ 发布端点必须能解析到「`(EQUIP_LIST, ISSUED_FOR_USE)`」这张矩阵
⇒ ⇒ ⇒ **没绑 ⇒ 409 `EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`**（裁决明写：
**明确报错，不静默放行**）。

⇒ ⇒ **新项目**在 `POST /projects` 里**同批**建绑定（同一个事务里连同记录矩阵
一起建）⇒ ⇒ ⇒ 新项目**当场就能发布**。
⇒ ⇒ **存量项目**（建项目于本批之前）**没有** ⇒ ⇒ ⇒ 设备一览表**永远发不出去**
⇒ ⇒ ⇒ ⇒ 本节就是那条路径。

⚠️ **前置**：先完成 ③ 的 `alembic upgrade head`（至少到 `p10_030`，绑定表才存在）。

```bash
cd pcs-backend
uv run python scripts/seed_equip_list_issuance_matrix.py --all --dry-run   # 先看要补多少个
uv run python scripts/seed_equip_list_issuance_matrix.py --all             # 真跑（幂等）
# 或只补一个项目：
uv run python scripts/seed_equip_list_issuance_matrix.py --project <项目 UUID>
```

⚠️ **幂等且不覆盖人工配置**：项目**已经**绑了 ⇒ 原样返回（**不夺走**
人工改过的矩阵）⇒ ⇒ ⇒ 重复跑**无害** ⇒ ⇒ ⇒ 「谁该签这一步」的决定权
仍在人手里。

⚠️ 脚本按 **`.env` 的 `DATABASE_URL`** 连库 ⇒ ⇒ ⇒ **不要**把口令写命令行。

---

## ⑨ 刷 `data_sheet_json` 加列后的存量行哈希（批 4b · TODO-026 · **幂等**）

⚠️ **前置**：先完成 ③ 的 `alembic upgrade head`（至少到 `p10_032`，7 张表的 `data_sheet_json` 列才齐全）。
⚠️ **运维特征**：回填一次性把全部行读入内存、对最新血缘逐行查询（N+1）、**整个回填在单个事务内** ⇒
⇒ ⇒ **必须在停写窗口（API + worker 已停）内跑**，否则可能与并发编辑互相覆盖；大库先评估内存与锁时长。

```bash
cd pcs-backend
uv run python scripts/backfill_data_sheet_json_record_hash.py --dry-run   # 先看有多少行
uv run python scripts/backfill_data_sheet_json_record_hash.py              # 真跑（幂等 ⇒ 可重复）
```

**为什么必须跑**：迁移 `p10_031`（试点 4 张）+ `p10_032`（铺开 3 张）给 **7 张**
结果表加了 `data_sheet_json` 列（JSONB · 可空）⇒ ⇒ ⇒ **加列** ⇒ ⇒ ⇒
`compute_record_hash`（`app/services/calc_lineage.py`）遍历**全部**列
⇒ ⇒ ⇒ 存量行的哈希载荷多了 `"data_sheet_json": None`
⇒ ⇒ ⇒ 库里存的 `record_hash` 与重算值不符
⇒ ⇒ ⇒ 首次 `STALE_RESOLVED` 会**误报** `hash_changed`。

⚠️⚠️ **还会刷 CIA 血缘基线** —— `VesselResult` / `CvResult` / `PumpResult`
在 CIA 扫描集里（`app/services/cia_engine.py::_CIA_SCAN_CLASSES`）
⇒ ⇒ ⇒ 比对基准 `data_lineage.change_diff_json["hash"]`（= `_compute_hash(record)`，
**含全部非 PK 列**）⇒ ⇒ ⇒ 加列 ⇒ ⇒ ⇒ 基准也过期
⇒ ⇒ ⇒ **不刷 ⇒ 首轮 CIA 扫描把存量行误标 STALE**
⇒ ⇒ ⇒ 脚本**一并刷** `change_diff_json["hash"]` + `change_diff_json["record_hash"]`
（后者是 `app/api/v1/change_impact.py` 读的那个键 ⇒ ⇒ ⇒ **两个键都要刷**）。

⚠️ **回填不在迁移里**（迁移**不能** import app 代码 ⇒ ⇒ ⇒ 老库重跑行为会变）
⇒ ⇒ ⇒ 必须**每个环境各跑一次**（上面 ①②③④⑤⑥⑦⑧ 也是同样口径）。

⚠️ **刷 `record_hash` ⇒ 客户端缓存的旧令牌失效** ⇒ ⇒ ⇒ 刷新前打开的编辑表单
保存时会拿到 409 `RECORD_EDIT_CONFLICT` ⇒ ⇒ ⇒ **刷新页面再编辑**。

⚠️ 脚本**幂等**（重算哈希排除自身与生命周期列 ⇒ 重复跑同一个值）⇒ ⇒ ⇒ **重复跑无害**。

---

## 🔎 部署后验证（`p10_028` .. `p10_035`）

每个目标库、**独立进程**执行：

```bash
cd pcs-backend
uv run alembic current     # 必须 = p10_035 (head)
uv run alembic heads       # 单 head p10_035
uv run alembic check       # exit 0（255 = 真漂移）
```

直查库（每个库各跑一次）：

```sql
-- 1) p10_028：embedding_vector 已是 vector，临时列已清理
SELECT data_type, udt_name FROM information_schema.columns
 WHERE table_name = 'document_chunks' AND column_name = 'embedding_vector';  -- udt_name = vector
SELECT count(*) FROM information_schema.columns
 WHERE table_name = 'document_chunks' AND column_name = 'embedding_vector_tmp';  -- 0

-- 2) p10_029：三列只含 13 值词表，旧 DESIGN/PUBLISHED/DRAFT = 0
--    （把上面预检 SQL 的词表裁到 13 值后应返回 0 行）
SELECT 'signature_matrices' t, count(*) FROM signature_matrices
 WHERE version_purpose IN ('DESIGN','PUBLISHED','DRAFT')
UNION ALL SELECT 'deliverables', count(*) FROM deliverables
 WHERE version_purpose IN ('DESIGN','PUBLISHED','DRAFT')
UNION ALL SELECT 'deliverable_versions', count(*) FROM deliverable_versions
 WHERE version_purpose IN ('DESIGN','PUBLISHED','DRAFT');

-- 3) p10_030..034：13 个新列存在（7 data_sheet_json + 5 hash_snapshot + 1 equipment_status_before_obsolete）
SELECT count(*) FROM information_schema.columns
 WHERE column_name IN ('data_sheet_json','hash_snapshot','equipment_status_before_obsolete')
   AND table_schema = current_schema();  -- 应为 13（若已有同名列以逐表清单核对）

-- 4) p10_030：每个项目都有 (EQUIP_LIST, ISSUED_FOR_USE) 绑定（返回 0 行）
SELECT p.project_id, p.project_no FROM projects p
 LEFT JOIN project_issuance_matrix_bindings b
   ON b.project_id = p.project_id AND b.doc_type = 'EQUIP_LIST'
  AND b.version_purpose = 'ISSUED_FOR_USE'
 WHERE b.project_id IS NULL;

-- 5) p10_035：CIA 最新基线索引存在
SELECT indexname FROM pg_indexes WHERE indexname = 'ix_data_lineage_record_latest';  -- 1 行
```

再复核：`seed_equip_list_issuance_matrix.py --all --dry-run` 全部显示「已有」；
`backfill_data_sheet_json_record_hash.py --dry-run` 重跑幂等；7 张表及
`VesselResult` / `CvResult` / `PumpResult` 的最新血缘基线无哈希失配；
`/api/v1/health` 返回 `status=ok`、`database=up`；日志无 `UndefinedColumn` /
`type "vector" does not exist` / superuser 错误；就绪审计干净。

---

## 附 · pgvector 扩展（**跑 `p10_028` 之前**）

**为什么**：`document_chunks.embedding_vector` 的列类型是 **`vector`**（迁移 `p10_028`）
⇒ ⇒ ⇒ 库里必须有 `vector` 类型 ⇒ ⇒ ⇒ 而 **PG 的扩展是 per-database 的**
⇒ ⇒ ⇒ 「在一个库里装一次」**不覆盖**别的库（scratch 库 / 将来新建的库）
⇒ ⇒ ⇒ 所以迁移 `p10_028` **自己**会 `CREATE EXTENSION IF NOT EXISTS vector`
⇒ ⇒ ⇒ **但那需要 superuser** ⇒ ⇒ ⇒ 应用账号不是 superuser 时
⇒ ⇒ ⇒ 迁移会**报人话错误**（不会静默跳过）⇒ ⇒ ⇒ **先确认扩展在**。

**判定（每个库各查一次）**：

```bash
psql -U pcs -h localhost -d pcs      -c "SELECT extversion FROM pg_extension WHERE extname='vector';"
psql -U pcs -h localhost -d pcs_test -c "SELECT extversion FROM pg_extension WHERE extname='vector';"
```

| 结果 | 判定 | 处置 |
|---|---|---|
| **有版本号** | 扩展已在 ⇒ ⇒ ⇒ 迁移里的 `CREATE EXTENSION IF NOT EXISTS` 是**空操作** | **无需动作** ✓ |
| **0 行** | 扩展没装 ⇒ ⇒ ⇒ 迁移会失败（`must be superuser` / `type "vector" does not exist`） | DBA 先建：`CREATE EXTENSION IF NOT EXISTS vector;`（**需 superuser**）⇒ ⇒ ⇒ 清单见 `docs/adr/signatures/dba-pgvector-install-request.md` |

⚠️ **两处版本号可能不同**（2026-12-17 实测）：宿主机 apt 集群 = **0.8.1** ·
compose 的 `pgvector/pgvector:pg18` 镜像 = **1.0.0** ⇒ ⇒ ⇒ **本仓用不到版本特性**
（列**不加 typmod** ⇒ ⇒ ⇒ 两版的 `vector` 行为一致）⇒ ⇒ ⇒ 差异登记在案，**不阻塞**。
⚠️ 向量维度暂未定（当前零 embedding 调用）⇒ ⇒ ⇒ 真正接入 embedding 时按所选模型再定（见 README §2.7）。

⚠️ **compose 侧**：`postgres` / `postgres-pgtest` 两个服务已换成 pgvector 镜像
⇒ ⇒ ⇒ 首次初始化时自动建扩展（`docker/pgvector-init.sql`）
⇒ ⇒ ⇒ ⚠️ **只对「空数据目录」生效** ⇒ ⇒ ⇒ **已有卷**的实例要手工补建：

```bash
docker compose exec postgres-pgtest psql -U pcs -d pcs_pgtest -c "CREATE EXTENSION IF NOT EXISTS vector;"
docker compose exec postgres-pgtest psql -U pcs -d pcs_test   -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

---

## 附 · AI 内网出口配置（**真开 AI 前**才需要 · 网段清单由 IT 提供）

**为什么**：AI 端点（`/api/v1/ai/*`）有一道**出口守卫**
（`app/api/v1/ai/routes.py::_ai_egress_guard`）⇒ ⇒ **每次 AI 请求**都重查：

- AI **开着**但 endpoint **没配** ⇒ **503 `AI_ENDPOINT_NOT_CONFIGURED`**；
- endpoint 解析到的 IP **不在** `INTERNAL_CIDRS` 内 ⇒ **503 `AI_ENDPOINT_NOT_INTERNAL`**；
- `INTERNAL_CIDRS` **本身非法**（如 `10.0.0.0/33`）⇒ **503 `AI_INTERNAL_CIDRS_INVALID`**。

⇒ ⇒ ⇒ **内网网段清单待 IT 提供**（见 README §2.7）⇒ ⇒ ⇒ **这一步在 AI 还没启用时
可以先不做** ⇒ ⇒ ⇒ 但**启用之前必须做完**。

**配置片段**（`pcs-backend/.env`）：

```bash
# ⚠️ 两项都是**部署级**配置 ⇒ **改了要重启**（不是运行时开关）
# ⚠️ `AI_ENDPOINT` 只是**回退值** ⇒ DB 里的 `system_settings.ai_endpoint` **优先**
AI_ENDPOINT=http://ai.internal.corp:8000
INTERNAL_CIDRS=10.0.0.0/8,172.16.0.0/12,192.168.0.0/16
```

**⚠️ 语义**（三条容易配错的）：

1. ⚠️ **env 侧故意没有 `AI_ENABLED`** ⇒ AI 的开关**单一真相源**是
   `system_settings.ai_enabled`（管理员在参数页改）⇒ ⇒ ⇒ env 再来一个开关
   只会让两个开关 AND ⇒ ⇒ ⇒ 「改了配置没用」。
2. ⚠️ `INTERNAL_CIDRS` 存**原始串**（逗号分隔）⇒ 解析只有一处
   （`app/core/ai_cidr.parse_cidrs`）⇒ ⇒ ⇒ 非法值会报出清晰错误，
   而不是散落在各处各解析一次。
3. ⚠️ `INTERNAL_CIDRS` 里的网段**越宽越危险**（它决定「AI 能不能把数据发出去」）
   ⇒ ⇒ ⇒ **只填 AI 服务真实所在的网段**，不要图省事填 `0.0.0.0/0`。

**复核**（AI 已启用时）：

```bash
curl -s http://<host>:<port>/api/v1/health | jq '.ai'
```

⇒ ⇒ ⇒ `status` 必须是 `ok`（否则按 `docs/RUNBOOK.md` §3.2 的表查）。

---

## 附 · 监控栈（P10-C · T1d）

```bash
docker compose -f docker-compose.yml up -d prometheus grafana
```

⇒ ⇒ 两个服务**都不映射宿主端口** ⇒ ⇒ ⇒ 只在 compose 内网可达
⇒ ⇒ ⇒ ⇒ ⇒ **但后端 API 在宿主上 ⇒ ⇒ ⇒ `/metrics` 跟着宿主端口一起暴露**
⇒ ⇒ ⇒

### ⚠️ **两个必做项**（评审 #9 / #13）

**① 宿主后端必须绑 `0.0.0.0`** —— uvicorn 默认只绑 `127.0.0.1`
⇒ ⇒ ⇒ 容器经 host-gateway 访问宿主的 127.0.0.1 **连不上**
⇒ ⇒ ⇒ 抓取目标永远 down ⇒ ⇒ ⇒ 四条指标告警全哑：

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**② 抓取目标可配**（端口不必与仓库一致）：

```bash
PCS_BACKEND_TARGET=host.docker.internal:8010 \
    docker compose -f docker-compose.yml up -d prometheus
```

⇒ ⇒ ⇒ 模板在 `deploy/prometheus/prometheus.yml`（占位符 `__PCS_BACKEND_TARGET__`）
⇒ ⇒ ⇒ 渲染在 `deploy/prometheus/entrypoint.sh`（`sed` ⇒ ⇒ ⇒ 免 envsubst 依赖）。

**③ 生产必须配 `METRICS_TOKEN`**（评审 #13）—— `/metrics` 与业务 API 同端口
⇒ ⇒ ⇒ 映射出去 = 整个局域网可读 ⇒ ⇒ ⇒ 而 `path` 标签**枚举全部路由模板**
⇒ ⇒ ⇒ ⇒ 拓扑泄漏 ⇒ ⇒ ⇒ 后端侧：配了就要 Bearer 令牌；
⇒ ⇒ ⇒ ⇒ **production 且没配 ⇒ ⇒ ⇒ 503**（fail-closed）。

```bash
# 后端
export METRICS_TOKEN='<随机长串>'
# Prometheus（令牌文件存在 ⇒ ⇒ ⇒ entrypoint 自动加 bearer_token_file）
install -m 600 /dev/null deploy/prometheus/secrets/metrics_token
printf '%s' "$METRICS_TOKEN" > deploy/prometheus/secrets/metrics_token
```

### ⚠️ 两个**环境事实**（2026-11-24 实测 · 不是配置问题）

| # | 事实 | 影响 | 处置 |
|---|---|---|---|
| 1 | ⚠️ **宿主 8000 端口被别的服务占着**（实测 `main:app` · 不是本仓）⇒ ⇒ 抓 `host.docker.internal:8000` ⇒ ⇒ **404** | 抓取目标 down | **换端口** ⇒ ⇒ ⇒ `PCS_BACKEND_TARGET=host.docker.internal:<端口>`（**不再改仓库里的 YAML**）⇒ ⇒ （或停掉占端口的服务）|
| 2 | ⚠️ **docker.io 本机不可达**（`registry-1.docker.io` IPv6 超时）⇒ ⇒ `prom/prometheus` · `grafana/grafana` 拉不动 | 监控栈起不来 | **镜像源是运营侧决定** ⇒ ⇒ ⇒ 仓库里**不写死**第三方镜像 ⇒ ⇒ ⇒ 需要时用 daemon 的 `registry-mirrors` 或 `docker tag` 改本地标签 |

⇒ ⇒ ⇒ 端到端已验：抓取目标 **up** · 抓到 `pcs_http_requests_total` · 标签是**路由模板** ✔
⇒ ⇒ ⇒ 告警规则 **6 条**（**后端不可达** · 5xx 率 · P95 延迟 · 队列积压 · **队列测不到** · 状态机失败）
⇒ ⇒ ⇒ ⚠️ 「后端不可达」那条（`up{job="pcs-backend"} == 0`）是评审 #10 新增
⇒ ⇒ ⇒ ⇒ ⇒ 没有它 ⇒ ⇒ ⇒ 后端整体挂掉时**五条全静默**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 只剩「队列测不到」那条会响 ⇒ ⇒ ⇒ ⇒ 而它把锅甩给 Redis
⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⚠️ 「队列测不到」那条限定了 `and on() (up == 1)`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 后端不可达时**由 BackendDown 报**（不重复报、不指错方向）
⇒ ⇒ ⇒ ⇒ ⚠️ ⚠️ **本机 docker.io 不可达 ⇒ ⇒ ⇒ 6 条规则未经 promtool 复核**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒（`absent()` 那条本批已改写 ⇒ ⇒ ⇒ 表达式也变了）
⇒ ⇒ ⇒
⇒ ⇒ ⇒ Grafana 仪表盘**已预置**（`deploy/grafana/dashboards/pcs-overview.json` · 8 个面板）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 容器一起来就有 ⇒ ⇒ ⇒ 不用手工导入 JSON ✔
⇒ ⇒ ⇒ ⚠️ **旧 grafana 卷要处理** —— 数据源现在**钉了 `uid: prometheus`**
⇒ ⇒ ⇒ ⇒ 旧卷里那条数据源的 uid 是 Grafana **随机生成**的 ⇒ ⇒ ⇒ 撞名
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ Grafana 启动会报 `Datasource provisioning error: data source not found`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 处置：删旧卷（`docker compose down -v grafana`）或删掉旧数据源
⇒ ⇒ ⇒ ⚠️ 「队列测不到」那条是因为队列深度是 **scrape 时现读 Redis** 的
⇒ ⇒ ⇒ ⇒ ⇒ 读不到 ⇒ ⇒ ⇒ **序列不产出**（不是报 0）⇒ ⇒ ⇒ ⇒ ⇒ 「测不到」与「真的是 0」可区分 ✔

## 附 · 生产镜像（TODO-212 · **真镜像验证** · 2026-11-30）

> **为什么要有这一节**：生产镜像**从未在真镜像上跑过** ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ 而「**真镜像**（源码 baked in）」与「**dev 通道**（compose 挂载宿主源码）」
> ⇒ ⇒ ⇒ **看见的不是同一件事** ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ dev 通道挂载宿主源码 ⇒ ⇒ ⇒ ⇒ ⇒ **看不见**「源码 baked in」的缺陷
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

### ⚠️ 真镜像实测**查出三个缺陷**（都已修 ⇒ ⇒ ⇒ 清单在此 ⇒ ⇒ ⇒ 免得重犯）

| # | 缺陷 | 症状 | 根因 | 修法 |
|---|---|---|---|---|
| 1 | 🔴 **镜像根本起不来** | `PressureDropInputError: fittings K 值表 fixture 缺失` | `app/services/pipe/pressure_drop_service.py` 的 `_K_TABLE` 是**模块级常量** ⇒ ⇒ ⇒ **导入期**就读 `tests/…/fixtures/fittings_k_default.json` ⇒ ⇒ ⇒ 而 `.dockerignore` **排掉 `tests/`** ⇒ ⇒ ⇒ ⇒ ⇒ 整个 app ImportError | fixture 迁 **`data/`**（仓库既有的**运行时数据**落点）· service 与单测共用同一份 |
| 2 | 🔴 **compose 的 migrate/seed 挂死 6 分钟** | 容器内 `uv run` 停在 `futex_do_wait`（等 `/opt/uvcache` 的**缓存锁**）| `uv run` 要**校验 / 同步**环境 ⇒ ⇒ ⇒ 要动缓存 ⇒ ⇒ ⇒ 而容器网络到 pypi 镜像**被限速**（P10-C 坑 #2）| 两个一次性写者**直用镜像里装好的 venv**（`/opt/venv/bin/…`）⇒ ⇒ ⇒ 与 Dockerfile 自己的原则一致 |
| 3 | 🟡 **同类第二处** | —— | `app/services/flash/saturation_helper.py` 也读 `tests/` 里的 golden fixture（**懒加载** ⇒ ⇒ ⇒ 导入不炸 ⇒ ⇒ ⇒ 但生产路径一旦调用就炸）| ✅ **已闭**（2026-12-01 · fixture 迁 `data/`）⇒ ⇒ ⇒ **并加了架构守卫**（`tests/architecture/test_no_runtime_tests_path.py` ⇒ ⇒ ⇒ AST 判据 ⇒ ⇒ ⇒ 「`app/` 里不许有指向 `tests/` 的路径拼接」）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 复发即红 |

⇒ ⇒ ⇒ ⇒ ⇒ **共同教训**：**dev 通道（挂载源码）验证不了生产镜像**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

### ⚠️ 本轮的**网络事实**（2026-11-30 · 怎么把构建跑通的）

| # | 事实 | 影响 | 处置 |
|---|---|---|---|
| 3 | ⚠️ **`pypi.org` 实测 0.08 MB/s**（单个 6.6 MB 的 wheel 要 **82 s**）⇒ ⇒ ⇒ 单个文件还可能 `Connection reset` ⇒ ⇒ ⇒ 整轮构建 **> 25 分钟**下不完 | 从零重建**极慢** | ⇒ ⇒ ⇒ **① 用镜像源 build-arg**（`mirrors.aliyun.com` 实测 **0.7 s/包** ⇒ ⇒ ⇒ 快 100 倍）⇒ ⇒ ⇒ **② `UV_HTTP_TIMEOUT` / `UV_HTTP_RETRIES` 做成 build-arg**（默认仍是 600 s × 10 ⇒ ⇒ ⇒ 本轮用 **60 s × 3** ⇒ ⇒ ⇒ **失败快**）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **一轮几分钟下完** ✔ |

⇒ ⇒ ⇒ ⚠️ **镜像源仍不写死**（评审 #26）：Dockerfile 的**默认仍是官方源**
⇒ ⇒ ⇒ ⇒ ⇒ 第三方**只作 build-arg 覆盖** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⚠️ **构建必须串行** ⇒ ⇒ ⇒ ⇒ BuildKit 的**缓存挂载跨构建共享**
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

### ⚠️ **镜像源不写死** ⇒ ⇒ ⇒ 两侧都验过（评审 #26 的口径）

| 构建方式 | 镜像里的 `UV_INDEX_URL` | 结论 |
|---|---|---|
| `docker build --build-arg UV_INDEX_URL=<镜像源> …` | 镜像源 | ✅ **build-arg 覆盖生效** |
| `docker build …`（**不传** build-arg）| **官方** `https://pypi.org/simple/` | ✅ **默认走官方**（不写死第三方）|

⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

### ✅ 五项验证（**命令 + 输出** ⇒ ⇒ ⇒ 不是「已验证」三个字）

| # | 检查项 | 命令 | 实测 |
|---|---|---|---|
| 1 | **`ENV=production` fail-closed** | `docker run --rm pcs-backend:local`（**不给** `SECRET_KEY`）| ✅ 容器**拒绝启动** ⇒ ⇒ ⇒ `RuntimeError: SECRET_KEY 环境变量必须在 production 设置（>=32 字节强随机）` ⇒ ⇒ ⇒ **报的是生产断言**（不是 fixture 缺失 ⇒ ⇒ ⇒ ⇒ ⇒ 缺陷 1 修完才有的这个结果）|
| 2 | **非 root 能用 uv 缓存** | `docker run --rm --entrypoint sh pcs-backend:local -c "id; mkdir -p /opt/uvcache/probe"` | ✅ `uid=10001(pcs)` · `/opt/uvcache` 属 `pcs` ⇒ ⇒ ⇒ **可写**（`CACHE-WRITABLE-OK`）|
| 3 | **flock 在镜像里** | `docker run --rm --entrypoint sh pcs-backend:local -c "command -v flock"` | ✅ `/usr/bin/flock`（util-linux 2.38.1）|
| 4 | **compose 的 migrate / seed** | `docker compose --profile test run --rm --no-deps migrate` · `… seed` | ✅ **exit 0** · ✅ **exit 0**（两个种子脚本都跑完）|
| 5 | **车道锁互斥**（宿主持锁 ⇒ ⇒ ⇒ 容器被拒）| 宿主 `flock` 持锁 ⇒ ⇒ ⇒ 跑 `docker compose run --rm seed` | ✅ 容器**非零退出** + stderr `FAIL: 另一条车道…正在跑` |

⇒ ⇒ ⇒ ⇒ ⇒ **另**：镜像里**必须有** `data/` 的运行时数据
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

---

## 附 · 车道互斥（同一时刻只有一条能建 schema）

`migrate` / `seed` / PG 车道 / E2E 车道**都写 `pcs_pgtest`** ⇒ ⇒ 必须互斥：

| 谁 | 怎么抢锁 |
|---|---|
| PG 车道 | `bash scripts/pytest_pg.sh`（**唯一入口**）|
| E2E 车道 | `bash scripts/pytest_e2e.sh` |
| 测试栈 | `bash scripts/compose_test_stack.sh` |
| **裸 `docker compose run --rm seed`** | ✅ **P10-C · T0-2 起也抢锁** ⇒ ⇒ 抢不到 ⇒ ⇒ 非零退出 |

⇒ ⇒ 锁文件：`pcs-backend/.tmp/lane.lock`（同一 inode ⇒ ⇒ 宿主与容器互斥）。

---

## 关联

- **TODO-131**（seed 授权行）· **TODO-137**（遗留账号迁移）· **TODO-163**（容器侧锁）
- 计划：`docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md`
- `CLAUDE.md` 的「发布前检查」是**本文的摘要版** ⇒ ⇒ 两处口径一致。
