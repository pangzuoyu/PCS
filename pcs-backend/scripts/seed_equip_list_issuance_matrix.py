"""给项目补「设备一览表 · 签发」矩阵绑定（幂等）—— 批 2 Task 6 · `TODO-308`。

## 为什么需要这个脚本

裁决 2026-12-17 A1③：设备一览表**走交付物签署矩阵发布**⇒ ⇒ ⇒ 发布端点
必须能解析到「`(EQUIP_LIST, ISSUED_FOR_USE)`」这张矩阵 ⇒ ⇒ ⇒ **没绑 ⇒ 409
`EQUIP_LIST_PUBLISH_MATRIX_UNBOUND`**（裁决明写：明确报错，**不静默放行**）。

⇒ ⇒ ⇒ **新项目**在 `POST /projects` 里**同批**建绑定（`ensure_issuance_matrix`）
⇒ ⇒ ⇒ **存量项目**（建项目于本批之前）**没有** ⇒ ⇒ ⇒ 设备一览表**永远发不出去**
⇒ ⇒ ⇒ 本脚本就是那条路径（先例：`scripts/seed_user_project_access.py`）。

## 幂等

`ensure_issuance_matrix` = 命中已有绑定 ⇒ **原样返回**（**不覆盖**人工配置）
⇒ ⇒ ⇒ 重复跑**无害** ⇒ ⇒ ⇒ 「谁该签这一步」的决定权仍在人手里。

## 用法

    cd pcs-backend
    uv run python scripts/seed_equip_list_issuance_matrix.py --project <uuid>
    uv run python scripts/seed_equip_list_issuance_matrix.py --all
    uv run python scripts/seed_equip_list_issuance_matrix.py --all --dry-run

⚠️ 数据库口令从 `.env` 的 `DATABASE_URL` 读 —— **不要**出现在命令行。
"""
# ruff: noqa — 一次性运维脚本（非 app 代码），单点收敛
from __future__ import annotations

import argparse
import asyncio
import sys
import uuid
from pathlib import Path

# 允许 ``uv run python scripts/xxx.py`` 直接调用；app 包从 pcs-backend 根解析。
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.db.session import get_async_session_factory  # noqa: E402
from app.models.deliverable import ProjectIssuanceMatrixBinding  # noqa: E402
from app.models.project import Project  # noqa: E402
from app.services.signature_matrix_service import (  # noqa: E402
    SignatureMatrixService,
)

#: 设备一览表在**签发链**上的两个维度（实施参数 P1 · 裁决 2026-12-17 A1③）。
DOC_TYPE = "EQUIP_LIST"
VERSION_PURPOSE = "ISSUED_FOR_USE"


async def _already_bound(session: AsyncSession, project_id: uuid.UUID) -> bool:
    """这个项目**是不是已经**绑了那张矩阵（⇒ 命中已有 ⇒ 不覆盖）。"""
    binding = (
        await session.execute(
            select(ProjectIssuanceMatrixBinding).where(
                ProjectIssuanceMatrixBinding.project_id == project_id,
                ProjectIssuanceMatrixBinding.doc_type == DOC_TYPE,
                ProjectIssuanceMatrixBinding.version_purpose == VERSION_PURPOSE,
            )
        )
    ).scalar_one_or_none()
    return binding is not None


async def seed_project(
    session: AsyncSession, *, project_id: uuid.UUID
) -> tuple[bool, str]:
    """给一个项目建（或确认）那张签发矩阵绑定。

    Returns:
        `(是否新建了绑定, 矩阵名)` —— 「是否新建」只用于**回显**。
    """
    existed = await _already_bound(session, project_id)
    matrix = await SignatureMatrixService.ensure_issuance_matrix(
        session,
        project_id=project_id,
        doc_type=DOC_TYPE,
        version_purpose=VERSION_PURPOSE,
    )
    return (not existed), matrix.matrix_name


async def _run(args: argparse.Namespace) -> int:
    """执行一次 seed。返回进程退出码。"""
    try:
        project_id = uuid.UUID(args.project) if args.project else None
    except ValueError:
        print(f"[ERROR] --project {args.project!r} 不是合法的 UUID", file=sys.stderr)
        return 2

    if project_id is None and not args.all:
        print("[ERROR] 必须给 --project <uuid> 或 --all", file=sys.stderr)
        return 2

    factory = get_async_session_factory()
    async with factory() as session:
        if project_id is not None:
            project = await session.get(Project, project_id)
            if project is None:
                print(
                    f"[ERROR] 项目 {project_id} 不存在 ⇒ 无法建绑定"
                    "（先建项目，或核对 UUID）",
                    file=sys.stderr,
                )
                return 2
            targets = [project]
        else:
            targets = (
                (await session.execute(select(Project).order_by(Project.project_no)))
                .scalars()
                .all()
            )

        created = 0
        skipped = 0
        for project in targets:
            if args.dry_run:
                existed = await _already_bound(session, project.project_id)
                state = "已有" if existed else "将新建"
                print(f"[DRY-RUN] {project.project_no} ({project.project_id}) : {state}")
                continue
            is_new, matrix_name = await seed_project(
                session, project_id=project.project_id
            )
            if is_new:
                created += 1
                print(f"[OK] {project.project_no} : 新建绑定 → {matrix_name}")
            else:
                skipped += 1
                print(f"[SKIP] {project.project_no} : 已有绑定 → {matrix_name}")

        if not args.dry_run:
            await session.commit()

        if args.dry_run:
            print(f"[DRY-RUN] 共 {len(targets)} 个项目")
        else:
            print(f"完成：共 {len(targets)} 个项目 · 新建 {created} · 已有 {skipped}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="给项目补「设备一览表 · 签发」矩阵绑定（幂等）。",
    )
    parser.add_argument("--project", help="项目 UUID")
    parser.add_argument(
        "--all",
        action="store_true",
        help="给**所有**项目补（存量项目用这个）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只回显将要做什么，不写库",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(_run(args))
    except Exception as exc:  # noqa: BLE001 — 运维脚本：把原因说清楚再退出
        print(f"[ERROR] 建绑定失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
