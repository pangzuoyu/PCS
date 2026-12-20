# 批 10 · 剩余 TODO 清理（生产前事项迁移到 README / Runbook）

## 目标
- 清空 `TODOS.md` 剩余 11 条 open：已裁决为生产前/运维事项的 6 条（147/148/224/225/226/354）写入 README + Runbook（及关联上线文档），不再挂 TODO；其余 5 条已确认口径（338/328/329/331/348）按裁决结案归档。
- 不改代码、不改 `spec/`；台账与文档闸门全绿。

## 落地
1. `README.md`：新增 §2.7「上线前待定 / 已知运营缺口」；同步 §2.2/§3.2/§3.3/§四/§七/§八。
2. `docs/RUNBOOK.md`：新增 §1.5「上线前待定 / 已知运营缺口」；同步 §1.1/§1.4/§2.6/§3.2/§3.3。
3. `docs/deploy-prerequisites.md` / `docs/release-checklist.md` / `docs/go-no-go-template.md` / `docs/production-readiness-F5-evidence.md`：去掉已迁移条目的 TODO 指向，改为上线前确认/签认项。
4. `TODOS.md`：open 表与正文移除 11 条；头部还开 0 / 已关闭 331；文末 closed 表追加 11 行；正文搬入 `docs/archives/TODOS-closed.md`。

## 验证
- `python3 scripts/check_todo_ledger.py` 与 `bash scripts/check_docs_complete.sh` exit 0。
- 全仓闸门 + 五条后端车道串行 + 前端 typecheck/lint/test + 两库独立进程 `alembic check` + 浏览器回归；写 QA 报告并本地提交（不 push）。

## 尚未解决
- `TODO-354` 的真实 LDAP 用户名/口令表单项仍待上线前按裁决确定交互并实现，现已登记在 README §2.7 / Runbook §1.5。
- `TODO-224/225` 的周期备份与告警静默/升级按裁决维持现状，作为已知风险由上线前负责人签认。
