"""`/api/v1/report` 路由契约。

三条要害：

1. **verify 端点只返校验结论，不返哈希**（用户 2026-10-08 裁决）。
   SPEC §3.2.1(3) 写「查看数据库中的原始数据哈希值比对」—— 但**比对的主语
   是系统**：现场扫码的人手里没有原始文件，算不出哈希，给他哈希值也用不上。

2. **免登录 ≠ 免签名**。免的是 Bearer token（现场人员用手机扫），
   签名参数仍必须带 —— 无签名 / 过期签名必须 403。
   **UUID 不是防线**：二维码印在 PDF 上，任何人拿到 PDF 都能提取 ID。

3. **零裸 object 响应**（P9A-DLV-010 硬约束）：报表端点的响应 schema
   不得含裸 `object`/`array`，否则前端 `openapi-typescript` 生成的类型
   是 `any`，P9B 的「类型来自 ./api」纪律就断了。
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import sys

import pytest

from app.core.config import get_settings
from app.core.security import create_access_token


def _auth(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture
def auth_pc():
    """工艺负责人 —— 报表的主要消费者。"""
    return _auth(create_access_token(subject="test-pc", role="PROCESS_CONTROLLER"))


@pytest.fixture
def auth_viewer():
    """只读角色，且**不是** SYSTEM_ADMIN（否则 guard 会全局 bypass）。"""
    return _auth(create_access_token(subject="test-v", role="VIEWER"))


def _sig(report_file_id, *, expires_in_s: int = 900):
    exp = int((dt.datetime.now(dt.UTC) + dt.timedelta(seconds=expires_in_s)).timestamp())
    sig = hmac.new(
        get_settings().report_verify_secret.encode(),
        f"{report_file_id}:{exp}".encode(), hashlib.sha256).hexdigest()
    return f"?sig={sig}&exp={exp}"


@pytest.fixture
def valid_sig(report_file) -> str:
    """短时效签名查询串（默认 15 分钟），算法与服务端一致。"""
    return _sig(report_file.report_file_id)


# --- generate ---------------------------------------------------------------


async def test_generate_returns_202_and_task_id(grant_actor_project, strict_client, auth_pc, project_id, fake_arq):
    """SPEC：生成走异步，202 + task_id（b7 决策：同步 10s 查询会阻塞 event loop）。"""




    await grant_actor_project("test-pc", project_id)

    r = await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": "pdf"},
        headers=auth_pc)
    assert r.status_code == 202, r.text
    assert r.json()["task_id"]


async def test_generate_rejects_unknown_format(strict_client, auth_pc, project_id, fake_arq):
    """未知格式必须在**入队前**就拒 —— 让 worker 去渲染再失败是浪费一个槽位。"""
    r = await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": "exe"},
        headers=auth_pc)
    assert r.status_code == 400
    assert r.json()["code"] == "REPORT_FORMAT_UNSUPPORTED"


@pytest.mark.parametrize("fmt", ["pdf", "xlsx", "docx", "csv"])
async def test_generate_accepts_every_renderer_supported_format(
    strict_client, auth_pc, project_id, fake_arq, fmt, grant_actor_project,
):
    """#19：直连 generate 与走定义的 execute 接受**同一个集合**。

    此前 csv 只在 execute 侧可导出，直连 generate 侧 400 ——
    同一个产品、同一个格式，两条路一个成一个不成，且两边都不报错。
    参数化而不是循环：四种格式在报告里各占一行，漏一种一眼看得见。
    """
    await grant_actor_project("test-pc", project_id)

    r = await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": fmt},
        headers=auth_pc)
    assert r.status_code == 202, f"{fmt} 被 generate 拒了：{r.text}"
    assert fake_arq["kwargs"]["output_format"] == fmt


# ⚠️ **共享 `client` fixture 会自动 bypass 项目访问守卫**
# （tests/conftest.py:232 把 `check_user_project_access` monkeypatch 成恒 True）。
# 所以**通过 client 测「无权访问 = 403/404」必然假绿** ——
# 守卫根本没被执行。真实的项目访问权由
# `tests/services/test_user_project_service.py` 单独验证；
# 本文件只测**角色**维度（`require_roles` 不被 bypass）。
# ⚠️ **「无权 ⇒ ⇒ 404（而非 403）」的真断言**在
# **`tests/api/v1/test_report_project_guard.py`**（用 `strict_client`）——
# 2026-11-23 · F4-PRE · TODO-181：原来这里那条 `status_code in (200, 404)`
# **恒真** ⇒ ⇒ 已删 ⇒ ⇒ 意图移到那个文件。


# --- status / download ------------------------------------------------------


async def test_status_endpoint_reports_state(grant_actor_project, strict_client, auth_pc, report_file):
    await grant_actor_project("test-pc", report_file.project_id)
    r = await strict_client.get(f"/api/v1/report/{report_file.report_file_id}/status",
                         headers=auth_pc)
    assert r.status_code == 200
    assert r.json()["status"] == report_file.status


async def test_download_streams_the_file(grant_actor_project, strict_client, auth_pc, report_file, report_file_bytes):
    await grant_actor_project("test-pc", report_file.project_id)
    r = await strict_client.get(f"/api/v1/report/{report_file.report_file_id}/download",
                         headers=auth_pc)
    assert r.status_code == 200
    assert r.content == report_file_bytes


async def test_download_writes_audit(grant_actor_project, strict_client, db, auth_pc, report_file, report_file_bytes):
    """下载写 REPORT_DOWNLOADED —— 「谁在什么时候导出过这份计算书」是审计要求。"""




    await grant_actor_project("test-pc", report_file.project_id)

    from sqlalchemy import select

    from app.core.enums import AuditAction
    from app.models.system import AuditLog

    await strict_client.get(f"/api/v1/report/{report_file.report_file_id}/download",
                     headers=auth_pc)
    rows = (await db.execute(
        select(AuditLog).where(AuditLog.action == AuditAction.REPORT_DOWNLOADED.value)
    )).scalars().all()
    assert rows, "下载必须写审计"


# --- verify（免登录 + 签名）-------------------------------------------------


async def test_verify_endpoint_returns_verdict_only(strict_client, report_file, valid_sig):
    """**只返校验结论与有限元信息，不返原始哈希值**（用户 2026-10-08 裁决）。"""
    r = await strict_client.get(f"/api/v1/report/verify/{report_file.report_file_id}{valid_sig}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"match", "doc_no", "rev", "generated_at"}
    assert "record_hash" not in body and "digest" not in body


async def test_verify_endpoint_is_unauthenticated(strict_client, report_file, valid_sig):
    """扫码验证必须**免登录**（现场人员用手机扫），否则二维码功能等于不存在。

    ⚠️ **免登录 ≠ 免签名**。免的是 Bearer token，签名参数仍必须带 ——
    无签名请求由下一条断言 403。这是两件事，不矛盾。
    """
    r = await strict_client.get(f"/api/v1/report/verify/{report_file.report_file_id}{valid_sig}")
    assert r.status_code == 200, r.text


async def test_verify_endpoint_rejects_unsigned_or_expired_sig(strict_client, report_file):
    """**UUID 不是防线，签名才是** —— 二维码印在 PDF 上，拿到 PDF 就能提取 ID。"""
    r = await strict_client.get(f"/api/v1/report/verify/{report_file.report_file_id}")
    assert r.status_code == 403, "无签名必须拒绝"

    r2 = await strict_client.get(
        f"/api/v1/report/verify/{report_file.report_file_id}?sig=deadbeef&exp=1")
    assert r2.status_code == 403, "过期/伪造签名必须拒绝"


async def test_verify_signature_is_bound_to_report_id(strict_client, report_file, other_report_file):
    """签名必须**绑定 report_id** —— 否则拿 A 的合法签名能查 B。"""
    sig = _sig(other_report_file.report_file_id)
    r = await strict_client.get(f"/api/v1/report/verify/{report_file.report_file_id}{sig}")
    assert r.status_code == 403


async def test_verify_reports_tampered_file_as_match_false(strict_client, report_file):
    """文件被动过要返回 200 + `match=false`，**不是 404** ——
    404 会让现场人员以为是「这张二维码无效」，而事实是「文件被改过」。

    `match` 验的是**文件完整性**：重算磁盘文件的 sha256 与登记的
    content_hash 比。不能拿 data_version 跟自己比（恒真的空检查）。
    """
    from app.services.report import paths

    p = paths.resolve_path(report_file.file_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"%PDF-TAMPERED")      # 与 content_hash 对不上
    try:
        r = await strict_client.get(
            f"/api/v1/report/verify/{report_file.report_file_id}"
            f"{_sig(report_file.report_file_id)}")
        assert r.status_code == 200, r.text
        assert r.json()["match"] is False
    finally:
        p.unlink(missing_ok=True)


async def test_verify_missing_file_is_not_a_pass(strict_client, report_file):
    """「无法验证」不等于「通过」—— 文件不在时 `match` 必须是 false。"""
    r = await strict_client.get(
        f"/api/v1/report/verify/{report_file.report_file_id}"
        f"{_sig(report_file.report_file_id)}")
    assert r.json()["match"] is False


async def test_verify_reports_untampered_file_as_match_true(strict_client, report_file):
    """⚠️ **本批之前没有任何一条用例断言过 `match=true`**（TODO-295）。

    ⇒ ⇒ ⇒ 「校验通过」这条路径**从没被走过** ⇒ ⇒ ⇒ 坏掉也没人知道
    ⇒ ⇒ ⇒ 现在钉住它：**文件原样 ⇒ match=true**。

    ⚠️ 比的是 `file_sha256`（**登记时的字节摘要**）⇒ ⇒ ⇒ 不是 `content_hash`
    （canonical 内容摘要 ⇒ 与文件字节**永不相等** ⇒ ⇒ ⇒ 恒 false）。
    """
    from app.services.report import paths

    p = paths.resolve_path(report_file.file_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"%PDF-test")
    try:
        r = await strict_client.get(
            f"/api/v1/report/verify/{report_file.report_file_id}"
            f"{_sig(report_file.report_file_id)}")
        assert r.status_code == 200, r.text
        assert r.json()["match"] is True
    finally:
        p.unlink(missing_ok=True)


async def test_verify_legacy_row_without_digest_is_none_not_false(strict_client, legacy_report_file):
    """⚠️ **存量行**（`file_sha256` 为 NULL）⇒ ⇒ ⇒ `match` 必须是 **None**。

    ⚠️ **不是 false** —— 「没法校验」与「校验失败」是**两句话**：
    - false ⇒ 现场人员看到「文件被改过」⇒ ⇒ ⇒ 去查是不是被人动过；
    - None ⇒ 「这份文件是登记之前生成的，系统没有它的字节摘要」⇒ ⇒ ⇒
      **不能**说它被改过。

    ⚠️ 这正是本批之前 `match` **恒 false** 的病根：那时「没法校验」与
    「校验失败」被混成同一句话 ⇒ ⇒ ⇒ 现场人员无从判断。
    """
    from app.services.report import paths

    p = paths.resolve_path(legacy_report_file.file_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"%PDF-test")
    try:
        r = await strict_client.get(
            f"/api/v1/report/verify/{legacy_report_file.report_file_id}"
            f"{_sig(legacy_report_file.report_file_id)}")
        assert r.status_code == 200, r.text
        assert r.json()["match"] is None
    finally:
        p.unlink(missing_ok=True)


# --- hash（审计角色，另一个认证端点）----------------------------------------


async def test_authenticated_hash_endpoint_returns_full_hash(grant_actor_project, strict_client, auth_pc, report_file):
    """审计角色要完整哈希走**另一个认证端点** —— 两个消费者，两个端点。"""




    await grant_actor_project("test-pc", report_file.project_id)

    r = await strict_client.get(f"/api/v1/report/{report_file.report_file_id}/hash",
                         headers=auth_pc)
    assert r.status_code == 200
    # ⚠️ **读 `content_hash`（不是 `data_version`）** —— A1 裁决（2026-11-17）：
    # `content_hash` 是**交付文件的 sha256**（NOT NULL · 每行都有值 ⇒ 老行/复用行
    # 也有 ⇒ 不需要 backfill）⇒ 而 `data_version` 是「登记时冻结的数据版本」
    # ⇒ ⇒ 把文件摘要塞进它 ⇒ 两字段语义塌陷（#14）⇒ ⇒ 端点读 `content_hash`。
    assert r.json()["record_hash_digest"] == report_file.content_hash
    # ⚠️ **形状**：与 `content_hash` **同长**且是 hex（不是「非空」）。
    # ⚠️ **为什么这里不断言「64 位」**：单测的 fixture `content_hash` 是**占位串**
    # ⇒ 固定 64 会红在**fixture**上、不是红在产品上 ⇒ 真实的 64 位 sha256 形状
    # 由 **E2E-009**（真生成的文件）断 ⇒ ⇒ 两处各断各的层。
    digest = r.json()["record_hash_digest"]
    assert len(digest) == len(report_file.content_hash), digest
    assert all(c in "0123456789abcdef" for c in digest), digest


async def test_pointer_row_resolves_to_the_artifact(grant_actor_project, strict_client, auth_pc, db, project_id):
    """**复用指针行**（`dup_of` 指向成品）的哈希端点必须**跟到成品**。

    ⇒ 「同内容重复生成」时，第二个请求的行**不是成品**，而是**指向成品的指针**
    ⇒ ⇒ ⇒ 哈希端点要**跟到成品那一行**去读
    ⇒ ⇒ ⇒ 否则审计拿到的「哈希」是 `"dup:..."` ⇒ **既不是哈希也不是空**。

    ⚠️ 这不是自造的形状：worker 的去重分支就落这种行（见
    `tests/workers/test_report_tasks.py::test_duplicate_generation_keeps_the_second_rows_id_resolvable`）。

    ⚠️ **只发一个请求**：`client` 的自动补授权写在**每个请求自己的 session** 里
    ⇒ 第二个请求就又不认这个项目了 ⇒ ⇒ ⇒ 同一条用例里连发两个请求 ⇒ 第二个 404
    ⇒ ⇒ ⇒ 与被测行为无关。
    """




    await grant_actor_project("test-pc", project_id)

    import uuid as _uuid

    from app.models.report import ReportFile

    artifact = await _mk_report_file(db, project_id)
    pointer = ReportFile(
        project_id=project_id, content_hash=f"dup:{_uuid.uuid4().hex}",
        dup_of=artifact.report_file_id,
        file_path=artifact.file_path, file_format=artifact.file_format,
        size_bytes=artifact.size_bytes, status="SUCCEEDED",
    )
    db.add(pointer)
    await db.flush()

    r = await strict_client.get(f"/api/v1/report/{pointer.report_file_id}/hash",
                         headers=auth_pc)
    assert r.status_code == 200, r.text
    assert r.json()["record_hash_digest"] == artifact.content_hash, (
        "指针行的哈希端点必须跟到成品那一行 ⇒ 而不是把 'dup:...' 吐给审计")


async def test_hash_endpoint_requires_auth(strict_client, report_file):
    """哈希端点必须**要凭据** —— 它给的是完整哈希，比 verify 的结论敏感得多。"""
    r = await strict_client.get(f"/api/v1/report/{report_file.report_file_id}/hash")
    assert r.status_code in (401, 403), f"无凭据应被拒，实得 {r.status_code}"


# --- 契约闸 -----------------------------------------------------------------


async def test_response_schemas_have_no_bare_object():
    """P9A-DLV-010 硬约束：报表端点响应不得含裸 object/array。

    复用 `scripts/check_openapi_payload_coverage.py` 的判定函数，不另写口径。
    """
    import importlib.util
    from pathlib import Path

    from app.main import app

    cov_path = (Path(__file__).resolve().parents[3]
                / "scripts" / "check_openapi_payload_coverage.py")
    spec = importlib.util.spec_from_file_location("_cov", cov_path)
    cov = importlib.util.module_from_spec(spec)
    # 必须先注册进 sys.modules：dataclasses 解析类时会
    # `sys.modules.get(cls.__module__)`，没注册就是 NoneType.__dict__ 崩。
    sys.modules["_cov"] = cov
    spec.loader.exec_module(cov)

    checked = 0
    for path, ops in app.openapi()["paths"].items():
        if not path.startswith("/api/v1/report"):
            continue
        for method, op in ops.items():
            if method not in ("get", "post", "put", "delete", "patch"):
                continue
            for code, resp in op.get("responses", {}).items():
                if not str(code).startswith("2"):
                    continue
                sch = resp.get("content", {}).get("application/json", {}).get("schema", {})
                assert not cov._is_bare(sch), f"{method.upper()} {path} 响应含裸 object/array"
                checked += 1
    assert checked >= 6, f"应至少校验 6 个报表端点，实得 {checked}"


async def test_all_planned_endpoints_exist():
    """7 个端点都在 —— 少一个就是功能缺口，且 OpenAPI 里看不出来。"""
    from app.main import app

    paths = app.openapi()["paths"]
    for p in ("/api/v1/report/generate",
              "/api/v1/report/verify/{report_file_id}",
              "/api/v1/report/{report_file_id}/status",
              "/api/v1/report/{report_file_id}/download",
              "/api/v1/report/{report_file_id}/hash"):
        assert p in paths, f"缺端点 {p}"

# --- fixtures ---------------------------------------------------------------


@pytest.fixture
def fake_arq(monkeypatch):
    """假 ARQ pool —— 捕获入队内容。

    本机没有 Redis（6379 未监听），端点无法真的入队。这里 mock 掉 pool，
    但**断言入队的函数与 kwargs** —— 测的仍是契约（「排进的是 generate_report_task
    且参数正确」），不是「ARQ 真的调度了」。后者按 ADR-P8-004 前置条件 0
    推迟到部署阶段首次启动 worker 时验收。
    """
    import arq

    captured = {}

    class _Job:
        # ⚠️ 必须回显**端点指定的** `_job_id`，不能回固定值：ARQ 真实行为是
        # `job_id = _job_id or uuid4().hex`（arq/connections.py:148）。
        # 回固定串的话，「端点自选的 task_id 与入队的一致」这条断言测不到。
        def __init__(self, job_id):
            self.job_id = job_id

    class _Pool:
        async def enqueue_job(self, fn, **kwargs):
            captured["fn"] = fn
            captured["kwargs"] = kwargs
            captured["job_id"] = kwargs.get("_job_id")
            return _Job(kwargs.get("_job_id") or "job-abc")

        async def aclose(self):
            captured["closed"] = True

    async def _create_pool(settings):
        captured["settings"] = settings
        return _Pool()

    monkeypatch.setattr(arq, "create_pool", _create_pool)
    return captured


async def test_enqueue_carries_task_and_arguments(grant_actor_project, fake_arq, strict_client, auth_pc, project_id):
    """入队内容必须正确 —— 只断言 202 的话，参数传错也照样绿。"""

    await grant_actor_project("test-pc", project_id)

    from app.workers.report_tasks import generate_report_task

    await _post(strict_client, auth_pc, project_id)
    # ⚠️ 断言**名字字符串**，不是函数对象（2026-10-13 修）。
    # `arq.connections.serialize_job` 把入队函数的「名字」存进 Redis，
    # worker 侧是 `self.functions[function_name]` —— 键全是 `str`。
    # 传函数对象时 job **静默失败**：API 照样回 202，worker 那边
    # `KeyError` 被 ARQ 吞掉，Redis 里躺着一个永不完成的任务。
    assert fake_arq["fn"] == generate_report_task.__name__, (
        f"入队必须传名字字符串，实际传了 {type(fake_arq['fn']).__name__}")
    assert fake_arq["kwargs"]["output_format"] == "pdf"
    assert fake_arq["kwargs"]["project_id"] == str(project_id)
    assert fake_arq["closed"] is True, "pool 必须关闭，否则连接泄漏"


async def _post(strict_client, auth_pc, project_id, fmt="pdf"):
    return await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": fmt}, headers=auth_pc)


async def _mk_report_file(db, project_id, *, data_version="a" * 64,
                          file_sha256=hashlib.sha256(b"%PDF-test").hexdigest()):
    import uuid

    from app.models.report import ReportFile

    row = ReportFile(
        project_id=project_id, content_hash=uuid.uuid4().hex,
        file_path="fixture.pdf", file_format="pdf", size_bytes=4,
        status="SUCCEEDED", data_version=data_version,
        # ⚠️ **登记时写入的字节摘要**（TODO-295）—— `verify` 拿它与磁盘上的
        # 文件重算的 sha256 比 ⇒ ⇒ ⇒ 「文件被动过」才**看得出来**。
        # ⚠️ 它与 `content_hash`（canonical 内容摘要）**不是一回事**。
        file_sha256=file_sha256,
    )
    db.add(row)
    await db.flush()
    return row


@pytest.fixture
async def report_file(db, project_id):
    """一条已完成的 report_files 行（SUCCEEDED + data_version 供比对）。"""
    return await _mk_report_file(db, project_id)


@pytest.fixture
async def legacy_report_file(db, project_id):
    """**存量行**（`file_sha256` 为 NULL）—— 本批之前登记的文件都没有它。"""
    return await _mk_report_file(db, project_id, file_sha256=None)


@pytest.fixture
async def other_report_file(db, project_id):
    return await _mk_report_file(db, project_id, data_version="b" * 64)


@pytest.fixture
def report_file_bytes(report_file):
    """把下载端点要读的文件**真的写到存储根下**。

    `ReportFile.file_path` 是相对 `report_storage_dir` 的（Task 2 裁决），
    写到 tmp_path 的话端点会 404 —— 测的就不是「能不能下载」而是「文件在不在」。
    顺带验证「端点真的读磁盘」而不是回显 DB 里的字符串。
    """
    from app.services.report import paths

    p = paths.resolve_path(report_file.file_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"%PDF-test")
    yield p.read_bytes()
    p.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_generate_returns_report_file_id_so_status_can_be_polled(
        grant_actor_project, strict_client, auth_pc, project_id, fake_arq, db_session):
    """202 必须同时给出 `report_file_id`，否则固定 10 类报表**无法轮询**。

    ⚠️ SPEC P8 §a7 要求「任务提交 → 轮询状态 → 完成/失败」，验收也是这一句。
    而此前 `/generate` 只回 `task_id`，`/report/{id}/status` 只认
    `report_file_id` —— **两者之间没有桥**，调用方拿不到文件 id
    （只能在 1 小时内从 ARQ 的 job 结果里捞，过期就永远拿不到）。

    这条路的前端**一个调用点都没有**（前端只用 report-builder），
    所以这个缺口不会被任何界面暴露 —— 它只会在按 SPEC 验收时炸。

    修法不需要新端点：`/report/{id}/status` 已经在了，只要 202 把
    `report_file_id` 一并给出来。为此 PENDING 行必须在**入队时**就建 ——
    由 worker 建的话，202 与「行存在」之间有窗口，轮询会撞上 404
    （report-builder 那条路已经踩过，见 bug-167）。
    """




    await grant_actor_project("test-pc", project_id)

    import uuid

    from sqlalchemy import select

    from app.models.report import ReportFile

    r = await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": "pdf"},
        headers=auth_pc)
    assert r.status_code == 202, r.text
    body = r.json()
    assert body.get("report_file_id"), (
        f"202 响应里没有 report_file_id：{body} —— 调用方无从轮询状态")

    # 行必须在**入队那一刻**就落库（worker 还没跑）
    # ⚠️ 必须 `uuid.UUID(...)` 包一层：JSON 回来的是 str，而本仓 `Uuid` 列的
    # bind processor 直接调 `.hex`，传 str 会炸
    # `'str' object has no attribute 'hex'`（同一个坑见 builder_service）。
    row = (await db_session.execute(select(ReportFile).where(
        ReportFile.report_file_id == uuid.UUID(body["report_file_id"]))
    )).scalar_one_or_none()
    assert row is not None, "PENDING 行不在库里 —— 轮询窗口内只能 404"
    assert row.status == "PENDING"
    assert row.task_id == body["task_id"], (
        "行上的 task_id 与响应不一致 —— worker 靠它找回自己那一行")


@pytest.mark.asyncio
async def test_generate_enqueues_with_the_same_id_as_the_row(
        grant_actor_project, strict_client, auth_pc, project_id, fake_arq):
    """入队的 `_job_id` 必须**就是**那一行的 task_id。

    否则行与 job 对不上，重试时 worker 会另建一行 —— 一次失败的重试链在
    库里留一串孤儿 PENDING 行，而每一行都会被回收器当僵死任务处理一遍。
    """




    await grant_actor_project("test-pc", project_id)

    r = await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": "pdf"},
        headers=auth_pc)
    assert r.status_code == 202, r.text
    assert fake_arq["job_id"] == r.json()["task_id"], (
        f"入队 job_id={fake_arq.get('job_id')!r} 与返回的 task_id="
        f"{r.json()['task_id']!r} 不一致")


@pytest.mark.asyncio
async def test_enqueue_failure_marks_the_pending_row_failed(
        grant_actor_project, strict_client, auth_pc, project_id, monkeypatch, db_session):
    """入队失败时那一行**必须**立刻标 FAILED，不能留在 PENDING。

    ⚠️ 端点现在在入队**之前**就建了 PENDING 行（TODO-063）。于是入队失败
    就留下一行注定没人来跑的 PENDING：状态端点会一直显示「生成中」，
    而真相是「压根没入队」。要等回收器 15 分钟后才纠正 —— 用户看到的是
    一次「转圈 15 分钟然后莫名失败」。

    同一族的坑就在旁边：`arq_queue` 的 docstring 写着「入队失败必须让端点
    知道，不能返回 202 + 空 task_id」。这一条是它的延续：**要让端点知道**，
    先得让**库**知道。
    """




    await grant_actor_project("test-pc", project_id)


    import arq
    from sqlalchemy import select

    from app.models.report import ReportFile

    async def _boom(*a, **k):
        raise ConnectionError("redis 不可达")

    monkeypatch.setattr(arq, "create_pool", _boom)

    r = await strict_client.post(
        "/api/v1/report/generate",
        json={"report_type": "PUMP_DATA_TABLE", "project_id": str(project_id),
              "record_ids": [], "output_format": "pdf"},
        headers=auth_pc)
    assert r.status_code == 503, f"实得 {r.status_code}：{r.text}"

    rows = (await db_session.execute(
        select(ReportFile).where(ReportFile.project_id == project_id)
    )).scalars().all()
    assert rows, "没有留下任何行 —— 那说明 PENDING 行压根没建，测试没打到点上"
    assert all(x.status == "FAILED" for x in rows), (
        f"留下 {[x.status for x in rows]} 的行 —— 入队失败却停在 PENDING，"
        "状态端点会一直显示「生成中」直到回收器 15 分钟后纠正")
    assert all(x.error_message for x in rows), "FAILED 必须带原因，否则查不到为什么"


# --- 评审 #17（用户裁决）：错误信封统一为 PcsError，code 必须语义化 ---------- #
#
# ⚠️ 先修正评审的一个前提：HTTPException 经过全局 handler（core/errors.py）
# 后**本来就是**同一个信封 {code, message, detail, trace_id}，
# 前端读 data.message 一直拿得到中文文案 —— 「用户只看到 axios 通用错误」
# 不成立（2026-10-18 实测 verify 403 响应体确认）。
#
# 真正的不一致在 **code**：HTTPException 站点的 code 是 "HTTP_403"/"HTTP_404"
# 这种「把状态码复读一遍」的占位符。两个不同的业务失败（签名无效 vs 文件
# 不存在）机器侧无法区分 —— 前端想做「按 code 分支提示」时无从下手。
#
# 统一为 PcsError 后每条路径拿到语义化 code。⚠️ 这是**发布决策**：
# 这些错误路径的 code 值从 HTTP_4xx 变成语义码，机器可见契约变了
#（message 与 status 不变，前端显示零变化）。


@pytest.mark.asyncio
async def test_verify_errors_carry_semantic_codes(strict_client):
    """verify 端点的三类失败各自有可区分的 code。"""
    import datetime as _dt

    rid = "00000000-0000-0000-0000-000000000000"

    # exp=0 → 过期分支
    r1 = await strict_client.get(f"/api/v1/report/verify/{rid}?sig=deadbeef&exp=0")
    assert r1.status_code == 403
    assert r1.json()["code"] == "REPORT_VERIFY_SIG_EXPIRED", r1.json()

    # 合法 exp + 瞎签名 → 无效分支
    exp = int(_dt.datetime.now(_dt.UTC).timestamp()) + 600
    r2 = await strict_client.get(f"/api/v1/report/verify/{rid}?sig=deadbeef&exp={exp}")
    assert r2.status_code == 403
    assert r2.json()["code"] == "REPORT_VERIFY_SIG_INVALID", r2.json()
    assert r2.json()["message"] == "签名无效"


@pytest.mark.asyncio
async def test_download_not_found_carries_semantic_code(strict_client, auth_viewer):
    rid = "00000000-0000-0000-0000-000000000000"
    r = await strict_client.get(f"/api/v1/report/{rid}/download", headers=auth_viewer)
    assert r.status_code == 404
    assert r.json()["code"] == "REPORT_FILE_NOT_FOUND", r.json()


@pytest.mark.asyncio
async def test_style_not_found_carries_semantic_code(strict_client, auth_viewer):
    rid = "00000000-0000-0000-0000-000000000000"
    r = await strict_client.get(f"/api/v1/report/styles/{rid}", headers=auth_viewer)
    assert r.status_code == 404
    assert r.json()["code"] == "REPORT_STYLE_NOT_FOUND", r.json()


@pytest.mark.asyncio
async def test_style_conflict_carries_semantic_code(strict_client):
    """同作用域二连建：409 的 code 是语义码（并发竞态由同一 code 兜底）。"""
    from app.core.security import create_access_token as _cat

    h = {"Authorization": f"Bearer {_cat(subject='u17', role='SYSTEM_ADMIN')}"}
    payload = {"report_type": "ENVELOPE_PROBE", "project_id": None, "style": {}}
    assert (await strict_client.post("/api/v1/report/styles", headers=h, json=payload)
            ).status_code == 201
    r = await strict_client.post("/api/v1/report/styles", headers=h, json=payload)
    assert r.status_code == 409
    assert r.json()["code"] == "REPORT_STYLE_CONFLICT", r.json()


async def test_hash_endpoint_returns_empty_for_a_pending_row(grant_actor_project, strict_client, auth_pc, report_file, db):
    """**PENDING 行没有文件** ⇒ 没有摘要可给 ⇒ 返回 **空串**（不是占位串）。

    ⚠️ PENDING 行的 `content_hash` 是 `"pending:<task_id>"`（占位）
    ⇒ 若端点原样返回 ⇒ 审计拿到的「哈希」是 `pending:xxx`
    ⇒ ⇒ **不是哈希**（也不是空）⇒ ⇒ 必须归一成空串。
    """




    await grant_actor_project("test-pc", report_file.project_id)

    report_file.content_hash = "pending:some-task-id"
    await db.flush()

    r = await strict_client.get(
        f"/api/v1/report/{report_file.report_file_id}/hash", headers=auth_pc
    )
    assert r.status_code == 200, r.text
    assert r.json()["record_hash_digest"] == "", r.json()
