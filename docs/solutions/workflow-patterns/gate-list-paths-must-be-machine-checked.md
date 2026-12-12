---
module: `CLAUDE.md` 的**批末闸门清单**（路径 + 写法）
date: 2026-12-12
problem_type: workflow_pattern
component: docs
severity: medium
symptoms:
  - "照 `CLAUDE.md`「Per-Batch QA Gate」段抄命令跑闸门 ⇒ ⇒ ⇒ `python3 pcs-backend/scripts/check_sast.py` 报 `can't open file` ⇒ ⇒ ⇒ **闸门看起来「跑了」**（脚本根本没启动 ⇒ 什么都没查）⇒ ⇒ ⇒ **假绿**"
  - "`pcs-backend/scripts/scan_image_vulns.py --image <tag>` 同形 ⇒ ⇒ ⇒ 两个闸门**一次都没被这条清单真正执行过**"
  - "⚠️ **同族第三处（路径对 · 写法错）**：`pcs-backend/scripts/check_openapi_payload_coverage.py` **文件存在** ⇒ 但它 `import app` ⇒ ⇒ ⇒ **必须用后端 venv 的解释器**跑 ⇒ ⇒ ⇒ 照抄 ⇒ ⇒ ⇒ `ModuleNotFoundError` ⇒ ⇒ ⇒ ⇒ 闸门根本没启动 ⇒ ⇒ ⇒ ⇒ **假绿**（⚠️ **不是** CWD 问题 —— `app` 是 editable 装进 venv 的 ⇒ **CWD 无关**）"
  - "闸门清单**不是从仓库里读出来的** ⇒ ⇒ ⇒ 手抄就会漂 ⇒ ⇒ ⇒ 而**没有任何东西会发现它漂了**"
root_cause: hand_copied_gate_list_is_not_derived_from_the_repo
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - docs
  - scripts
tags:
  - docs-drift
  - gate
  - false-green
  - TODO-285
  - batch-a4
---

# 闸门清单是**手抄**的 ⇒ ⇒ ⇒ 手抄就会漂 ⇒ ⇒ ⇒ **清单里的每条路径都得由守卫核对**

## 现象

`CLAUDE.md`（仓库级）「Per-Batch QA Gate」段的闸门清单里写：

- `pcs-backend/scripts/check_sast.py`
- `pcs-backend/scripts/scan_image_vulns.py --image <tag>`

而这两个文件**只在仓根 `scripts/`** ⇒ ⇒ ⇒ 照抄 ⇒ ⇒ ⇒
`can't open file '…/pcs-backend/scripts/check_sast.py'` ⇒ ⇒ ⇒

⚠️ **危险的地方不是报错，而是它「看起来跑了」**：脚本**根本没启动**
⇒ ⇒ ⇒ 什么都没查 ⇒ ⇒ ⇒ 终端上只留下一个「我跑过闸门」的记忆
⇒ ⇒ ⇒ ⇒ **假绿**。

## ⚠️ 根因：清单**不是从仓库里派生**的

| 派生方式 | 会不会漂 | 漂了谁会发现 |
|---|---|---|
| **手抄进文档**（本例）| ⚠️ **会** | **没有人** |
| **从仓库里读出来再核对**（本批处置）| ✅ 不会 | 守卫直接红 |

⇒ ⇒ ⇒ **只要清单是人写的，它就是一条随时会过期的事实**
⇒ ⇒ ⇒ ⇒ 而它过期时**不会报错**（脚本没启动 ≠ 脚本报错 ≠ 脚本报绿）
⇒ ⇒ ⇒ ⇒ 三种状态在「不看 stderr / 不看退出码」时**长得一模一样**。

⚠️ 还有第三种：**路径对、写法错**（`check_openapi_payload_coverage.py`）
⇒ ⇒ ⇒ 「文件存在」这个判据**不够**
⇒ ⇒ ⇒ ⇒ 但**存在性守卫管不了** ⇒ ⇒ ⇒ ⇒ ⇒ 已由**第二条守卫**（语义守卫）管住 —— 见批 A5。

## ✅ 处置

① **改文档**：两条路径改成**仓根** `scripts/check_sast.py` ·
`scripts/scan_image_vulns.py` ⇒ ⇒ ⇒ 并**就地标注**「⚠️ **仓根** `scripts/`」
⇒ ⇒ ⇒ ⇒ 标注不是装饰 ⇒ ⇒ ⇒ ⇒ 它告诉下一个照抄的人「这里有个坑」。

② **同族第三处一并改**：`check_openapi_payload_coverage.py` ⇒ ⇒ ⇒
改成 `cd pcs-backend && uv run python scripts/check_openapi_payload_coverage.py`
⇒ ⇒ ⇒ 并标注「**退出码是判据**（裸字段 > 基线 ⇒ exit 1）」。

⚠️ **批 A4 当时标注的是「退出码恒 0 ⇒ 逐条读输出」⇒ ⇒ ⇒ 那句话是错的**
⇒ ⇒ ⇒（该脚本**自引入起就有 `return 1`** ⇒ 退出码一直是判据）
⇒ ⇒ ⇒ ⇒ 已在批 A5 订正 ⇒ ⇒ ⇒ ⇒ 机制见 `gate-list-semantics-must-be-derived-from-source.md`。

③ ⚠️ **同源问题**（本条的核心）⇒ ⇒ ⇒ 新守卫
**`scripts/check_claude_md_gate_paths.py`**（**仓根**）：

- **清单本身是唯一真相源** ⇒ ⇒ ⇒ 守卫**从 `CLAUDE.md` 里把路径抽出来**
  （**不另维护一份清单** ⇒ ⇒ ⇒ 否则就是「两份真相源」⇒ ⇒ ⇒ 新的漂移源）；
- 每条路径**必须解析到真实文件** ⇒ ⇒ ⇒ 两种口径都认
  （**仓根相对** `scripts/x.py` · **后端相对** `cd pcs-backend && bash scripts/x.py`）
  ⇒ ⇒ ⇒ 因为同一份文档里两套口径混着用；
- ⚠️ **抽到 0 条 ⇒ 判失败** ⇒ ⇒ ⇒ **空跑 = 假绿**
  ⇒ ⇒ ⇒ （守卫自己也不能「没抽到 ⇒ 那就当通过」）；
- 挂进 `scripts/check_docs_complete.sh` 第 **⑦** 段
  ⇒ ⇒ ⇒ ⇒ 否则它只是「一段没人跑的代码」。

④ **守卫 11 例**（`pcs-backend/tests/scripts/test_check_claude_md_gate_paths.py`）
⇒ ⇒ ⇒ 含**假仓库树**用例（布局**刻意复刻真实 bug 的形状**：
`check_sast.py` 只在仓根 ⇒ ⇒ ⇒ 于是「写 `pcs-backend/scripts/check_sast.py`」就是错的写法）。

## ⚠️ 变异自证（**两处 + 一处运行时插件**）

- 把「必须解析到真实文件」改松 ⇒ ⇒ ⇒ 假路径用例**打红**；
- 把「空跑判失败」改松 ⇒ ⇒ ⇒ 空文档用例**打红**；
- ⚠️ **运行时插件**（进程内改 `Path.read_text` ⇒ 往**真** `CLAUDE.md` 注入错路径）
  ⇒ ⇒ ⇒ **2 例实测打红** ⇒ ⇒ ⇒ ⇒ 仓库**零改动**。

## ⚠️ 一条更一般的判据

> **凡是「从人手里抄进文档的命令清单」，每一条都得有一条机器守卫核对它。**
> ⇒ ⇒ ⇒ 否则「清单过期」这件事**永远不会有人发现**
> ⇒ ⇒ ⇒ ⇒ 因为**过期的命令不会自己喊疼**。

⚠️ **但别夸大守卫的覆盖面**：

> **「文件存在」≠「写法对」** ⇒ ⇒ ⇒ 「在哪个目录跑 / 退出码能不能信」**存在性守卫管不了**
> ⇒ ⇒ ⇒ ⇒ 那属于**清单语义** ⇒ ⇒ ⇒ ⇒ **批 A5 已补第二条守卫**（从**脚本源码**派生）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 但语义守卫也有边界（免责措辞是**手写短语表** ⇒ 换个说法可能漏）
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 仍要靠**就地标注** + 批末**逐条跑 + 逐条列名**
> ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ （QA 报告里「逐条列名」这条规矩就是为它准备的 —— 见 `TODO-222` 的教训）。

**解法文档**：本文件 ·
**关联**：`TODO-285` · `bug-2355` · `bug-2363` · 批 A4 / 批 A5
