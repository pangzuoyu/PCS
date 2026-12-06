#!/usr/bin/env bash
# 真库专属车道（库名 `pcs_test`）的唯一入口。
#
# ## 定位
#
# 2026-12-06 实测：22 个文件里的 `_ONLY_PCS_TEST` 守卫共 **50 个用例**
# ⇒ ⇒ **在任何车道都没跑过**（默认车道的库名是 `pcs` ⇒ 永远 skip；
#    PG / E2E 车道的库名是 `pcs_pgtest` ⇒ 也永远 skip）。
#
# 本脚本给它们一个家：把库名变成 `pcs_test` ⇒ ⇒ **守卫一个字都不用改**
# （守卫只看**库名后缀**，主机/端口无关 ⇒ ⇒ 5433 上的 `pcs_test` 同样命中）。
#
# ## 只做三件事
#
# ① 导 `PG_PYTEST_MARK=pcs_test` —— `pytest_pg.sh` 的 marker **已经参数化**
#    ⇒ ⇒ 用例靠这个 marker 被选中（闸门②「收集到 0 个 ⇒ FAIL」因此有效）
# ② **库自检**（`scripts/ensure_lane_db.py`）：不存在就建 · 已存在就对齐 head
#    ⇒ ⇒ 车道**自给自足**（不靠人先手动建库/跑迁移）
# ③ `exec bash scripts/pytest_pg.sh` —— 库 / 端口 / 三道 fail-closed 闸门
#    / 车道互斥锁 / `PCS_TEST_LANE=1` **全归它管**
#
# ## ⚠️ 车道互斥
#
# 本车道与 PG / E2E 车道**共用同一台 PG 实例**（:5433）⇒ ⇒ 抢**同一把锁**
# （`.tmp/lane.lock`）⇒ ⇒ 三条车道**不会并发**。
# ⚠️ 但本车道用的是**另一个库**（`pcs_test` vs `pcs_pgtest`）⇒ ⇒ 数据互不干扰。
set -euo pipefail

cd "$(dirname "$0")/.."

export PG_PYTEST_MARK=pcs_test
export PG_DB_NAME=pcs_test
export PG_PORT="${PG_PORT:-5433}"
# 口令只在环境变量里（`pytest_pg.sh` 用同样的默认值拼 URL）
export PG_USER="${POSTGRES_USER:-pcs}"
export PG_PASS="${POSTGRES_PASSWORD:-pcs_dev}"

# ① 库自检（幂等）：建库 + 对齐 head
uv run python scripts/ensure_lane_db.py

# ② 复用 PG 车道的三道 fail-closed 闸门 + 车道互斥锁
exec bash scripts/pytest_pg.sh
