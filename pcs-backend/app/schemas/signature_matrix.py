"""签署矩阵管理面的 schema（TODO-070 · P9A-DLV-011 T3）。

## 为什么要显式声明（P9A-DLV-010 零裸字段）

前端 type 由 openapi-typescript 从 OpenAPI 生成 ⇒ 响应模型里出现裸
`object` / `array` ⇒ 前端只能拿 `object` / `any[]` ⇒ 「前端 type 全部
from './api'」的纪律在第一天就废了。

⇒ 这里每个响应模型都**逐字段声明**，且测试钉住字段集合。

## `steps` 的形状

`SignatureMatrix.steps_json` 的形状 =
`[{"step_order","sign_role","required","can_self_check","can_skip"}]`
（模型注释逐字）。**写入时严格校验**（`SignatureMatrixService.validate_steps`）
⇒ 坏配置进不来 ⇒ 读路径不必再替脏数据兜底。
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

#: 矩阵状态 4 值（模型注释逐字：DRAFT/PENDING/ACTIVE/OBSOLETE）。
MatrixStatus = Literal["DRAFT", "PENDING", "ACTIVE", "OBSOLETE"]

#: 矩阵模块标识。`*` = 全部模块（模型注释逐字）。
MatrixModule = Literal[
    "*",
    "RECORD",
    "STREAM",
    "EQUIP",
    "CHANGE_NOTICE",
]


class MatrixStepInput(BaseModel):
    """矩阵的一步（写入形状）。"""

    step_order: int = Field(ge=1, description="步骤序号，1 起")
    sign_role: str = Field(
        min_length=1,
        max_length=30,
        description="该步要求的**全局角色**（与 token 的 role claim 比较）",
    )
    required: bool = Field(default=True, description="是否必签")
    can_self_check: bool = Field(
        default=True, description="提交人可否签自己这一步（false ⇒ 403）"
    )
    can_skip: bool = Field(default=False, description="可否跳过（false ⇒ 409）")


class MatrixStepResponse(MatrixStepInput):
    """矩阵的一步（读出形状；字段与写入形状同构）。"""


class SignatureMatrixRequest(BaseModel):
    """建/改矩阵模板的请求体。"""

    matrix_name: str = Field(min_length=1, max_length=200)
    module: MatrixModule = Field(description="模块；`*` = 全部模块")
    doc_type: str = Field(
        min_length=1,
        max_length=30,
        description="文件类型（非 '*'；签发链逐字匹配交付物类型）",
    )
    version_purpose: str = Field(
        min_length=1, max_length=40, description="版本目的（如 ISSUED_FOR_CHANGE）"
    )
    steps: list[MatrixStepInput] = Field(min_length=1, description="步骤定义（≥1 步）")
    status: MatrixStatus = Field(default="DRAFT")


class SignatureMatrixUpdateRequest(BaseModel):
    """改矩阵模板的请求体（**部分更新**：给了才改）。"""

    matrix_name: str | None = Field(default=None, min_length=1, max_length=200)
    module: MatrixModule | None = None
    doc_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=30,
        description="文件类型（非 '*'；签发链逐字匹配交付物类型）",
    )
    version_purpose: str | None = Field(default=None, min_length=1, max_length=40)
    steps: list[MatrixStepInput] | None = Field(default=None, min_length=1)
    status: MatrixStatus | None = None


class SignatureMatrixResponse(BaseModel):
    """矩阵模板（显式声明，零裸字段）。"""

    matrix_id: uuid.UUID
    matrix_name: str
    module: str
    doc_type: str
    version_purpose: str
    status: str
    steps: list[MatrixStepResponse]
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SignatureMatrixListResponse(BaseModel):
    """矩阵列表 + 总数。"""

    items: list[SignatureMatrixResponse]
    total: int


class MatrixBindingRequest(BaseModel):
    """把矩阵绑到项目 × 模块。"""

    module: str = Field(min_length=1, max_length=30)
    matrix_id: uuid.UUID


class MatrixBindingResponse(BaseModel):
    """绑定结果。"""

    project_id: uuid.UUID
    module: str
    matrix_id: uuid.UUID
    matrix_name: str = Field(description="绑的矩阵名（回显，便于前端确认）")


class MatrixUnbindResponse(BaseModel):
    """解绑结果。"""

    project_id: uuid.UUID
    module: str
    unbound: bool = Field(description="是否真删了一行（本来就没绑 ⇒ False）")


class ProjectMatrixBindingOut(BaseModel):
    """项目绑定的矩阵（**带归一化的步骤**）—— P9B-2 · T-1。

    ## 为什么步骤是**归一化**的

    前端要的是「第 1 步该谁签」⇒ 直接给 `steps_json` 原样 ⇒ 前端得自己
    再写一份解析逻辑（**第二份真相源**）⇒ 归一化在后端做一次
    （`SignatureMatrixService.parse_steps` 是**唯一**解析口）。

    ⇒ 形状与 `SignatureMatrixResponse.steps` **完全一致** ⇒ 前端
    `SignatureMatrixPage` 显示的与本端点返回的**同一套**。
    """

    module: str = Field(description="RECORD / STREAM / EQUIP / CHANGE_NOTICE / *")
    matrix_id: uuid.UUID
    matrix_name: str
    status: str = Field(description="矩阵状态（DRAFT/PENDING/ACTIVE/OBSOLETE）")
    steps: list[MatrixStepResponse]


# ----------------------------------------------------------------------
# 签发链（批 2 · Task 2b）：项目 × 交付物类型 × 目的
# ----------------------------------------------------------------------


class IssuanceMatrixBindingRequest(BaseModel):
    """把矩阵绑到「项目 × 交付物类型 × 目的」（**签发链**）。

    ⚠️ 与 `MatrixBindingRequest`（**批准链** · 项目 × 模块）**是两件事**：
    批准链那张表**一个字都没动**（记录送审 / 待办 / 批准人推导零风险）。
    """

    doc_type: str = Field(
        min_length=1,
        max_length=30,
        description="交付物类型（矩阵粒度的一半；如 CALCULATION_BOOK）",
    )
    version_purpose: str = Field(
        min_length=1,
        max_length=40,
        description="版本目的（矩阵粒度的另一半；如 ISSUED_FOR_DESIGN）",
    )
    matrix_id: uuid.UUID


class IssuanceMatrixBindingResponse(BaseModel):
    """绑定结果（**签发链**）。"""

    project_id: uuid.UUID
    doc_type: str
    version_purpose: str
    matrix_id: uuid.UUID
    matrix_name: str = Field(description="绑的矩阵名（回显，便于前端确认）")


class IssuanceMatrixUnbindResponse(BaseModel):
    """解绑结果（**签发链**）。"""

    project_id: uuid.UUID
    doc_type: str
    version_purpose: str
    unbound: bool = Field(description="是否真删了一行（本来就没绑 ⇒ False）")


class IssuanceMatrixBindingOut(BaseModel):
    """项目绑定的**签发链**矩阵（带归一化的步骤）。

    ⚠️ 形状与 `ProjectMatrixBindingOut` **刻意不同构**：签发链的键是
    **(交付物类型, 目的)** ⇒ ⇒ ⇒ 前端两个页面各看各的 ⇒ ⇒ ⇒ 不混。
    """

    doc_type: str
    version_purpose: str
    matrix_id: uuid.UUID
    matrix_name: str
    status: str = Field(description="矩阵状态（DRAFT/PENDING/ACTIVE/OBSOLETE）")
    steps: list[MatrixStepResponse]
