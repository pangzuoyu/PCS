---
module: pcs-frontend 设备台账（`EquipmentListPage`）↔ pcs-backend `EquipmentStatus`
date: 2026-12-12
problem_type: workflow_pattern
component: frontend
severity: high
symptoms:
  - "「按设备状态筛选」**永远返回空列表**（前端选 A/B/C/D · 后端词表是 N/E/D/M/F ⇒ **零交集**）"
  - "**不报错** ⇒ ⇒ ⇒ 静默空 ⇒ ⇒ ⇒ 比报错更难发现"
  - "**mock 模式下也筛不出** ⇒ ⇒ ⇒ 而 mock 的 seed 与选项表**同源错** ⇒ ⇒ ⇒ ⇒ **假绿**（功能「看起来能用」）"
  - "界面显示的是**短码**（`N` / `E`）⇒ ⇒ ⇒ 用户看不懂"
root_cause: vocabulary_duplicated_across_repositories
resolution_type: workflow_fix
framework_version: n/a
related_components:
  - frontend
  - backend
  - testing
tags:
  - vocabulary
  - single-source
  - cross-repo
  - guard
  - equipment-status
  - TODO-239
---

# 跨仓词表：**前端各写一份** ⇒ ⇒ ⇒ 筛选永远筛不出（且 mock **假绿**）

## 形状

「后端枚举值」在前端出现时，若**手抄一份**，就有两份真相。危险的不是抄错，
是**两套都自洽**（前端 A/B/C/D、后端 N/E/D/M/F ⇒ 各看各的都「对」）
⇒ ⇒ ⇒ **交集为空** ⇒ ⇒ ⇒ 任何筛选都返回空 ⇒ ⇒ ⇒ 且**不报错**。

⚠️ **mock 会把这个 bug 藏起来**：seed 用的是**同一套错值** ⇒ ⇒ ⇒ mock 模式下
「筛选器有值」看起来**能用** ⇒ ⇒ ⇒ ⇒ **假绿** ⇒ ⇒ ⇒ 只有接真后端才炸。

## 解法

① **词表落成一个 JSON**（`pcs-frontend/src/constants/equipmentStatus.json`）
   ⇒ ⇒ ⇒ 前端**不再手抄**；
② **真相源仍在后端**（`app/models/enums.py::EquipmentStatus`）⇒ ⇒ ⇒ 前端 JSON 是
   **导出物**，不是第二份真相；
③ **跨仓守卫**（`pcs-backend/tests/architecture/test_equipment_status_vocabulary.py`）
   ⇒ ⇒ ⇒ **后端**的测试逐条比对「前端 JSON 的键集合 == 后端枚举的值集合」
   ⇒ ⇒ ⇒ 漂移即红；
④ **界面显示中文标签**（短码只作 `value`）⇒ ⇒ ⇒ 未知码**回退显示原码**
   ⇒ ⇒ ⇒ 不吞信息。

## ⚠️ 守卫的**跳过条件**（本仓最容易写错的一处）

守卫读**另一个包**的文件 ⇒ 后端-only 的检出里那个文件不存在 ⇒ 会 skip。

⚠️ **skip 的条件只能是「那个包整个不在」** ⇒ ⇒ ⇒
**包在但文件不在 ⇒ 必须失败** ⇒ ⇒ ⇒ 否则守卫会在无人察觉的情况下消失
（正是它守的那份漂移从此没人抓）⇒ 照 `test_frontend_state_machine_seed.py` 的形状：
`pytestmark = skipif(not 前端包.is_dir())` + 文件缺失用 `assert path.is_file()`。

## 检测

前端用例（`pcs-frontend/tests/pages/equip/EquipmentListPage.test.tsx`）：

- 下拉选项 = **5 个中文标签 + 「全部状态」**；
- 表格「设备状态」列显示**中文标签**（不是短码）；
- 按状态筛选 ⇒ 请求带 `equipment_status: 'E'`。

⇒ ⇒ ⇒ **变异自证**：把选项退回 A/B/C/D ⇒ **2 例红** ⇒ ⇒ ⇒ 还原后绿。

## 教训

- 同一概念在**两个仓**里各写一份 ⇒ 比**同仓两层**更隐蔽（前端测试全绿）；
- **mock seed 与选项表同源** ⇒ 等于「自己证明自己」⇒ ⇒ ⇒ 守卫必须跨仓比对
  **真身**（后端枚举），不是比对前端的两份；
- 「由生成类型派生」这条正路被**裸 `string`** 挡住了（`EquipListResponse
  ['equipment_status']` 现在仍是裸 `string` ⇒ 要类型级派生就得契约枚举化）
  ⇒ ⇒ ⇒ 本批用「**单一 JSON + 跨仓守卫**」拿到**等价效力**（漂移仍被抓住）
  且**零契约变更** ⇒ ⇒ ⇒ ⇒ **后端词表校验（非法值 422）仍未做**（登记在 `TODO-239` ②
  ⇒ 与 `TODO-046`「其它表的裸串词表」同族 ⇒ ⇒ ⇒ 建议同批做）。

## 相关

- [[enum-vocabulary-must-have-one-source]] —— **同仓两层**的同族（解析层 vs 落库层）
- [[users-roles-column-does-not-drive-authorization]] —— 「名字像真相」的一族
