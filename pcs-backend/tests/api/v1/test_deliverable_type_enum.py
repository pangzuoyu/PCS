"""`GET /deliverables?deliverable_type=` 的**词表校验**（TODO-291 #7）。

## 为什么单独一个文件

`sign_status` 那侧**已经**是枚举参数（`tests/api/v1/test_deliverable_sign_step.py`
里 `TestDeliverableListSignStatusFilter` 钉着）⇒ ⇒ ⇒ **同一端点的另一个过滤
参数却是裸 `str`** ⇒ ⇒ ⇒ 非法值**穿过 API 层** ⇒ ⇒ ⇒ 落到 service 里
裸比字符串列 ⇒ ⇒ ⇒ 表现介于「静默空表」与「DB 查询报错」⇒ ⇒ ⇒ **未实测
⇒ ⇒ ⇒ 不确定** ⇒ ⇒ ⇒ 契约上不可依赖。

⚠️ **枚举校验在 FastAPI 层 ⇒ 发生在幂等探针之前** ⇒ ⇒ ⇒ 非法值改的是
**错误码**（422）⇒ ⇒ ⇒ **合法值的重复请求**仍返回
`DELIVERABLE_ALREADY_ISSUED`（该行为由
`tests/services/test_deliverable_reissue_state_gate.py` 与
`tests/services/test_deliverable_version_sequence_batch_i.py` 各自钉住
⇒ ⇒ ⇒ 本文件**不重复**钉它）。

## 三条断言

1. 非法值 ⇒ **422**（不是 200 空表 · 不是 500）；
2. 合法值 ⇒ **200**；
3. 合法值 ⇒ **真的在筛**（不是「带参数但没筛」）。
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deliverable import Deliverable, SignatureMatrix

pytestmark = pytest.mark.asyncio

_TYPE = "CHANGE_NOTICE"
_OTHER_TYPE = "CALCULATION_BOOK"


def _token(*, subject: str, role: str) -> dict[str, str]:
    from app.core.security import create_access_token

    return {"Authorization": f"Bearer {create_access_token(subject=subject, role=role)}"}


def _actor_id(subject: str) -> uuid.UUID:
    """`current_actor` 的 user_id 推导规则（uuid5(DNS, sub)）。"""
    return uuid.uuid5(uuid.NAMESPACE_DNS, subject)


async def _grant_project(db: AsyncSession, user_id: uuid.UUID, project_id: uuid.UUID) -> None:
    from app.models.project import UserProject

    db.add(UserProject(user_id=user_id, project_id=project_id, role_in_project="VIEWER"))
    await db.commit()


async def _matrix(db: AsyncSession) -> SignatureMatrix:
    row = SignatureMatrix(
        matrix_name="签署矩阵",
        module="*",
        doc_type="CALCULATION_BOOK",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
        steps_json=[],
        status="ACTIVE",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def _deliverable(
    db: AsyncSession, project_id: uuid.UUID, matrix_id: uuid.UUID, *, dtype: str
) -> Deliverable:
    row = Deliverable(
        matrix_id=matrix_id,
        project_id=project_id,
        deliverable_type=dtype,
        scope_type="PROJECT_ALL",
        scope_value=f"{dtype}-{uuid.uuid4().hex[:8]}",
        doc_no=f"DN-{dtype}-{uuid.uuid4().hex[:6]}",
        doc_no_mode="MANUAL",
        title=f"{dtype} 标题",
        current_rev="0",
        version_purpose="ISSUED_FOR_CONSTRUCTION",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


@pytest.fixture
async def seeded(strict_client, db_session: AsyncSession, project_id: uuid.UUID):
    """项目里放**一个** `CALCULATION_BOOK` 交付物（供「过滤真的生效」用）。"""
    matrix = await _matrix(db_session)
    await _deliverable(db_session, project_id, matrix.matrix_id, dtype=_OTHER_TYPE)
    await _grant_project(db_session, _actor_id("des"), project_id)
    return strict_client


class TestDeliverableTypeFilter:
    async def test_invalid_deliverable_type_is_422(self, seeded, project_id):
        """非法值 ⇒ 422（**不是** 200 空表 · **不是** 500）。"""
        resp = await seeded.get(
            f"/api/v1/deliverables?project_id={project_id}&deliverable_type=NOT_A_TYPE",
            headers=_token(subject="des", role="DESIGNER"),
        )
        assert resp.status_code == 422, resp.text

    async def test_valid_deliverable_type_is_accepted(self, seeded, project_id):
        """合法值 ⇒ 200（词表里的值逐字来自 `DeliverableType`）。"""
        resp = await seeded.get(
            f"/api/v1/deliverables?project_id={project_id}&deliverable_type={_TYPE}",
            headers=_token(subject="des", role="DESIGNER"),
        )
        assert resp.status_code == 200, resp.text

    async def test_filter_actually_filters(self, seeded, project_id):
        """⚠️ 正对照：带了参数**但没筛**是同义反复 ⇒ 必须真的筛。"""
        hit = await seeded.get(
            f"/api/v1/deliverables?project_id={project_id}&deliverable_type={_OTHER_TYPE}",
            headers=_token(subject="des", role="DESIGNER"),
        )
        miss = await seeded.get(
            f"/api/v1/deliverables?project_id={project_id}&deliverable_type={_TYPE}",
            headers=_token(subject="des", role="DESIGNER"),
        )
        assert hit.status_code == 200, hit.text
        assert miss.status_code == 200, miss.text
        assert hit.json()["total"] == 1, hit.text
        assert miss.json()["total"] == 0, (
            "deliverable_type=CHANGE_NOTICE 却把 CALCULATION_BOOK 列出来了 ⇒ 过滤没生效"
        )


class TestContractVocabulary:
    async def test_openapi_declares_deliverable_type_enum(self):
        """契约里 `deliverable_type` 必须带 `enum` ⇒ 客户端看得见有哪几个值。"""
        from app.core.enums import DeliverableType
        from app.main import app

        spec = app.openapi()
        params = spec["paths"]["/api/v1/deliverables"]["get"]["parameters"]
        node = next(p for p in params if p["name"] == "deliverable_type")
        schema = node["schema"]
        # ⚠️ `Optional[枚举]` ⇒ pydantic v2 包成 **`anyOf`[$ref, null]
        #    ⇒ ⇒ ⇒ 直接读 `schema["enum"]` 恒为空 ⇒ ⇒ ⇒ 词表检查**假绿**。
        if "anyOf" in schema:
            schema = next(
                s
                for s in schema["anyOf"]
                if "$ref" in s or s.get("type") != "null"
            )
        if "$ref" in schema:
            name = schema["$ref"].rsplit("/", 1)[-1]
            schema = spec["components"]["schemas"][name]
        values = set(schema.get("enum", []))
        assert values == {t.value for t in DeliverableType}, schema
