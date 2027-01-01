"""TODO-129 后半 —— **审计候选的逐条判定表**（`role_only` / `none` 两态）。

## 这份表是什么

`scripts/audit_list_endpoints.py` 把每个端点分成四态：

| 态 | 含义 |
|---|---|
| `authz` | 端点体里**直接**看得见项目归属守卫 |
| `role_only` | 只看得见**角色闸 / 只认证** ⇒ **没有**看得见的项目归属守卫 |
| `type_only` | 只看得见**类型闸** |
| `none` | 什么守卫都看不见 |

⇒ ⇒ ⇒ 后两态（`role_only` / `none`）= **候选**：工具认为「这里没有项目守卫」。

⚠️ **候选缺口 ≠ 真缺口**（审计工具 docstring 明写）⇒ ⇒ ⇒ 守卫可能**藏在
service 层 / 类方法里 / SQL 可见性子句里** ⇒ ⇒ ⇒ 工具看不见。

⇒ ⇒ ⇒ 这份表把**每个候选**逐个判成**五档**之一：

| 码 | 含义 | 处置 |
|---|---|---|
| `NO_GUARD_NEEDED` | ① 端点**不涉及项目数据**（全局库 / 纯计算 / 公开 / 用户作用域）⇒ ⇒ ⇒ **不需要**项目守卫 | 无需动作 |
| `GUARD_IN_SERVICE` | ② **有守卫**，但工具**看不见**（service 层谓词 / 类方法 / SQL 可见性子句）⇒ ⇒ ⇒ **假阴性** | 记为工具盲区 · 端点仍需有牙 |
| `REAL_GAP` | ③ **既没有守卫，也确实需要** ⇒ ⇒ ⇒ **真缺口** | 另开 TODO 修 |
| `FILTERED_LIST` | ④ 列表端点**按项目过滤**（不是 404 守卫）⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒不成立** | 按过滤写断言 |
| `DELIBERATE_RELAXED` | ⑤ **刻意放宽**的读面（产品裁决：登录即可读项目级数据）⇒ ⇒ ⇒ 不是缺口 | 不动 · 但别「顺手收紧」 |
| `RESOLVED` | ⑥ **已修完**（判成 ③ 真缺口之后 ⇒ 本批**补上了守卫** ⇒ ⇒ ⇒ 它**不再是候选**）⇒ ⇒ ⇒ 留在表里是為了**留痕** | 已修（批 S2h）· 但**守卫被删掉 ⇒ 立刻红** |

## ⚠️ `RESOLVED` 为什么需要（批 S2h）

修完 ③ 真缺口 ⇒ ⇒ ⇒ 端点从 `role_only` 变成 `authz`
⇒ ⇒ ⇒ **不再是候选** ⇒ ⇒ ⇒ 若把它从表里**删掉**
⇒ ⇒ ⇒ 「判定表」会**越来越小** ⇒ ⇒ ⇒ 看着像「判定范围缩小了」。

⇒ ⇒ ⇒ 所以加一档 `RESOLVED` ⇒ ⇒ ⇒ **表只增不减**
⇒ ⇒ ⇒ 而且 `audit_guard_candidates.py` 会把
「**判成 `RESOLVED` 却还在候选里**」当作**回归**（守卫被删了）⇒ ⇒ ⇒ 报红。

## 键的形状

**`"{METHOD} {path}"`**（path = 审计工具 `enumerate_endpoints()` 给的
`full_path`，**不含** `/api/v1` 前缀）。

⇒ ⇒ ⇒ 与工具输出**逐条相等**才算同步 ⇒ ⇒ ⇒ 由
`scripts/audit_guard_candidates.py` 核对（退出码 ≠ 0 = 不同步）
⇒ ⇒ ⇒ 由 `tests/scripts/test_audit_guard_candidates.py` 棘轮住。

## ⚠️ 这份表**不是**「豁免清单」

它**不**让任何端点免于守卫断言 ⇒ ⇒ ⇒ ② 的端点**仍然要有牙**
（批 S2g 已给它们补了 `strict_client` 断言）⇒ ⇒ ⇒ 本表只回答
「这个端点到底需不需要项目守卫」。
"""

from __future__ import annotations

#: ① 不涉及项目数据 ⇒ 不需要项目守卫。
NO_GUARD_NEEDED = "NO_GUARD_NEEDED"
#: ② 有守卫但工具看不见（service 层 / 类方法 / SQL 子句）。
GUARD_IN_SERVICE = "GUARD_IN_SERVICE"
#: ③ 真缺口（没有守卫 + 确实需要）。
REAL_GAP = "REAL_GAP"
#: ④ 按项目过滤的列表端点（不是 404 守卫）。
FILTERED_LIST = "FILTERED_LIST"
#: ⑤ 刻意的放宽读面（产品裁决）。
DELIBERATE_RELAXED = "DELIBERATE_RELAXED"
#: ⑥ 已修完（批 S2h）—— 曾是真缺口 ⇒ 现已补守卫 ⇒ 不再是候选。
RESOLVED = "RESOLVED"

#: 全部合法判定码。
VERDICT_CODES: tuple[str, ...] = (
    NO_GUARD_NEEDED,
    GUARD_IN_SERVICE,
    REAL_GAP,
    FILTERED_LIST,
    DELIBERATE_RELAXED,
    RESOLVED,
)

#: 判定码 ⇒ 中文短名（给脚本输出看）。
VERDICT_LABELS: dict[str, str] = {
    NO_GUARD_NEEDED: "不需要项目守卫",
    GUARD_IN_SERVICE: "有守卫·工具看不见",
    REAL_GAP: "真缺口",
    FILTERED_LIST: "按项目过滤",
    DELIBERATE_RELAXED: "刻意放宽",
    RESOLVED: "已修完",
}

# ⚠️⚠️ **下面这张表是「逐条判定」的交付物** —— 每一条都带**为什么**。
# ⚠️⚠️ **不许**用「按模块打包」的写法 ⇒ ⇒ ⇒ 判定是**逐个端点**的。
VERDICTS: dict[str, tuple[str, str]] = {
    # ---- admin_users（4）· 全局用户表 ------------------------------------
    "GET /admin/users": (
        NO_GUARD_NEEDED,
        "`users` 表**无** `project_id` ⇒ 全局账号管理 · SYSTEM_ADMIN 角色闸足够",
    ),
    "PUT /admin/users/{user_id}/disable": (
        NO_GUARD_NEEDED,
        "同上 · 停用的是**全局**账号",
    ),
    "POST /admin/users/sync": (
        NO_GUARD_NEEDED,
        "同上 · 从 LDAP 同步**全局**账号",
    ),
    "PUT /admin/users/{user_id}/roles": (
        NO_GUARD_NEEDED,
        "同上 · 改的是**全局**角色（`users.roles` 列）⇒ 批 A1 新增 · "
        "SYSTEM_ADMIN 角色闸足够（`require_roles(actor, *_ADMIN_ROLES)`）",
    ),
    # ---- audit（2）· 全局审计表 ------------------------------------------
    "GET /audit-logs": (
        NO_GUARD_NEEDED,
        "`audit_logs` 表**无** `project_id` ⇒ 审计是**全局**面",
    ),
    "GET /config-audit": (
        NO_GUARD_NEEDED,
        "同上 · 配置审计",
    ),
    # ---- auth（4）· 认证入口 --------------------------------------------
    "POST /auth/login": (
        NO_GUARD_NEEDED,
        "**公开端点**（认证入口本身）",
    ),
    "GET /auth/me": (
        NO_GUARD_NEEDED,
        "**用户作用域**（查自己）",
    ),
    "POST /auth/refresh": (
        NO_GUARD_NEEDED,
        "令牌作用域 · 不碰项目数据",
    ),
    "POST /auth/logout": (
        NO_GUARD_NEEDED,
        "令牌作用域 · 不碰项目数据",
    ),
    # ---- common（5）· 物性库 / 纯计算 ------------------------------------
    "GET /common/materials/search": (
        NO_GUARD_NEEDED,
        "物性库检索 · **不碰项目表**",
    ),
    "GET /common/materials/{cas}": (
        NO_GUARD_NEEDED,
        "物性库单查 · **不碰项目表**",
    ),
    "GET /common/allowable-stress": (
        NO_GUARD_NEEDED,
        "纯查表（许用应力）· **不碰项目表**",
    ),
    "GET /common/safety": (
        NO_GUARD_NEEDED,
        "纯查表（安全系数）· **不碰项目表**",
    ),
    "POST /common/heating-value/calculate": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    # ---- config（12）· 全局配置库 ----------------------------------------
    "GET /config/assets": (
        NO_GUARD_NEEDED,
        "`config_assets` **无** `project_id` ⇒ 全局配置资产库",
    ),
    "POST /config/assets": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "POST /config/assets/{asset_id}/versions": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写（版本）",
    ),
    "POST /config/assets/{asset_id}/fork": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写（派生）",
    ),
    "POST /config/assets/{asset_id}/submit": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /config/assets/{asset_id}/approve": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /config/assets/{asset_id}/publish": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /config/assets/{asset_id}/obsolete": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "GET /config/assets/status-report": (
        NO_GUARD_NEEDED,
        "同上 · 全局库统计",
    ),
    "GET /config/assets/status-report/export": (
        NO_GUARD_NEEDED,
        "同上 · 全局库导出",
    ),
    "GET /config/assets/{asset_id}/diff": (
        NO_GUARD_NEEDED,
        "同上 · 全局库版本比对",
    ),
    "GET /config/assets/{asset_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局配置资产详情",
    ),
    "POST /config/assets/{asset_id}/reject": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机（驳回）",
    ),
    "GET /config/templates": (
        NO_GUARD_NEEDED,
        "全局模板文件列表 · `template_files` 无 `project_id`",
    ),
    "POST /config/templates/upload": (
        NO_GUARD_NEEDED,
        "同上 · 全局模板上传",
    ),
    "GET /config/toe-conversion": (
        NO_GUARD_NEEDED,
        "纯换算表 · **不碰项目表**",
    ),
    # ---- cool_tower（2）· 纯计算 ------------------------------------------
    "POST /cool-tower/fan-power": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /cool-tower/water-balance": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    # ---- deliverables（1）· 用户作用域 ----------------------------------
    "GET /todos": (
        NO_GUARD_NEEDED,
        "**用户作用域**（待办挂在 `user_id` 上）",
    ),
    # ---- equip_lib（2）· 设备库 ------------------------------------------
    "GET /equip-lib/search": (
        NO_GUARD_NEEDED,
        "设备库 = **全局** `config_assets`（CATEGORY_6 · PUBLISHED）",
    ),
    "POST /equip-lib/settle": (
        RESOLVED,
        "曾是真缺口（读**别的项目**的 `equipment_list` · `_resolve_type_code` 里"
        "`session.get` 无归属校验 ⇒ ⇒ ⇒ 跨项目读）"
        "⇒ ⇒ ⇒ **批 S2h 已修**：端点补 `_guard_source_equipment`"
        "（源设备的项目归属 + 两种「拿不到」**逐字同形**）",
    ),
    # ---- health（2）· 公开探针 ------------------------------------------
    "GET /health": (
        NO_GUARD_NEEDED,
        "**公开**健康探针",
    ),
    "GET /health/ai": (
        NO_GUARD_NEEDED,
        "**公开**健康探针（AI 子探针）",
    ),
    # ---- imports（1）· ⚠️ 真缺口 ----------------------------------------
    "GET /projects/{project_id}/imports/excel/template": (
        RESOLVED,
        "曾是真缺口（只 `_load_project` ⇒ 404 ⇒ **存在性预言机** · 无归属校验）"
        "⇒ ⇒ ⇒ **批 S2h 已修**：补 `check_project_access_or_404`"
        "（与同 router 的 `proii/preview` 等同口径）",
    ),
    # ---- locks（3）· ⚠️ 曾是真缺口 · **批 S2i 已修** --------------------
    "POST /locks/{record_type}/{record_id}/acquire": (
        RESOLVED,
        "曾只校验**记录类型**可编辑 · **不查**记录归属的项目 ⇒ ⇒ ⇒ 能锁**别人**的记录"
        "⇒ ⇒ ⇒ **批 S2i 已修**（用户裁决「甲」）：补 `_guard_record_ownership`"
        "（碰 Redis **之前**查库判归属 ⇒ 无权 ⇒ 404 且与「不存在」**逐字同形**）"
        "⇒ ⇒ ⇒ 连带 **ADR-0048 §① 已修订**",
    ),
    "POST /locks/{record_type}/{record_id}/renew": (
        RESOLVED,
        "同上 · 续锁无归属校验 ⇒ ⇒ ⇒ **批 S2i 已修**（同款守卫）",
    ),
    "POST /locks/{record_type}/{record_id}/release": (
        RESOLVED,
        "同上 · 释放**别人**的锁 ⇒ ⇒ ⇒ **批 S2i 已修**（同款守卫）",
    ),
    # ---- meta（6）· 元数据字典 -------------------------------------------
    "GET /meta/enums": (
        NO_GUARD_NEEDED,
        "**全局**枚举字典",
    ),
    "GET /meta/permissions": (
        NO_GUARD_NEEDED,
        "**全局**权限字典",
    ),
    "GET /meta/permissions.csv": (
        NO_GUARD_NEEDED,
        "同上 · CSV 导出",
    ),
    "GET /meta/error-codes": (
        NO_GUARD_NEEDED,
        "**全局**错误码字典",
    ),
    "GET /meta/state-machine": (
        NO_GUARD_NEEDED,
        "**全局**状态机字典",
    ),
    "GET /meta/ui-schema/{resource}": (
        NO_GUARD_NEEDED,
        "**全局** UI schema 字典",
    ),
    # ---- metrics / mock_auth / status ------------------------------------
    "GET /metrics": (
        NO_GUARD_NEEDED,
        "Prometheus 抓取端点（**公开**）",
    ),
    "POST /auth/mock-login": (
        NO_GUARD_NEEDED,
        "**dev-only** 模拟登录（ADR-0046 §③b）",
    ),
    "GET /status": (
        NO_GUARD_NEEDED,
        "**公开**依赖探针",
    ),
    # ---- notifications（2）· 收件人作用域 --------------------------------
    "GET /notifications": (
        NO_GUARD_NEEDED,
        "**收件人作用域**（鉴权身份 = `recipient_id` 本身 · 模块 docstring 明写）",
    ),
    "PUT /notifications/{notification_id}/read": (
        NO_GUARD_NEEDED,
        "同上 · 只能改自己的通知",
    ),
    # ---- pipe_classes（11）· 全局库 --------------------------------------
    "GET /pipe-classes": (
        NO_GUARD_NEEDED,
        "`pipe_classes` **无** `project_id` ⇒ 全局管道等级库",
    ),
    "POST /pipe-classes": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "GET /pipe-classes/import-template": (
        NO_GUARD_NEEDED,
        "同上 · 导入模板",
    ),
    "POST /pipe-classes/import": (
        NO_GUARD_NEEDED,
        "同上 · 全局库导入",
    ),
    "GET /pipe-classes/{class_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库读",
    ),
    "PUT /pipe-classes/{class_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "DELETE /pipe-classes/{class_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库删",
    ),
    "POST /pipe-classes/{class_id}/submit": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /pipe-classes/{class_id}/approve": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /pipe-classes/{class_id}/publish": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /pipe-classes/{class_id}/obsolete": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    # ---- pipe_codes（9）· 全局库 -----------------------------------------
    "GET /pipe-code-templates": (
        NO_GUARD_NEEDED,
        "`pipe_code_templates` **无** `project_id` ⇒ 全局管号模板库",
    ),
    "POST /pipe-code-templates": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "POST /pipe-code-templates/import": (
        NO_GUARD_NEEDED,
        "同上 · 全局库导入（生成公司级 DRAFT 模板）",
    ),
    "GET /pipe-code-templates/import-template": (
        NO_GUARD_NEEDED,
        "同上 · 全局库标准模板下载（无项目归属）",
    ),
    "GET /pipe-code-templates/{template_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库读",
    ),
    "PUT /pipe-code-templates/{template_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "DELETE /pipe-code-templates/{template_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库删",
    ),
    "POST /pipe-code-templates/{template_id}/submit": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /pipe-code-templates/{template_id}/approve": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /pipe-code-templates/{template_id}/publish": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /pipe-code-templates/{template_id}/obsolete": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    # ---- equipment_codes（11）· 全局库 ------------------------------------
    "GET /equipment-code-templates": (
        NO_GUARD_NEEDED,
        "`equipment_code_templates` **无** `project_id` ⇒ 全局设备编号模板库",
    ),
    "POST /equipment-code-templates": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "POST /equipment-code-templates/import": (
        NO_GUARD_NEEDED,
        "同上 · 全局库导入（生成公司级 DRAFT 模板）",
    ),
    "GET /equipment-code-templates/import-template": (
        NO_GUARD_NEEDED,
        "同上 · 全局库标准模板下载（无项目归属）",
    ),
    "GET /equipment-code-templates/{template_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库读",
    ),
    "PUT /equipment-code-templates/{template_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "DELETE /equipment-code-templates/{template_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库删",
    ),
    "POST /equipment-code-templates/{template_id}/submit": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /equipment-code-templates/{template_id}/approve": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /equipment-code-templates/{template_id}/publish": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /equipment-code-templates/{template_id}/obsolete": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    # ---- project_templates / projects ------------------------------------
    "GET /project-templates": (
        NO_GUARD_NEEDED,
        "**全局**项目模板",
    ),
    # ⚠️ **治理列表**（裁决实施批 F · Task 0）—— 与 `GET /project-templates`
    #   同一族（全局模板库）⇒ ⇒ ⇒ 判定口径**完全一致**。
    "GET /admin/project-templates": (
        NO_GUARD_NEEDED,
        "**全局**项目模板治理列表 · SYSTEM_ADMIN 一人全权（E3）⇒ **无项目维度**",
    ),
    # ⚠️ **模板治理面**（裁决实施批 E · Task 2 · E2/E3）—— 同一族
    #   ⇒ ⇒ ⇒ 判定口径与 `GET /project-templates` **完全一致**。
    "POST /project-templates": (
        NO_GUARD_NEEDED,
        "**全局**项目模板 · SYSTEM_ADMIN 一人全权（E3）⇒ **无项目维度**",
    ),
    "POST /project-templates/{template_id}/submit": (
        NO_GUARD_NEEDED,
        "同上 · 全局模板治理（E3）",
    ),
    "POST /project-templates/{template_id}/approve": (
        NO_GUARD_NEEDED,
        "同上 · 全局模板治理（E3）",
    ),
    "POST /project-templates/{template_id}/publish": (
        NO_GUARD_NEEDED,
        "同上 · 全局模板治理（E3）",
    ),
    "POST /project-templates/{template_id}/obsolete": (
        NO_GUARD_NEEDED,
        "同上 · 全局模板治理（E3）",
    ),
    "POST /projects": (
        NO_GUARD_NEEDED,
        "**创建者作用域**（创建即自动授权创建者 · ADR-0046）",
    ),
    # ---- psv / psychro / thermosiphon / vessel（16）· 纯计算 -------------
    "POST /psv/as1210-as1797/calculate": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**（WS-CA-PR-025 火灾/管破裂/控制阀失效）",
    ),
    "POST /psv/calculate": (
        RESOLVED,
        "拆分 calculate/results 时补上源流项目访问守卫"
        "（原仅角色闸，审计工具判 role_only）",
    ),
    "POST /psychro/humidity-ratio": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/dew-point": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/wet-bulb": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/enthalpy": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/specific-volume": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/cooling-coil": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/glycol-dehydration/calculate": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /psychro/hydrate-inhibition/inverse/calculate": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**（WS-CA-PR-020 反算）",
    ),
    "POST /psychro/natural-gas-water-content/calculate": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**（WS-CA-PR-019 Behr/Kazim）",
    ),
    "POST /pump/sizing-summary": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**（WS-CA-PR-015 泵选型汇总）",
    ),
    "POST /thermosiphon/calculate": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    "POST /vessel/calculate": (
        RESOLVED,
        "拆分 calculate/results 时补上源流项目访问守卫"
        "（原仅角色闸，审计工具判 role_only）",
    ),
    "POST /vessel/vertical-two-phase-separator/sizing": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**（WS-CA-PR-008 立式两相分离器）",
    ),
    # ---- report（6）------------------------------------------------------
    "GET /report/verify/{report_file_id}": (
        NO_GUARD_NEEDED,
        "**签名 URL** 校验（`_check_sig` + `_file_intact`）· 不按项目归属",
    ),
    "GET /report/styles": (
        FILTERED_LIST,
        "列表端点 · 按**调用者的授权项目集合**过滤（`authorized_project_ids`）"
        "⇒ ⇒ ⇒ 「无权」的形状是「**看不见**」⇒ ⇒ ⇒ 不是 404 守卫"
        "⇒ ⇒ ⇒ 批 S2m **收紧**了它（原先「登录即可读别人的项目样式」= IDOR）",
    ),
    "GET /report/styles/{style_id}": (
        RESOLVED,
        "批 S2m **收紧**：改调 `check_project_access_or_404`"
        "⇒ ⇒ ⇒ 项目级无权 ⇒ 404（与「不存在」逐字同形）"
        "⇒ ⇒ ⇒ 工具现在看得见 ⇒ 不再是候选",
    ),
    "POST /report/styles": (
        RESOLVED,
        "批 S2m：审计工具修好「**类方法里的守卫**」盲区 ⇒ ⇒ ⇒ "
        "`StyleService._authorize` ⇒ `check_user_project_access` 现在看得见"
        "⇒ ⇒ ⇒ 不再是候选",
    ),
    "POST /report/styles/{style_id}/revise": (
        RESOLVED,
        "同上 · `StyleService._authorize`（批 S2m 工具修好盲区 ⇒ 看得见了）",
    ),
    "POST /report/styles/{style_id}/activate": (
        RESOLVED,
        "同上 · `StyleService._authorize`（批 S2m 工具修好盲区 ⇒ 看得见了）",
    ),
    # ---- report_builder（6）----------------------------------------------
    "GET /report-builder/datasources": (
        NO_GUARD_NEEDED,
        "**静态**数据源字典",
    ),
    "GET /report-builder/definitions": (
        FILTERED_LIST,
        "按项目 + 角色**过滤**（`visible_clause`）⇒ ⇒ ⇒ 不是 404 守卫",
    ),
    "GET /report-builder/definitions/pending-review": (
        FILTERED_LIST,
        "同上 · 待审队列按项目过滤",
    ),
    "GET /report-builder/definitions/{def_id}": (
        GUARD_IN_SERVICE,
        "可见性在 **SQL 子句**里（`visible_clause`）⇒ ⇒ ⇒ 静态分析看不见",
    ),
    "POST /report-builder/definitions/{def_id}/obsolete": (
        GUARD_IN_SERVICE,
        "同上 · `DefinitionService.get` ⇒ `visible_clause`",
    ),
    "GET /report-builder/executions/{task_id}": (
        GUARD_IN_SERVICE,
        "同上 · `DefinitionService.get` ⇒ `visible_clause`",
    ),
    # ---- restriction（2）-------------------------------------------------
    "POST /restriction/calculate": (
        RESOLVED,
        "曾是真缺口（**整条端点没有身份** · 无 `current_actor` · 无角色闸 ⇒ 匿名写）"
        "⇒ ⇒ ⇒ **批 S2h 已修**：补角色闸（DESIGNER / PROCESS_CONTROLLER）"
        "+ 项目守卫（`req.project_id` · 404 同形）",
    ),
    "POST /restriction/drain-orifice/size": (
        NO_GUARD_NEEDED,
        "纯计算 · **不落库**",
    ),
    # ---- signature_matrices（4）· 全局库 ---------------------------------
    "GET /signature-matrices": (
        NO_GUARD_NEEDED,
        "`signature_matrices` **无** `project_id` ⇒ 全局矩阵库",
    ),
    "POST /signature-matrices": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "GET /signature-matrices/{matrix_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库读",
    ),
    "PUT /signature-matrices/{matrix_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    # ---- sim_imports_query（1）· ⚠️ 真缺口 -------------------------------
    "GET /imports/expired": (
        FILTERED_LIST,
        "曾是真缺口（**无项目过滤** ⇒ 跨项目读 · 返回 `source_file_name` / `created_by`）"
        "⇒ ⇒ ⇒ **批 S2h 已修**：改按 `authorized_project_ids` **过滤**"
        "⇒ ⇒ ⇒ 「无权 ⇒ 404」在它身上**恒不成立**（列表端点 · 越权项**不出现**）",
    ),
    # ---- stream_symbols（9）· 全局库 ------------------------------------
    "GET /stream-symbols": (
        NO_GUARD_NEEDED,
        "`stream_symbols` **无** `project_id` ⇒ 全局符号库",
    ),
    "POST /stream-symbols": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "GET /stream-symbols/{symbol_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库读",
    ),
    "PUT /stream-symbols/{symbol_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库写",
    ),
    "DELETE /stream-symbols/{symbol_id}": (
        NO_GUARD_NEEDED,
        "同上 · 全局库删",
    ),
    "POST /stream-symbols/{symbol_id}/submit": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /stream-symbols/{symbol_id}/approve": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /stream-symbols/{symbol_id}/publish": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    "POST /stream-symbols/{symbol_id}/obsolete": (
        NO_GUARD_NEEDED,
        "同上 · 全局库状态机",
    ),
    # ---- system_settings（2）· 全局 ---------------------------------------
    "GET /system-settings": (
        NO_GUARD_NEEDED,
        "**全局**系统设置",
    ),
    "PUT /system-settings": (
        NO_GUARD_NEEDED,
        "同上 · 全局写",
    ),
    # ---- user_projects（4）· 授权表本身 ----------------------------------
    "POST /user-projects/grant": (
        NO_GUARD_NEEDED,
        "`user_projects` 就是**授权表本身** ⇒ ⇒ ⇒ 无「项目归属」可判",
    ),
    "POST /user-projects/revoke": (
        NO_GUARD_NEEDED,
        "同上",
    ),
    "GET /user-projects/me": (
        NO_GUARD_NEEDED,
        "**用户作用域**（列自己的授权）",
    ),
    "GET /user-projects/{user_id}": (
        NO_GUARD_NEEDED,
        "授权表的管理视图（SYSTEM_ADMIN）",
    ),
    # ---- petroleum 纯计算（3）· 不落库 --------------------------------
    "POST /petroleum/estimate": (
        NO_GUARD_NEEDED,
        "纯计算（馏分物性估算）· 不读不写项目数据",
    ),
    "POST /petroleum/vapor-pressure": (
        NO_GUARD_NEEDED,
        "纯计算（Lee-Kesler 蒸气压）· 不读不写项目数据",
    ),
    "POST /petroleum/pseudo-components/cut": (
        NO_GUARD_NEEDED,
        "纯计算（虚拟组分切割）· 不读不写项目数据",
    ),
    # ---- workspaces（2）-------------------------------------------------
    "GET /workspaces": (
        NO_GUARD_NEEDED,
        "**用户作用域**（自己的工作区 · SYSTEM_ADMIN 才看别人的）",
    ),
    "GET /workspaces/accessible": (
        NO_GUARD_NEEDED,
        "**用户作用域**（当前用户有权访问的工作区：自己的 + 被授权项目的 FORMAL）",
    ),
    # ---- 批 C · 浪涌参考表（1）· 静态数据 --------------------------------
    "GET /pipe-net/surge-pressure/reference": (
        NO_GUARD_NEEDED,
        "**静态参考表**（液体体积模量/密度/声速与管材参数区间）· 无项目数据",
    ),
}
