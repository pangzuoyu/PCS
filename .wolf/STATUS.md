# STATUS — PCS

> Read this FIRST when starting a session. Last updated: 2026-12-09（第 **98** 轮 · **批 S2f**
> = **TODO-272 收尾**：`POST /cv/calculate` 缺省 `SG`/`dP_bar` ⇒ **422**（原 **500**）
> ⇒ **同族普查**（纯计算端点全扫）+ **新棘轮**「无 ≥500」）
> ⇒ 台账还开 **57** 条 · 已关闭 **191** 条 · ⚠️ **待 push = 4 个 commit**（批 S2e 两个 + 批 S2f 两个；⚠️ 批 S2d 及以前**已 push** ⇒ `origin/main` = `5b67198f`）
> ⇒ ⇒ ⇒ 本文件 ~2k token；**规则类知识在 `.wolf/cerebrum.md`**（按主题查，别通读）。

---

## ✅ Done（第 98 轮 · 批 S2f · 2026-12-09 · ⚠️ **未 push**）

| 任务 | 落地 |
|---|---|
| **S2f-1 · 根因两层** | ① `req.model_dump()` 把**没传的**可空字段**也**写成 `None` ⇒ `kwargs.get(name, default)` 的 `default` **取不到**（只对「键不存在」生效）⇒ **必填校验被静默绕过** ⇒ `None <= 0` ⇒ **TypeError ⇒ 500**；② 端点用 `HTTPException(422, detail={...})` ⇒ 全局 handler 渲染成 `code="HTTP_422"` + **dict 的 repr**（bug-058 同形状）|
| **S2f-2 · 引擎修法** | `app/services/cv/cv_engine.py` ⇒ 新增 **`_num(kwargs, name, default, *, phase, hint)`** 三态取值（有值 ⇒ 原值；缺省/null 且有 default ⇒ 回落 default ⇒ **与「不传」逐字同义**；缺省/null 且 **`default is None`**（=必填）⇒ 抛 `ValueError` ⇒ 端点 422）⇒ LIQUID 的 `SG`/`dP_bar` 走**必填判据**（缺省 ⇒ 422，而不是「用默认值接着算」⇒ 那会算出**物理上无意义**的结果）⇒ `_compute_flash_correction` 的 `float(None)` 一并改走 `_num` |
| **S2f-3 · 端点修法** | `app/api/v1/cv.py` ⇒ 改抛 **`PcsError(code="CV_INVALID_INPUT", message=str(e), status=422)`** ⇒ 信封 `{code, message}`（⚠️ **契约未变** ⇒ 未滚 baseline）|
| **S2f-4 · 测试** | `tests/api/v1/test_cv_api.py` **+4 例**（缺 `SG` / 缺 `dP_bar` / 显式 `null` 必填 / 显式 `null` 可选 ⇒ **201**）⇒ 断言信封 `code` + 消息点名字段 + **不含** `Traceback`/`NoneType` + `code != "HTTP_422"` |
| **S2f-5 · ③ 同族普查** | 新棘轮 `tests/api/v1/test_compute_endpoints_no_5xx.py` ⇒ 矩阵里**全部纯计算端点**用最小请求体打一遍 ⇒ **无一** ≥500（唯一例外 `POST /report/generate` 的 **503 `REPORT_QUEUE_UNAVAILABLE`** ⇒ 设计如此 ⇒ 登记 `ALLOWED_5XX` 带理由）⇒ ⇒ ⇒ 另配「**集合非空**」自检 |
| **S2f-6 · 附带查清** | `POST /psychro/saturation-water-content/calculate` 的 **200 + `null` 结果** = **NaN** 序列化 ⇒ **SPEC §3.2.5「不抛错」约定** ⇒ ⇒ ⇒ **非缺陷** ⇒ 不登记 TODO |
| **变异自证 4 处** | M1「`_num` 回落 default」⇒ **4 红** · M2「端点不兜 `ValueError`」⇒ **4 红** · M3「错误码改 `HTTP_422`」⇒ **3 红** · M4「**关键字表改空**」⇒ **1 红**（⚠️ 主棘轮**仍绿** ⇒ 「一条棘轮可能整体失效而自己不知道」⇒ 自检断言是必须的）⇒ ⇒ ⇒ 还原后 **11 passed** |
| **QA（5 车道 + 8 闸门 + 前端）** | **车道逐条**：默认 **7239 passed** · pcs_test **103 passed** · PG **56 passed** · E2E **40 passed** · 视觉 **4 passed** ⇒ 全 EXIT=0 · **闸门 8 道全 EXIT=0**（ruff · SAST 高危未处置 0 · 告警 6 规则行为符合 · 文档+台账 57/191/168 · 载荷裸字段 71 ≤ 基线 71 · G-08 无漂移 · 迁移 154 迁移 0 violation · 镜像应用层未处置 0）· **前端** typecheck/lint/vitest 全 EXIT=0（**136 files / 1208 tests passed**）· ⚠️ **两处红如实记录**：默认车道首跑 1 红 = **模块依赖文档过期**（`gen_module_dependencies.py` 修后复跑 7239 绿）· PG 首跑 1 红 = **ws/Redis 抖动**（隔离复跑 56 绿）⇒ 见 `.gstack/qa-reports/qa-report-pcs-backend-2026-12-09-batch-s2f.md` |
| **文档** | CHANGELOG 批 S2f 条目（**有对外行为变化** ⇒ 发布说明）· 解法文档 `docs/solutions/testing-issues/explicit-null-and-absent-are-the-same-shape.md` · 台账 **TODO-272 已闭**（正文搬进 `docs/archives/TODOS-closed.md`）· **新登记 `TODO-274`**（`GAS`/`TWO_PHASE` 经 API 不可用 ⇒ 契约变更 ⇒ 须先写计划 + 用户批准）· cerebrum §A +1 / §C +2（46 → 48）· buglog **`bug-2329`**（生产端缺陷 ⇒ `fix_commit` = `df428362`）|
| **提交（⚠️ 未 push）** | `fix(backend)` + `docs(wolf)` 两个 commit |

**更早**：第 97 轮批 S2e = **TODO-128 的 record-scoped 第五部分（收尾）** ⇒ **矩阵面已闭** 185/186 + 1 条显式豁免 = 186/186 · 第 96 轮批 S2d（`util` 3 + `heat` 2 + `checklist` 1 + `supplier` 6）· 第 95 轮批 S2c（`records/piping` 6 + `change-impact` 3）· 第 94 轮批 S2b（第二部分 + 审计工具跨模块盲区 · bug-2328）· 第 93 轮批 S2（第一部分 19）· 第 92 轮批 S1 · 第 91 轮批 R = **TODO-270** · 第 90 轮批 Q = **TODO-269** · 第 89 轮批 P · 第 88 轮批 O · 第 87 轮批 N · 第 86 轮批 M · 第 85 轮批 L · 第 84 批 K · 第 83 批 J · 第 82 批 I · 第 81 批 H · 第 80 批 G · 第 79 批 F · 第 78 批 E · 第 77 批 D · 第 76 批 C · 第 75 批 B · 批 A = **014**。

---

## 🚀 Next quest

✅ **TODO-272 已闭（批 S2f）** ⇒ ⇒ ⇒ **cv 缺省输入 ⇒ 422** ⇒ ⇒ ⇒ ③ 同族普查**已做完**
⇒ ⇒ ⇒ 纯计算端点**无其它**「缺省 ⇒ 500」⇒ ⇒ ⇒ 另开 **`TODO-274`**（`GAS`/`TWO_PHASE` **契约缺字段** ⇒ 恒 422 ⇒ **须先写计划 + 用户批准**）。

1. ⏭ **TODO-129 的后半**：「逐个判 `role_only` / `none` 是不是真缺口」**没做完** ⇒ 守卫端点 **186** 个 ⇒ 余 **143**（`role_only` **132** + `none` **11**）待判（守卫可能在 service 层 ⇒ **候选缺口 ≠ 真缺口**）。
2. ⏭ **TODO-274**（`cv/calculate` 的 `GAS`/`TWO_PHASE` 经 API 不可用 ⇒ 契约变更 ⇒ **须先写计划 + 用户批准**）· **TODO-273**（审计工具**看不见跨模块 service 层守卫** ⇒ `report-builder` 4 个端点被误判 ⇒ 靠显式差集清单兜住；⚠️ 批 S2b 修的是 **api 层**跨模块，**service 层**盲区仍在）。
3. ⏭ **TODO-271**（**产品语义裁决** ⇒ 须先写计划 + 用户批准）：`merkel_integral` 仍无落库路径 ⇒ 页面只算不落库 ⇒ 冷塔结果页的积分字段**仍是手填** ⇒ 与批 Q「落库行钉死基准」口径不一致。
4. ⏭ **批 K 残余 5 条** · **TODO-069** 冲突（D-4 已裁「不做」⇒ 旧裁决未被推翻 ⇒ 要改须先写计划）· **T-08 / B-5**（大改 · 须先写计划 + 用户批准）· **T-02**（未裁决）· **P10-D 压测**（无细计划 ⇒ 须先写计划）· **TODO-259**（cerebrum 清退 · 专门会话）。
5. ⚠️ **上线前置 3 项未达成（交人）**：TODO-224 周期性备份 · TODO-225 告警静默/升级路径 · TODO-226 应急联系人。
6. ⚠️ **ADR ↔ 棘轮会漂移**（批 F 登记 · 仍未做）⇒ 流程：**先改棘轮让它红** ⇒ 再改实现 ⇒ 最后更新 ADR。
7. ⏭ **push 需另行授权**（⚠️ **实测只有 4 个 commit** 待 push：批 S2e 两个 + 批 S2f 两个 ⇒ ⇒ ⇒ 批 S2d 及以前**已 push** ⇒ ⇒ ⇒ `origin/main` = `5b67198f` ⇒ ⇒ ⇒ 台账里那个「19 个」是**过期数字** ⇒ ⇒ ⇒ **动手前先量**）。

---

## Context

- 分支 `main` · 上游 `origin/main` = **`5b67198f`**（批 S2d docs）⇒ ⇒ ⇒ **待 push = 4 个**（批 S2e 两个 + 批 S2f 两个）⇒ ⇒ ⇒ ⚠️ 批 S2d 及以前**已 push**。
- ⚠️ `uv run pytest` **必须在 `pcs-backend/` 下跑**（仓库根 ⇒ conda py3.13 ⇒ `INTERNALERROR`）；`check_openapi_payload_coverage.py` 同理 ⇒ ⚠️ 那个脚本**退出码恒 0** ⇒ 别用退出码判它成功；**`alembic` 走 `uv run python`**（裸 `python3` 缺 `psycopg`）；`scan_image_vulns.py` / `check_sast.py` 在**仓库根** `scripts/`。
- ⚠️ **后台跑测试要 `dangerouslyDisableSandbox: true`** ⇒ 否则**进程被沙箱杀掉**（输出文件 0 字节、看着像没跑）⇒ ⇒ ⇒ 后台跑长车道（默认车道 ≈17 分钟）必须带这个参数。⚠️ **别用 `ps` 判后台任务死活** ⇒ 本机 `ps` 被 **rtk 过滤** ⇒ 计数恒 0 ⇒ **假「没跑」** ⇒ ⇒ ⇒ 判据用**车道脚本自己的锁**。
- ⚠️ **闸门脚本别与任何车道并发跑**（批 S2c 自撞过 ⇒ 2 条假红 ⇒ 隔离复跑 14 passed）⇒ ⇒ ⇒ **真出假红先隔离复跑**再动代码。⚠️ 只读文档类的检查（如 `check_todo_ledger.py`）**不碰 DB** ⇒ 可与车道并发。
- ⚠️ **跑测试时别改源码**（车道会重新收集 ⇒ 污染结果）⇒ ⇒ ⇒ 文档类改动也等车道跑完再落。
- ⚠️ `.env` 口令不要写命令行（会被权限分类器拦）⇒ **一库一个进程**（alembic `settings` 是 pydantic 缓存 ⇒ 同进程换库不生效）· 退出码 **255** 不是 1 · 「无输出」≠「一致」⇒ **直查库**。
- ⚠️ 改 ORM 列 ⇒ 忘了重生成 `docs/schema_compact_orm.md` ⇒ 默认车道红；**改契约 ⇒ 滚 `openapi-baseline.json`**；**改模块依赖 ⇒ 重生成 `docs/architecture/module-dependencies.md`**。
- ⚠️ **「断言」≠「机制被证明」** ⇒ 每条棘轮都要**做一次变异**看它**红** ⇒ ⚠️ **变异要打到「意图的那个机制」上** ⇒ ⚠️ **看退出码要拿脚本自己的** ⇒ ⚠️ **把生产守卫改成 fail-open 会被安全分类器拦** ⇒ 改成**等价的测试侧观察点**。
- ⚠️ **「整条断言有牙」≠「每一层都在承重」** ⇒ ⇒ ⇒ 批 S2c / S2d 补了**逐层**变异 ⇒ ⇒ ⇒ 红在**上一层**时别当成「这一层有牙」。
- ⚠️ **一条棘轮可能「整体失效」而自己不知道**（批 S2f M4：关键字表改空 ⇒ **主棘轮仍绿** ⇒ 它只是**什么都没测**）⇒ ⇒ ⇒ **数据驱动棘轮都要配「集合非空」自检**。
- ⚠️ **静态守卫发现工具的盲区不会自己消失** ⇒ 修盲区时要问「有没有**反向用例**钉住它」。
- ⚠️ **「台账/上一批报告里的规模」不可信 ⇒ 动手前先量**。
- ⚠️ **`client` fixture 把守卫 mock 成永远 True** ⇒ 越权断言**恒绿** ⇒ 必须 `strict_client`；**角色闸在项目守卫之前** ⇒ 挑错角色 ⇒ **403 盖住 404** ⇒ 角色要**运行时探测**；**SYSTEM_ADMIN bypass 项目守卫** ⇒ 兜底角色绝不能是它。
- ⚠️ **JSX 文本节点里的 `**` 是字面量**（不是 markdown）⇒ 单测抓不到 ⇒ **只有浏览器截图能看见** ⇒ bug-2323。
- ⚠️ 规则类知识（Do-Not-Repeat）都在 `.wolf/cerebrum.md` ⇒ 按主题查，**别通读**（⚠️ 已超体积目标 ⇒ 见 TODO-259）。
