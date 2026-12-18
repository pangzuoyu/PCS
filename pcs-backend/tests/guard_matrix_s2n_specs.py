"""批 S2n —— **`POST /equipment-list/{equipment_id}/restore`**（1 条）的 record-scoped 规格。

## 这批为什么存在

「完全清理」**批 2 · Task 8/9**（`TODO-301` ②）新增了**人工恢复**端点
⇒ ⇒ ⇒ 它的请求里**没有** `project_id` ⇒ ⇒ ⇒ 项目只能从**设备行**反查
⇒ ⇒ ⇒ 归 **S2**（record-scoped）⇒ ⇒ ⇒ 但**没有**造种子
⇒ ⇒ ⇒ S1 的「剩余台账」从 **1 条**变成 **2 条** ⇒ ⇒ ⇒ 批末闸门红。

⇒ ⇒ ⇒ 本文件给它造种子 ⇒ ⇒ ⇒ 「无权 ⇒ 404」这条断言**终于有牙**。

## ⚠️ 为什么守卫码不可分辨（`HTTP_404`）

守卫抛的是 `HTTPException(404, "EquipmentList not found: …")`
⇒ ⇒ ⇒ 与「设备不存在」的 404 **逐字同形** ⇒ ⇒ ⇒ 码与文案都分不出
⇒ ⇒ ⇒ ⇒ 牙齿**全靠 ORM 种子**（设备**真的在** ⇒ ⇒ ⇒ 404 只能来自守卫）。

## ⚠️ 正向对照是 **409**（不是 200）

种子行的 `sign_status` 用**默认的 `DRAFT`** ⇒ ⇒ ⇒ 而端点只接受
`OBSOLETE` ⇒ ⇒ ⇒ 有权 ⇒ ⇒ ⇒ **409** `EQUIP_LIST_RESTORE_NOT_OBSOLETE`
⇒ ⇒ ⇒ 409 **不是**守卫的 404 ⇒ ⇒ ⇒ 断言有牙（守卫放行了、业务才拒绝）。

## ⚠️ 角色闸用**兜底角色**（DESIGNER）就够

端点的角色闸是 `require_roles(user, "DESIGNER", "CHECKER", "SYSTEM_ADMIN")`
⇒ ⇒ ⇒ `ROLE_CANDIDATES[0]` = `DESIGNER` ⇒ ⇒ ⇒ **不必**显式指定。
"""

from __future__ import annotations

from typing import Any

from tests.guard_matrix_spec import S2Spec

__all__ = ["S2N_SPECS"]


def _restore_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`equip_list` 的恢复端点**（1 条）。"""
    from app.models.equipment import EquipmentList

    common: dict[str, Any] = {
        "model": EquipmentList,
        "pk_attr": "equipment_id",
        "fields": {
            "type_code": "P",
            "equipment_name": "S2N 泵",
            "tag_number": "S2N-P-001",
        },
        "guard_code": "HTTP_404",
        # ⚠️ 种子的 `sign_status` = **默认的 `DRAFT`** ⇒ ⇒ ⇒ 端点返回 409
        # ⇒ ⇒ ⇒ 「有权 ⇒ 非守卫 404」成立（守卫放行了、业务才拒绝）。
        "positive_status": 409,
    }
    return [
        S2Spec(
            method="POST",
            path="/equipment-list/{equipment_id}/restore",
            param="equipment_id",
            **common,
        ),
    ]


#: 批 S2n 的 **1** 条规格。
S2N_SPECS: list[S2Spec] = _restore_specs()
