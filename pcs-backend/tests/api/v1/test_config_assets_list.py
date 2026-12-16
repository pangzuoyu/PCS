"""`GET /api/v1/config/assets` 列表端点（2026-10-19，TODO-040）。

## 为什么之前没有

SPEC `工艺专用综合计算软件需求规格说明书 Web版 P2.md §3.1.2` 第一行就是
「配置资产通用：`GET /api/v1/config/assets?category=` 列出配置资产」，
但后端只实现了 `post` + 一串 `/{asset_id}/...` 动作。`git log -S` 确认
**从未实现过** —— 不是回归，是前端跑在了后端前面。

后果不是 404 本身，而是：页面此前 `useFetch` 打这个端点 ⇒ 生产必然 404
⇒ **404 会被监控记成故障**，而端点却是「照 SPEC 实现的」这个印象。
本轮先把前端改成显式传空数组止血（`routeWrappers.AssetListRoute`），
这里把端点补上闭环。

## 范围纪律

SPEC 只写了 `?category=` 一个查询参数 —— 所以**只实现 category 过滤**。
分页、排序、按 status 过滤都不做（没被要求就不发明，见 CLAUDE.md
「Simplicity First」）。要加先改 SPEC。
"""
from __future__ import annotations

from app.core.enums import ConfigStatus
from app.core.security import create_access_token

_ASSETS = [
    ("CATEGORY_3", "饱和液体密度表"),
    ("CATEGORY_3", "气化潜热表"),
    ("CATEGORY_5", "管道等级 ASME B31.3"),
    ("CATEGORY_6", "离心泵复用设备"),
]


async def _mk(strict_client, token, category, name):
    r = await strict_client.post(
        "/api/v1/config/assets",
        json={"category": category, "name": name},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text
    return r.json()


class TestListAssets:
    async def test_list_all_without_category(self, strict_client, sample_user_token):
        for c, n in _ASSETS:
            await _mk(strict_client, sample_user_token, c, n)
        r = await strict_client.get(
            "/api/v1/config/assets",
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 200, r.text
        names = {a["name"] for a in r.json()}
        assert {n for _, n in _ASSETS} <= names

    async def test_filter_by_category(self, strict_client, sample_user_token):
        for c, n in _ASSETS:
            await _mk(strict_client, sample_user_token, c, n)
        r = await strict_client.get(
            "/api/v1/config/assets",
            params={"category": "CATEGORY_3"},
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body, "过滤后应有结果"
        assert {a["category"] for a in body} == {"CATEGORY_3"}

    async def test_empty_db_returns_empty_list(self, strict_client, sample_user_token):
        """前端 `filtered.length === 0` 走 Empty 分支；404 会让整页进错误态。"""
        r = await strict_client.get(
            "/api/v1/config/assets",
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 200
        assert r.json() == []

    async def test_invalid_category_returns_400(self, strict_client, sample_user_token):
        """⚠️ 未知过滤值必须 400 —— 静默返回全部等于过滤没生效且看不出来。"""
        for c, n in _ASSETS:
            await _mk(strict_client, sample_user_token, c, n)
        r = await strict_client.get(
            "/api/v1/config/assets",
            params={"category": "FORMULA"},
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 400
        assert r.json()["code"] == "CONFIG_ASSET_INVALID_CATEGORY"

    async def test_unauthorized_401(self, strict_client):
        r = await strict_client.get("/api/v1/config/assets")
        assert r.status_code in (401, 403)

    async def test_forbidden_role_403(self, strict_client, sample_user_token):
        for c, n in _ASSETS:
            await _mk(strict_client, sample_user_token, c, n)
        token = create_access_token(subject="test-viewer", role="VIEWER")
        r = await strict_client.get(
            "/api/v1/config/assets",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 403


class TestResponseShape:
    async def test_shape_matches_contract(self, strict_client, sample_user_token):
        """`status` 必须是 `ConfigStatus` 5 态（bug-188）—— 裸 str 会让
        客户端又去猜，而前端已经猜错过一次。"""
        await _mk(strict_client, sample_user_token, "CATEGORY_3", "系数表 A")
        r = await strict_client.get(
            "/api/v1/config/assets",
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        allowed = {s.value for s in ConfigStatus}
        for a in r.json():
            assert set(a) >= {"asset_id", "category", "name", "status", "current_version"}
            assert a["status"] in allowed, f"{a['status']} 不在 ConfigStatus 里"


class TestAssetSubtype:
    """`asset_subtype` 必须**出现在响应里**（TODO-317 · 裁决实施批 F）。

    ## 为什么需要它

    模板资产（`category=CATEGORY_1` + `asset_subtype=PROJECT_TEMPLATE`）在列表里
    与普通配置资产**长得一模一样** ⇒ ⇒ ⇒ 前端分不出「这一行是项目模板」
    ⇒ ⇒ ⇒ 用户只能靠名字猜 ⇒ ⇒ ⇒ 契约必须把子类带出来。
    """

    async def test_template_asset_exposes_project_template_subtype(
        self, strict_client
    ):
        """建模板 ⇒ ⇒ ⇒ 它带的那条配置资产在列表里**带子类**。"""
        token = create_access_token(subject="tpl-admin", role="SYSTEM_ADMIN")
        headers = {"Authorization": f"Bearer {token}"}
        r = await strict_client.post(
            "/api/v1/project-templates",
            headers=headers,
            json={
                "name": "带子类的模板",
                "default_config": {"version_sequence": {"skip_alpha_versions": False}},
            },
        )
        assert r.status_code == 201, r.text

        r2 = await strict_client.get("/api/v1/config/assets", headers=headers)
        assert r2.status_code == 200, r2.text
        rows = [a for a in r2.json() if a["name"] == "带子类的模板"]
        assert rows, "模板带的那条配置资产应在资产列表里"
        assert rows[0]["asset_subtype"] == "PROJECT_TEMPLATE"

    async def test_ordinary_asset_has_null_subtype(self, strict_client, sample_user_token):
        """普通资产 ⇒ ⇒ ⇒ `asset_subtype` 为 `null`（**不是**缺失 ⇒ 键恒在）。"""
        await _mk(strict_client, sample_user_token, "CATEGORY_3", "没有子类的资产")
        r = await strict_client.get(
            "/api/v1/config/assets",
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 200, r.text
        rows = [a for a in r.json() if a["name"] == "没有子类的资产"]
        assert rows, "普通资产应在列表里"
        assert "asset_subtype" in rows[0]
        assert rows[0]["asset_subtype"] is None


class TestWritePathCategoryIsNarrowed:
    """**写面**的 `category` 也必须收窄成 6 个合法值（bug-190 · 2026-12-02）。

    ## 为什么读面已经严了、写面还松着

    读面（`GET /assets?category=`）早就有业务 400（`CONFIG_ASSET_INVALID_CATEGORY`），
    但**写面**（`POST /assets` 的请求体）此前是**裸 `str`**，description 里还写着
    **前端编的**语义名（`PIPE_CLASS / STREAM_SYMBOL / TEMPLATE`）
    ⇒ ⇒ ⇒ 契约主动教客户端发**发不进去**的值
    ⇒ ⇒ ⇒ DB 的 `config_assets_category_chk` 兜底 ⇒ 客户端拿到 **500**（约束冲突）
    ⇒ ⇒ ⇒ 而不是干净的 **422**。
    """

    async def test_frontend_invented_category_is_422_not_500(
        self, strict_client, sample_user_token
    ):
        r = await strict_client.post(
            "/api/v1/config/assets",
            json={"category": "FORMULA", "name": "前端编的类别"},
            headers={"Authorization": f"Bearer {sample_user_token}"},
        )
        assert r.status_code == 422, (
            f"非法 category 应在**进 service 之前**被 Pydantic 挡住（422）"
            f"⇒ 实际 {r.status_code}：{r.text}"
        )
        assert r.json()["code"] == "VALIDATION_ERROR"

    async def test_contract_lists_the_six_categories_for_the_write_path(self):
        """契约里 `CreateAssetRequest.category` 必须是**枚举**，不是裸 str。"""
        from app.main import create_app

        spec = create_app().openapi()
        schema = spec["components"]["schemas"]["CreateAssetRequest"]
        field = schema["properties"]["category"]
        assert field.get("enum") == [
            "CATEGORY_1",
            "CATEGORY_2",
            "CATEGORY_3",
            "CATEGORY_4",
            "CATEGORY_5",
            "CATEGORY_6",
        ], f"写面的词表没进契约：{field}"

    async def test_read_and_write_use_one_source_of_truth(self):
        """读面的 `CATEGORIES` 必须**派生**自写面的词表 ⇒ 不是两份手抄。"""
        from typing import get_args

        from app.api.v1.config import CATEGORIES
        from app.schemas.config import ConfigCategory

        assert CATEGORIES == get_args(ConfigCategory)

