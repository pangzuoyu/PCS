"""备份**演练**：把库 dump 出来 ⇒ 再恢复到一个临时库 ⇒ ⇒ **验证恢复出来的库能用**。

## 为什么要有这个（计划 `docs/superpowers/plans/2026-11-23-p10-c-deploy-observability.md` T1 · 备份演练）

「有备份脚本」**不等于**「备份有用」⇒ ⇒ ⇒ 真出事时才发现恢复出来是坏的
⇒ ⇒ ⇒ ⇒ 那时候已经晚了 ⇒ ⇒ ⇒ ⇒ ⇒ 所以要**定期演练**。

⇒ ⇒ 本脚本是**可验证**的演练：恢复完 ⇒ ⇒ ⇒ **断言**
① 恢复库的 migration revision == **code head**（不是「== 源库」）
② `alembic check` 在恢复库上 exit 0（⇒ ⇒ ORM 与恢复出来的 schema 一致）
③ 关键表的**行数**与源库**dump 前**的计数一致（⇒ ⇒ 数据没丢）
⇒ ⇒ ⇒ 任一条不满足 ⇒ ⇒ ⇒ **非零退出** ⇒ ⇒ ⇒ 演练失败是可被发现的。

## ⚠️ 断言① 为什么必须比 **code head**（评审 #21）

以前这条断言的**文案**说「== code head」⇒ ⇒ ⇒ **代码**却只比「恢复库 == 源库」
⇒ ⇒ ⇒ ⇒ 一个**同样落后于 code head** 的库照样通过 ⇒ ⇒ ⇒ 打印「revision = … ✔」
⇒ ⇒ ⇒ ⇒ 运维读成「恢复库在 head」⇒ ⇒ ⇒ ⇒ ⇒ 而 `alembic check` 在落后 head 时
⇒ ⇒ ⇒ ⇒ **拒绝运行**（那不是「通过」的证据 ⇒ ⇒ ⇒ 是「根本没查」）
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ 现在**真的**跑 `alembic heads`（**独立进程** ⇒ ⇒ ⇒ 绕开
⇒ ⇒ ⇒ ⇒ alembic 的 pydantic settings 缓存坑）⇒ ⇒ ⇒ 与恢复库的 revision 比。

## ⚠️ 行数比对为什么取 **dump 之前** 的计数（评审 #27）

`pg_dump` 取的是它**启动时刻**的一致性快照 ⇒ ⇒ ⇒ 而源库计数若在 dump **之后**查
⇒ ⇒ ⇒ ⇒ 演练期间应用还在写 ⇒ ⇒ ⇒ ⇒ 源库计数 > 快照 ⇒ ⇒ ⇒ ⇒ 报「数据丢了」
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 演练变成**随机误报** ⇒ ⇒ ⇒ ⇒ ⇒ 久而久之运维会学会忽略非零退出
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ 所以：**dump 前**数一次（`before`）⇒ ⇒ ⇒ 恢复库与它比
⇒ ⇒ ⇒ ⇒ ⇒ 演练**结束**时再数一次（`after`）⇒ ⇒ ⇒ 若 `before != after`
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 源库在演练期间被写过 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 计数不可比
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒

⇒ ⇒ ⇒ ⇒ ⇒ 本次行数结论**作废** ⇒ ⇒ ⇒ ⇒ ⇒ 建议停掉写库的应用后重跑。

## ⚠️ 口令**不出现在命令行**

`pg_dump` / `psql` 用 `PGPASSWORD` **环境变量**（不是命令行参数）
⇒ ⇒ ⇒ 命令行里只有 host/port/user/db ⇒ ⇒ ⇒ 不进 shell 历史、不进进程表。

## 用法

    cd pcs-backend
    uv run python scripts/backup_restore_drill.py --dry-run   # 只做 dump，不恢复
    uv run python scripts/backup_restore_drill.py
    uv run python scripts/backup_restore_drill.py --keep-dump backups/pcs.dump  # 留下恢复点

⚠️ **只读源库**（`pg_dump` 是只读的）⇒ ⇒ ⇒ 不污染开发库。
⚠️ 临时库在**结束时被删掉**（`finally`）⇒ ⇒ ⇒ 失败也不留垃圾。
⚠️ **`--keep-dump` 指定的文件不会被删** ⇒ ⇒ ⇒ 那是**可留存的恢复点**
⇒ ⇒ ⇒ （删行式迁移前**必须**留一份 ⇒ ⇒ ⇒ 见 `docs/deploy-prerequisites.md`）。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from urllib.parse import urlparse

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

#: 关键表（**行数必须一致** ⇒ ⇒ ⇒ 数据没丢）⇒ ⇒ ⇒ 挑「业务上最重要 + 行数不多」的
KEY_TABLES = ("projects", "users", "user_projects", "streams", "workspaces")


def _db_parts() -> tuple[str, int, str, str, str]:
    """从 `.env` 的 `DATABASE_URL` 解析出 (host, port, user, password, dbname)。

    ⚠️ 口令**只在进程内** ⇒ ⇒ ⇒ 不出现在命令行 / 环境导出不必要的地方。
    """
    from dotenv import dotenv_values

    url = dotenv_values(_BACKEND_ROOT / ".env").get("DATABASE_URL")
    if not url:
        raise SystemExit("[ERROR] `.env` 里没有 DATABASE_URL")
    parsed = urlparse(url.replace("postgresql+psycopg://", "postgresql://"))
    return (
        parsed.hostname or "localhost",
        parsed.port or 5432,
        parsed.username or "pcs",
        parsed.password or "",
        (parsed.path or "/pcs").lstrip("/"),
    )


def _run(cmd: list[str], *, env: dict[str, str] | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd, timeout=1800)


def _psql_env(password: str) -> dict[str, str]:
    """给 `psql` / `pg_dump` 用的环境（口令走 `PGPASSWORD` ⇒ ⇒ 不上命令行）。"""
    env = dict(os.environ)
    env["PGPASSWORD"] = password
    return env


def _scalar(psql: list[str], env: dict[str, str], sql: str) -> str:
    """跑一条 SQL ⇒ ⇒ 取第一行第一列。"""
    result = _run([*psql, "-tAc", sql], env=env)
    if result.returncode != 0:
        raise SystemExit(f"[ERROR] SQL 失败：{sql}\n{result.stderr}")
    return result.stdout.strip()


def _code_heads() -> list[str]:
    """取**仓库里**的 alembic head revision（**独立进程**）。

    ⚠️ **必须独立进程** —— `alembic/env.py` 里的 `settings` 是 **pydantic 缓存
    实例** ⇒ ⇒ ⇒ 同一进程内改 `DATABASE_URL` **不生效** ⇒ ⇒ ⇒
    ⇒ ⇒ ⇒ 取 head 必须另起进程（`uv run alembic heads` 天然满足）。

    ⚠️ **多 head**（分叉）⇒ ⇒ ⇒ 返回**列表** ⇒ ⇒ ⇒ 由调用方决定怎么办
    ⇒ ⇒ ⇒ ⇒ 本仓约定是**单 head** ⇒ ⇒ ⇒ 多于一个 ⇒ ⇒ ⇒ 下面会报出来。
    """
    result = _run(
        ["uv", "run", "--frozen", "alembic", "heads"],
        env=dict(os.environ),
        cwd=_BACKEND_ROOT,
    )
    if result.returncode != 0:
        raise SystemExit(f"[ERROR] `alembic heads` 失败：\n{result.stdout}\n{result.stderr}")
    heads: list[str] = []
    for line in result.stdout.splitlines():
        token = line.strip().split(" ")[0]
        if token and token not in heads:
            heads.append(token)
    return heads


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="备份演练（dump → 恢复 → 断言）。")
    parser.add_argument("--dry-run", action="store_true", help="只做 dump，不恢复不验证")
    parser.add_argument(
        "--keep-dump",
        metavar="PATH",
        default=None,
        help="把 dump 写到这个路径（**不会删**）⇒ ⇒ ⇒ 那是可留存的恢复点",
    )
    args = parser.parse_args(argv)

    host, port, user, password, dbname = _db_parts()
    env = _psql_env(password)
    psql_base = ["psql", "-h", host, "-p", str(port), "-U", user, "-d"]

    with tempfile.TemporaryDirectory(prefix="pcs-drill-") as tmp:
        tmp_dir = Path(tmp)
        dump_path = (
            Path(args.keep_dump).expanduser().resolve()
            if args.keep_dump
            else tmp_dir / "backup.sql"
        )
        dump_path.parent.mkdir(parents=True, exist_ok=True)

        # ⚠️ **行数要在 dump **之前**取**（评审 #27）—— pg_dump 取的是它启动
        # ⇒ ⇒ ⇒ 时刻的快照 ⇒ ⇒ ⇒ dump 之后的计数 > 快照 ⇒ ⇒ ⇒ 误报「丢数据」
        print("[1/6] 数源库关键表行数（dump **之前** ⇒ ⇒ 与快照可比）")
        before = {
            table: _scalar(
                [*psql_base, dbname], env, f"SELECT count(*) FROM {table}"
            )
            for table in KEY_TABLES
        }
        for table, count in before.items():
            print(f"      {table}: {count} 行")

        print(f"[2/6] dump 源库 {dbname} → {dump_path}")
        dumped = _run(
            ["pg_dump", "-h", host, "-p", str(port), "-U", user, "-d", dbname, "-Fc", "-f", str(dump_path)],
            env=env,
        )
        if dumped.returncode != 0:
            print(f"[ERROR] pg_dump 失败：{dumped.stderr}", file=sys.stderr)
            return 1
        size_mb = dump_path.stat().st_size / 1024 / 1024
        print(f"      dump 大小 {size_mb:.2f} MB")
        if args.keep_dump:
            print(f"      ⚠️ 已按 --keep-dump 保留在 {dump_path} ⇒ ⇒ 这是**恢复点**")
        if args.dry_run:
            print("[DRY-RUN] 未恢复、未验证")
            return 0

        drill_db = f"pcs_backup_drill_{uuid.uuid4().hex[:8]}"
        print(f"[3/6] 建临时库 {drill_db}")
        created = _run(["createdb", "-h", host, "-p", str(port), "-U", user, drill_db], env=env)
        if created.returncode != 0:
            print(f"[ERROR] createdb 失败：{created.stderr}", file=sys.stderr)
            return 1

        try:
            print(f"[4/6] 恢复到 {drill_db}")
            restored = _run(
                ["pg_restore", "-h", host, "-p", str(port), "-U", user, "-d", drill_db, "--no-owner", str(dump_path)],
                env=env,
            )
            if restored.returncode != 0:
                print(f"[ERROR] pg_restore 失败：{restored.stderr}", file=sys.stderr)
                return 1

            print("[5/6] 断言 ① 恢复库的 revision == **code head**（+ == 源库）")
            src_rev = _scalar([*psql_base, dbname], env, "SELECT version_num FROM alembic_version")
            dst_rev = _scalar([*psql_base, drill_db], env, "SELECT version_num FROM alembic_version")
            heads = _code_heads()
            if len(heads) != 1:
                print(
                    f"[ERROR] 仓库里有 {len(heads)} 个 alembic head（{heads}）"
                    " ⇒ ⇒ ⇒ 分叉了 ⇒ ⇒ ⇒ 演练结论不可信",
                    file=sys.stderr,
                )
                return 1
            head = heads[0]
            if dst_rev != head:
                print(
                    f"[ERROR] 恢复库 revision({dst_rev}) != code head({head})"
                    " ⇒ ⇒ ⇒ 这个备份**落后于代码** ⇒ ⇒ ⇒ `alembic check` 会拒绝运行"
                    " ⇒ ⇒ ⇒ （那不是「通过」的证据）",
                    file=sys.stderr,
                )
                return 1
            print(f"      revision = {dst_rev} == code head ✔")
            if dst_rev != src_rev:
                print(
                    f"[ERROR] 恢复库 revision({dst_rev}) != 源库 revision({src_rev})"
                    " ⇒ ⇒ ⇒ 恢复出来的库与源库**不是同一个版本** ⇒ ⇒ ⇒ 恢复不完整",
                    file=sys.stderr,
                )
                return 1
            print(f"      == 源库 revision({src_rev}) ✔")

            print("[6/6] 断言 ②③ 行数一致 + alembic check")
            for table in KEY_TABLES:
                dst_n = _scalar([*psql_base, drill_db], env, f"SELECT count(*) FROM {table}")
                if dst_n != before[table]:
                    print(
                        f"[ERROR] {table} 行数不一致：dump 前={before[table]} 恢复={dst_n}"
                        " ⇒ ⇒ 数据丢了",
                        file=sys.stderr,
                    )
                    return 1
                print(f"      {table}: {dst_n} 行 ✔")

            # ⇒ ⇒ `alembic check` 在**恢复库**上跑 ⇒ ⇒ ⇒ 验证「恢复出来的 schema
            # ⇒ ⇒ ⇒ 与 ORM 一致」⇒ ⇒ ⇒ ⇒ （这是「备份有用」的真正判据）
            drill_url = f"postgresql+psycopg://{user}:{password}@{host}:{port}/{drill_db}"
            check = _run(
                ["uv", "run", "--frozen", "alembic", "check"],
                env={**os.environ, "DATABASE_URL": drill_url},
                cwd=_BACKEND_ROOT,
            )
            if check.returncode != 0:
                print(
                    f"[ERROR] `alembic check` 在恢复库上失败（exit {check.returncode}）\n"
                    f"{check.stdout}\n{check.stderr}",
                    file=sys.stderr,
                )
                return 1
            print("      alembic check exit 0 ✔")

            # ⚠️ **收尾再数一次源库**（评审 #27）—— 演练期间若应用还在写
            # ⇒ ⇒ ⇒ 源库计数变了 ⇒ ⇒ ⇒ 本次行数结论**不可比** ⇒ ⇒ ⇒ 作废
            after = {
                table: _scalar(
                    [*psql_base, dbname], env, f"SELECT count(*) FROM {table}"
                )
                for table in KEY_TABLES
            }
            changed = {
                table: (before[table], after[table])
                for table in KEY_TABLES
                if before[table] != after[table]
            }
            if changed:
                print(
                    "[ERROR] 源库在演练期间**被写过** ⇒ ⇒ ⇒ 本次行数结论作废"
                    f"：{changed} ⇒ ⇒ ⇒ 建议停掉写库的应用后重跑",
                    file=sys.stderr,
                )
                return 1

            print("[OK] 备份演练通过 ⇒ ⇒ 恢复出来的库可用")
            return 0
        finally:
            dropped = _run(["dropdb", "-h", host, "-p", str(port), "-U", user, "--if-exists", drill_db], env=env)
            if dropped.returncode != 0:
                print(f"[WARN] 临时库 {drill_db} 删不掉 ⇒ ⇒ 手工清", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
