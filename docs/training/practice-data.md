# PCS 培训练习数据（**指针**）

> **SPEC §3.2.5（P10-DOC-001）交付物 ④「培训材料 · 练习数据」**
>
> ⚠️⚠️ **偏离登记 D-E5**：本仓**已有**可复用的种子 ⇒ ⇒ ⇒
> ⇒ ⇒ ⇒ ⇒ ⇒ **本册不造新的数据** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **只给指针 + 用法**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 数据一**直**在演进 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **另造一份必然腐烂**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 腐烂的练习数据 = 讲课时当场翻车。
>
> ⚠️ **全部是幂等脚本** ⇒ ⇒ ⇒ 反复跑不会脏。

---

## 一、灌数据（一条命令）

```bash
cd pcs-backend
uv run python scripts/seed_e2e_data.py     # 项目 / 用户 / 物流（基础集）
uv run python scripts/seed_e2e_flows.py    # 流程级（物流 / 矩阵 / 交付物 / 记录 / 设备 / 报表定义）
```

⚠️ **两个都要跑** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **只跑第一个** ⇒ ⇒ ⇒ UI 流里**没有**交付物、矩阵、报表定义可演
⇒ ⇒ ⇒ ⇒⇒ 只跑第二个 ⇒ ⇒ ⇒ 基础的项目/授权行缺失 ⇒ ⇒ ⇒ ⇒⇒ 两个是**互补**的。

⚠️⚠️ **绝不要在生产库跑种子** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ `--reset` 会**按固定 UUID 列表删行**（只删自己造的）⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ 但 ⚠️ **`users` 表一个都不删**（`user_id` 是**派生值**
⇒ ⇒ ⇒ ⇒⇒ 与真实 AD 账号**完全相同** ⇒ ⇒ ⇒ ⇒⇒ 按 id 删 = **删掉真实账号**）。

### 重置

```bash
uv run python scripts/seed_e2e_data.py --reset
uv run python scripts/seed_e2e_flows.py --reset
```

⚠️ `--reset` 的删除顺序有**依赖**（外键 CASCADE 链：授权行 → 矩阵绑定 → Stream → …）
⇒ ⇒ ⇒ ⇒ ⇒ **按上面的顺序**跑 ⇒ ⇒ ⇒ ⇒ ⇒ 别只跑一个。

---

## 二、练习账号

### 2.1 mock 登录账号（**仅非生产**）

| 用户名 | 角色（claim）| 用途 |
|---|---|---|
| `alice` | `DESIGNER` | **主操作账号**（设计者）⇒ ⇒ ⇒ 提交签署的人 |
| `bob` | `CHECKER` | 校核 ⇒ ⇒ ⇒ 签署步「通过」的人 |
| `carol` | `APPROVER` | 批准 |
| `dan` | `SYSTEM_ADMIN` | 管理员（⚠️ **项目守卫对 SYSTEM_ADMIN 全局 bypass** ⇒ ⇒ ⇒ ⇒ 他什么都看得到 ⇒ ⇒ ⇒ ⇒ ⇒ **别拿他演示 404**）|
| `erin` | `DESIGNER` | ⚠️ **故意不授权** ⇒ ⇒ ⇒ ⇒⇒ **404 教学专用账号** |

⚠️ **mock 登录不落 `users` 表**（ADR-0046 §③b）⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ alice / bob / carol / dan / erin 的**授权行**由**种子脚本**建
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **没跑种子 ⇒ 全站 404**。

### 2.2 种子里的项目内账号（`user_projects` 授权行）

| 用户名 | 项目内角色 | 用途 |
|---|---|---|
| `e2e-designer` | `DESIGNER` | 签署链第 1 步 |
| `e2e-checker` | `CHECKER` | 签署链第 2 步 |
| `e2e-reviewer` | `REVIEWER` | 签署链第 3 步 |
| `e2e-approver` | `APPROVER` | 签署链第 4 步 |
| `e2e-admin` | `VIEWER` | 只读 |
| `alice` | `DESIGNER` | 前端真后端通道的主账号 |
| `e2e-outsider` | **（无授权行）** | 跨项目 ⇒ **404** |

⚠️ **项目内角色合法值只有 6 个**：`DESIGNER` · `CHECKER` · `APPROVER` ·
`REVIEWER` · `VIEWER` · `PROJECT_LEAD` ⇒ ⇒ ⇒ ⇒ ⇒ **没有 `TEST_VIEWER`**。

### 2.3 教学怎么用这些账号

| 教学点 | 用谁 | 演示什么 |
|---|---|---|
| 提交签署 | `alice`（或 `e2e-designer`）| DRAFT → IN_APPROVAL |
| 签署步通过 | `bob`（或 `e2e-checker`）| IN_APPROVAL → CHECKED |
| **404 排障** | `erin` 或 `e2e-outsider` | 一片 404（**与「不存在」同形**）|
| 管理功能 | `dan` | 参数 / 用户 / 项目 |
| ⚠️ **不要用** `dan` 演示 404 | `dan` | SYSTEM_ADMIN **全局 bypass** ⇒ ⇒ ⇒ 拿不到 404 |

---

## 三、种子造了什么（对着哪个单元）

| 单元 | 需要的东西 | 在哪 |
|---|---|---|
| 单元 1 · 快速上手 | 项目 + 授权行 + 一条 Stream | `seed_e2e_data.py` |
| 单元 2 · 物流导入 | 物流模板 + 一条**故意的坏行** | ⚠️ **没有现成坏行** ⇒ ⇒ ⇒ ⇒ **现场在 Excel 里改坏一行**（见 [视频脚本 V4](video-script.md#v4-批量导入物流并读懂失败项10-min)）|
| 单元 3 · 设备计算 | 设备表 + 参数 | `seed_e2e_flows.py`（设备）|
| 单元 5 · 签署 | **签署矩阵 + 矩阵绑定** + 记录 | `seed_e2e_flows.py` |
| 单元 6 · 报表 | **报表定义** | `seed_e2e_flows.py` |
| 单元 7 · 404 | `erin` / `e2e-outsider` | 见 §2.3 |

⚠️ **`erin` 的特殊性**：它是**唯一**能同时满足
「角色闸放行（DESIGNER）」**且**「项目守卫拦下（无授权行）」的账号
⇒ ⇒ ⇒ ⇒⇒ `bob`/`carol` 会在**角色闸**就 403 ⇒ ⇒ ⇒ ⇒⇒ `dan` 会被 **bypass**
⇒ ⇒ ⇒ ⇒⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **只有 `erin` 能演示出「404 而不是 403」**。

---

## 四、其它可复用的种子（配置类）

配置类（系数表、公式、管道等级…）的种子在 `pcs-backend/scripts/` 下，
按模块分文件（`p6_*_seed_*.py` / `p7_*_seed_*.py`）⇒ ⇒ ⇒

```bash
ls pcs-backend/scripts/ | grep seed
```

⚠️ **多数是 `p6_*` 编号的一次性迁移脚本** ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ **不要在培训里逐个跑** ⇒ ⇒ ⇒ ⇒⇒ 只在需要补某个模块时按需跑。

---

## 五、练习环境的清理

```bash
# 只删种子自己造的行（不碰业务数据、不碰 users 表）
uv run python scripts/seed_e2e_data.py --reset
uv run python scripts/seed_e2e_flows.py --reset
```

⚠️ ⚠️ **`--reset` 绝不要对着生产库跑** ⇒ ⇒ ⇒
⇒ ⇒ ⇒ 它按**固定 UUID** 删 ⇒ ⇒ ⇒ ⇒ ⇒ 撞上真实数据就是事故。

---

## 关联

- [课件大纲](course-outline.md) · [视频脚本](video-script.md) · [讲师手册](instructor-guide.md)
- [用户手册](../manual/user-guide.md) · [FAQ](../manual/faq.md)
