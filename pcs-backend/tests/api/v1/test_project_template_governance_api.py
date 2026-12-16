"""模板**治理面**端点测试（裁决实施批 E · TODO-206 · E2/E3）。

## 背景

此前模板**只能靠 seed 建**（`scripts/seed_project_templates.py` 写 PUBLISHED）
⇒ ⇒ ⇒ 没有「建 / 提交 / 审批 / 发布 / 下架」的运营流程 ⇒ ⇒ ⇒
模板的**状态**是一套自己的 3 值词表 ⇒ ⇒ ⇒ 与 `config_assets.status` 分叉。

⇒ 本批把模板挂进配置治理层（E1 单一真相源 = `ConfigAsset.status`）
⇒ ⇒ ⇒ 端点全部 **SYSTEM_ADMIN**（E3：一人全权 · 一次一转移）。

## 断言口径

- **建出来是 DRAFT**（不是 PUBLISHED）—— 模板**不能**一步到位成 PUBLISHED；
- **四个转移端点各自 403**（角色不够）⇒ ⇒ ⇒ 闸门真的在；
- **非法转移 ⇒ 409 `TEMPLATE_BAD_TRANSITION`**（不是 500）；
- **模板没有资产 ⇒ 409 `TEMPLATE_NO_ASSET`**。
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.config_domain import ConfigAsset, ConfigVersion, ProjectTemplate

pytestmark = pytest.mark.asyncio

#: 一份**最小**的模板配置（`ProjectTemplateConfig` 的 7 段都可以是 None）。
_MINIMAL_CONFIG: dict = {"version_sequence": {"skip_alpha_versions": False}}


def _headers(role: str = "SYSTEM_ADMIN") -> dict[str, str]:
    token = create_access_token(subject=f"tpl-op-{role.lower()}", role=role)
    return {"Authorization": f"Bearer {token}"}


def _body(name: str = "治理用例模板") -> dict:
    return {"name": name, "industry": "CHEMICAL", "default_config": _MINIMAL_CONFIG}


async def _create(strict_client, headers: dict) -> dict:
    r = await strict_client.post("/api/v1/project-templates", headers=headers, json=_body())
    assert r.status_code == 201, r.text
    return r.json()


class TestCreate:
    async def test_creates_draft_template_with_its_config_asset(
        self, strict_client, db_session: AsyncSession
    ):
        """建模板 ⇒ **DRAFT** + 一个 **CATEGORY_1 / PROJECT_TEMPLATE** 资产 + v1 版本。"""
        payload = await _create(strict_client, _headers())

        assert payload["status"] == "DRAFT"
        tpl = (
            await db_session.execute(
                select(ProjectTemplate).where(
                    ProjectTemplate.template_id == uuid.UUID(payload["template_id"])
                )
            )
        ).scalar_one()
        assert tpl.asset_id is not None
        asset = await db_session.get(ConfigAsset, tpl.asset_id)
        assert asset is not None
        assert asset.category == "CATEGORY_1"
        assert asset.asset_subtype == "PROJECT_TEMPLATE"
        assert asset.status == "DRAFT"
        versions = (
            await db_session.execute(
                select(ConfigVersion).where(ConfigVersion.asset_id == asset.asset_id)
            )
        ).scalars().all()
        assert len(versions) == 1
        assert versions[0].version_code == asset.current_version

    async def test_requires_system_admin(self, strict_client):
        """⚠️ **角色不够 ⇒ 403**（闸门真的在）。"""
        r = await strict_client.post(
            "/api/v1/project-templates", headers=_headers("DESIGNER"), json=_body()
        )
        assert r.status_code == 403, r.text

    async def test_rejects_invalid_config(self, strict_client):
        """⚠️ 配置不合法 ⇒ 422（`TEMPLATE_CONFIG_INVALID`）⇒ ⇒ ⇒ **不建**任何行。"""
        r = await strict_client.post(
            "/api/v1/project-templates",
            headers=_headers(),
            json={"name": "坏配置", "default_config": {"version_sequence": {"skip_alpha_versions": "不是布尔"}}},
        )
        assert r.status_code == 422, r.text

    async def test_duplicate_name_is_409(self, strict_client):
        """⚠️ **同名模板 ⇒ 409 `TEMPLATE_NAME_DUPLICATE`**（H4 · L1）。

        ⚠️ 模板名是运营侧的**识别符** ⇒ ⇒ ⇒ 重名 ⇒ ⇒ ⇒ 建出来两个
        「同名不同 id」的模板 ⇒ ⇒ ⇒ 列表里分不清 ⇒ ⇒ ⇒ 故建之前查重。
        """
        headers = _headers()
        await _create(strict_client, headers)
        r = await strict_client.post(
            "/api/v1/project-templates", headers=headers, json=_body()
        )
        assert r.status_code == 409, r.text
        assert r.json().get("code") == "TEMPLATE_NAME_DUPLICATE"

    async def test_bedd_defaults_are_flattened(
        self, strict_client, db_session: AsyncSession
    ):
        """⚠️ **BEDD 默认值真的落库了**（H2）—— 嵌套进、**扁平**出。

        ⚠️ 此前 `_flatten_bedd_defaults` 收到的是 **pydantic 模型**而不是 dict
        ⇒ ⇒ ⇒ `isinstance(document, dict)` 恒假 ⇒ ⇒ ⇒ 摊平结果恒为 `{}`
        ⇒ ⇒ ⇒ **BEDD 默认值整段丢失**（静默）⇒ ⇒ ⇒ 这条钉住它。
        """
        r = await strict_client.post(
            "/api/v1/project-templates",
            headers=_headers(),
            json={
                "name": "带 BEDD 默认值的模板",
                "default_config": _MINIMAL_CONFIG,
                "bedd_defaults": {"meteorology": {"pressure": 101.325}},
            },
        )
        assert r.status_code == 201, r.text
        tpl = (
            await db_session.execute(
                select(ProjectTemplate).where(
                    ProjectTemplate.template_id
                    == uuid.UUID(r.json()["template_id"])
                )
            )
        ).scalar_one()
        assert tpl.bedd_defaults_json == {"meteorology.pressure": 101.325}

    async def test_checklist_is_persisted(
        self, strict_client, db_session: AsyncSession
    ):
        """⚠️ **输入清单落库**（`checklist_json`）⇒ ⇒ ⇒ apply 时才有清单。"""
        r = await strict_client.post(
            "/api/v1/project-templates",
            headers=_headers(),
            json={
                "name": "带清单的模板",
                "default_config": _MINIMAL_CONFIG,
                "checklist": {
                    "items": [
                        {
                            "item_key": "bedd",
                            "item_label": "BEDD 文档",
                            "required": True,
                            "module": "BEDD",
                            "input_category": "REQUIRED",
                        }
                    ]
                },
            },
        )
        assert r.status_code == 201, r.text
        tpl = (
            await db_session.execute(
                select(ProjectTemplate).where(
                    ProjectTemplate.template_id
                    == uuid.UUID(r.json()["template_id"])
                )
            )
        ).scalar_one()
        assert tpl.checklist_json is not None
        assert tpl.checklist_json["items"][0]["item_key"] == "bedd"


class TestTransitions:
    async def test_submit_approve_publish_moves_status(self, strict_client):
        """**一次一转移**（E3）⇒ ⇒ ⇒ submit → approve → publish ⇒ PUBLISHED。"""
        headers = _headers()
        payload = await _create(strict_client, headers)
        tid = payload["template_id"]

        r = await strict_client.post(f"/api/v1/project-templates/{tid}/submit", headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "PENDING"

        r = await strict_client.post(f"/api/v1/project-templates/{tid}/approve", headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "APPROVED"

        r = await strict_client.post(f"/api/v1/project-templates/{tid}/publish", headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "PUBLISHED"

    async def test_obsolete_from_draft(self, strict_client):
        """DRAFT ⇒ ⇒ ⇒ 可直接下架（`ConfigStateMachine.TRANSITIONS` 允许）。"""
        headers = _headers()
        payload = await _create(strict_client, headers)
        r = await strict_client.post(
            f"/api/v1/project-templates/{payload['template_id']}/obsolete", headers=headers
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "OBSOLETE"

    async def test_illegal_transition_is_409(self, strict_client):
        """⚠️ **非法转移 ⇒ 409**（不是 500）⇒ ⇒ ⇒ 错误码可被前端分流。"""
        headers = _headers()
        payload = await _create(strict_client, headers)
        r = await strict_client.post(
            f"/api/v1/project-templates/{payload['template_id']}/publish", headers=headers
        )
        assert r.status_code == 409, r.text
        assert r.json().get("code") == "TEMPLATE_BAD_TRANSITION"

    async def test_approve_from_draft_is_409(self, strict_client):
        """⚠️ **DRAFT 直接 approve ⇒ 409**（H1）。

        ⚠️ `ConfigStateMachine.record_approval` **自己不看当前状态**
        ⇒ ⇒ ⇒ DRAFT 一批准就跳级成 APPROVED ⇒ ⇒ ⇒ **跳过了 PENDING**
        ⇒ ⇒ ⇒ 本批在服务层加了一道**本地闸**（不读状态机、不改状态机）。
        """
        headers = _headers()
        payload = await _create(strict_client, headers)
        r = await strict_client.post(
            f"/api/v1/project-templates/{payload['template_id']}/approve",
            headers=headers,
        )
        assert r.status_code == 409, r.text
        assert r.json().get("code") == "TEMPLATE_BAD_TRANSITION"

    async def test_double_approve_is_409(self, strict_client):
        """⚠️ **批两次 ⇒ 第二次 409**（H1）—— 状态机真的在管。"""
        headers = _headers()
        payload = await _create(strict_client, headers)
        tid = payload["template_id"]
        r = await strict_client.post(
            f"/api/v1/project-templates/{tid}/submit", headers=headers
        )
        assert r.status_code == 200, r.text
        r = await strict_client.post(
            f"/api/v1/project-templates/{tid}/approve", headers=headers
        )
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "APPROVED"
        r = await strict_client.post(
            f"/api/v1/project-templates/{tid}/approve", headers=headers
        )
        assert r.status_code == 409, r.text
        assert r.json().get("code") == "TEMPLATE_BAD_TRANSITION"

    async def test_template_without_asset_is_409(
        self, strict_client, db_session: AsyncSession
    ):
        """⚠️ **模板没有资产 ⇒ 409 `TEMPLATE_NO_ASSET`**（不是 500）。"""
        tpl = ProjectTemplate(
            name="无资产模板",
            default_config_json=_MINIMAL_CONFIG,
            version="1.0.0",
            status="DRAFT",
            asset_id=None,
        )
        db_session.add(tpl)
        await db_session.commit()
        await db_session.refresh(tpl)

        r = await strict_client.post(
            f"/api/v1/project-templates/{tpl.template_id}/submit", headers=_headers()
        )
        assert r.status_code == 409, r.text
        assert r.json().get("code") == "TEMPLATE_NO_ASSET"

    @pytest.mark.parametrize(
        "action", ["submit", "approve", "publish", "obsolete"]
    )
    async def test_each_transition_requires_system_admin(self, strict_client, action):
        """⚠️ **四个转移端点各自 403**（角色不够）。"""
        r = await strict_client.post(
            f"/api/v1/project-templates/{uuid.uuid4()}/{action}",
            headers=_headers("DESIGNER"),
        )
        assert r.status_code == 403, r.text
