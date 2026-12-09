"""批 S2h —— **TODO-129 后半**：工具补盲后**新露出的** record-scoped 端点。

## ⚠️ 这批为什么存在

批 S2g 把审计工具的守卫识别补到「服务层 + 类方法」
⇒ ⇒ ⇒ 守卫端点 **186 → 212**
⇒ ⇒ ⇒ 批 S2h 又补了一条**服务层谓词**（`check_user_project_access`）
⇒ ⇒ ⇒ `equip_list` 的 2 个端点**从 `role_only` 变成 `authz`**
⇒ ⇒ ⇒ 它们**从来没有过任何守卫断言**（此前工具看不见 ⇒ 不在台账里）。

⇒ ⇒ ⇒ 本文件补的就是这 **2** 条。

## ⚠️ `DELETE` 那条为什么要**显式指定 SYSTEM_ADMIN**

矩阵的兜底角色里**故意没有** `SYSTEM_ADMIN`
（它会 **bypass** 那些「按角色判归属」的守卫 ⇒ ⇒ ⇒ 「无权 ⇒ 404」恒绿）。

⚠️ **但 `equip_list` 的守卫不是那种**：
它是 `UserProjectService.check_user_project_access` ⇒ ⇒ ⇒
**只查 `user_projects` 行** ⇒ ⇒ ⇒ `SYSTEM_ADMIN` **不会** bypass
（docstring 明写：「本函数仅做 UserProject 行检查」）。

⇒ ⇒ ⇒ 所以这里**必须**用 `SYSTEM_ADMIN` 过角色闸
（`DELETE` 的角色闸只允许它）⇒ ⇒ ⇒ 而断言**仍然有牙**
（没授权 ⇒ 一样 404 ⇒ ⇒ ⇒ 顺便证明「这守卫对 admin 也不放行」）。
"""

from __future__ import annotations

from typing import Any

from tests.guard_matrix_spec import S2Spec

__all__ = ["S2H_SPECS"]


def _equip_list_specs() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`equip_list` 族**（2 条）。

    ⚠️ **守卫码不可分辨**（`HTTP_404`）：守卫抛的是
    `HTTPException(404, "EquipmentList not found: …")`
    ⇒ ⇒ ⇒ 与「设备不存在」的 404 **逐字同形**
    ⇒ ⇒ ⇒ ⇒ ⇒ 码分不出 ⇒ ⇒ ⇒ ⇒ 只剩「**设备真的在**」这一条牙齿。

    ⚠️ **角色闸**：读面要 `DESIGNER/PROCESS_CONTROLLER/SYSTEM_ADMIN`
    （兜底角色里有 `DESIGNER` ⇒ 不用指定）
    ⇒ ⇒ ⇒ 写面（`DELETE`）**只**要 `SYSTEM_ADMIN` ⇒ ⇒ ⇒ 必须显式指定。

    ⚠️ **`DELETE` 的零写入断「行数」**：被拒却真删了行 ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 种子行**没了** ⇒ ⇒ ⇒ 快照 `refresh` 会抛 ⇒ ⇒ ⇒ 改断**行数**。

    ⚠️ **数的是「审计表」而不是 `EquipmentList`**（批 S2h 的取舍）：
    端点的写序是「**守卫** → 写 `equipment_deletion_audit` → 删 `EquipmentList`」
    ⇒ ⇒ ⇒ 审计行是**第一笔写** ⇒ ⇒ ⇒ 数它 ⇒ ⇒ ⇒ **任何**把守卫挪到写之后
    的改法**都会被抓到**（数 `EquipmentList` 的话，守卫夹在「审计」与「删行」
    之间就漏了）。
    """
    from app.models.equipment import EquipmentDeletionAudit, EquipmentList

    common: dict[str, Any] = {
        "model": EquipmentList,
        "pk_attr": "equipment_id",
        "fields": {
            "type_code": "P",
            "equipment_name": "S2H 泵",
            "tag_number": "S2H-P-001",
        },
        "guard_code": "HTTP_404",
    }
    return [
        S2Spec(
            method="GET",
            path="/equipment-list/{equipment_id}",
            param="equipment_id",
            positive_status=200,
            **common,
        ),
        S2Spec(
            method="DELETE",
            path="/equipment-list/{equipment_id}",
            param="equipment_id",
            # ⚠️ 角色闸**只**允许 SYSTEM_ADMIN ⇒ 必须显式指定
            # （兜底角色里没有它 ⇒ 探针会撞 403 ⇒ 断言失真）。
            roles=("SYSTEM_ADMIN",),
            positive_status=204,
            # ⚠️ 断**行数**（不是快照）—— 被拒却删了行 ⇒ 快照那条路会炸。
            zero_write="count",
            # ⚠️ 数**审计表**（第一笔写）⇒ ⇒ ⇒ 守卫挪到写之后**必被抓到**。
            zero_write_model=EquipmentDeletionAudit,
            **common,
        ),
    ]


def _equip_lib_settle_spec() -> list[S2Spec]:
    """⇒ ⇒ ⇒ **`POST /equip-lib/settle`**（1 条 · 批 S2h **修完真缺口**后新增）。

    ## ⚠️ 它为什么是 **record-scoped**（S2）而不是 S1

    它的请求体里**没有** `project_id` ⇒ ⇒ ⇒ 项目只能从**源设备**
    （`source_equipment_id` → `equipment_list.project_id`）反查
    ⇒ ⇒ ⇒ 「无权 ⇒ 404」必须靠**种子**才成立。

    ## ⚠️ 为什么 `param=""`

    路径里**没有**任何占位符（`/equip-lib/settle`）⇒ ⇒ ⇒ `param` 传空串
    ⇒ ⇒ ⇒ 框架的 `build_url` 里 `path.replace("{}", pk)` **不命中**
    ⇒ ⇒ ⇒ URL 保持原样。

    ## ⚠️ `body_from_pk` 为什么是 `source_equipment_id`

    端点的守卫判据**就是**这个字段（源设备的归属）⇒ ⇒ ⇒ 必须把它
    填成**种子那条**设备 ⇒ ⇒ ⇒ 否则守卫判据落在**空项目**上
    ⇒ ⇒ ⇒ 「无权 ⇒ 404」与「设备不存在 ⇒ 404」**分不开**。

    ## ⚠️ 零写入断 `ConfigAsset` 的**行数**

    端点被拒时**不许**留下设备库条目 ⇒ ⇒ ⇒ 快照看不见「新建行」
    ⇒ ⇒ ⇒ 断**行数**。
    """
    from app.models.config_domain import ConfigAsset
    from app.models.equipment import EquipmentList

    return [
        S2Spec(
            method="POST",
            path="/equip-lib/settle",
            param="",
            model=EquipmentList,
            pk_attr="equipment_id",
            fields={
                "type_code": "P",
                "equipment_name": "S2H 泵",
                "tag_number": "S2H-P-001",
            },
            body={
                "equipment_name": "S2H 泵",
                "equipment_type": "PUMP",
                "material": "SS316",
                "weight_kg": 120.0,
                "key_dimensions": {"DN": "80"},
                "original_tag": "S2H-P-001",
                "commissioning_date": "2026-01-01",
            },
            # ⚠️ 源设备 id = **种子那条** ⇒ ⇒ ⇒ 守卫判据落在真记录上。
            body_from_pk=("source_equipment_id",),
            body_from_seed={"source_project_id": "project_id"},
            positive_status=201,
            # ⚠️ 守卫 404 的文案 = `EquipmentList not found: …`（无业务码）
            # ⇒ ⇒ ⇒ 码分不出「设备不存在」与「无权」⇒ ⇒ ⇒ 只能断状态码。
            guard_code="HTTP_404",
            zero_write="count",
            zero_write_model=ConfigAsset,
        )
    ]


#: 批 S2h 的 **3** 条规格。
S2H_SPECS: list[S2Spec] = _equip_list_specs() + _equip_lib_settle_spec()
