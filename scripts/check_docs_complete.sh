#!/usr/bin/env bash
# 文档交付物完整性闸门（P10-E · E8 · SPEC §3.2.5 / §3.2.6）
#
# ## 为什么要有它
#
# SPEC §3.2.5 明写：**「文档未完成不得合并 P10」** ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 那「完成」必须有**可执行的判据** ⇒ ⇒ ⇒ ⇒ 否则这句话就是**口号**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **人工检查 = 一定会漏**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ 本脚本就是那个判据 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 缺件 ⇒ ⇒ ⇒ ⇒ **非零退出**
#
# ## ⚠️ 判据的形状（**故意**不是「文件存在」）
#
# 只查「文件在不在」⇒ ⇒ ⇒ ⇒ 空文件也算过 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **等于没查**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 所以每个文件都带**最小行数**（防「空壳交差」）
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ 阈值定在**当前实际值的 ~70%** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **是「回归护栏」，不是「当前值快照」**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
#
# ## 用法
#
#     bash scripts/check_docs_complete.sh          # 退出码 0 = 过
#
# ⚠️ 阈值写在**下面这张表**里 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 调阈值 = 有意放宽标准 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **要有意识地改**（不要为了变绿而改）
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

FAIL=0

# 文件 ⇒ 最小行数（见上面的说明：阈值是护栏，不是快照）
REQUIRED_DOCS=(
  "docs/ARCHITECTURE.md:150"
  "docs/RUNBOOK.md:250"
  "docs/architecture/module-dependencies.md:60"
  "docs/manual/user-guide.md:200"
  "docs/manual/admin-guide.md:180"
  "docs/manual/faq.md:200"
  "docs/training/course-outline.md:180"
  "docs/training/video-script.md:110"
  "docs/training/practice-data.md:100"
  "docs/training/instructor-guide.md:110"
  # ⚠️ 生产就绪的两档证据 + 上线清单（2026-12-01 · P10-F · F4/F5）
  # ⇒ ⇒ ⇒ **每一行都是「命令 + 输出 + 结论」** ⇒ ⇒ ⇒ 缺了就等于「没验过」
  "docs/production-readiness-F4-evidence.md:200"
  "docs/production-readiness-F5-evidence.md:90"
  "docs/release-checklist.md:100"
  "docs/go-no-go-template.md:80"
  "docs/production-readiness-F6-closeout.md:70"
)

echo "=== ① 交付物存在且达到最小行数"
for entry in "${REQUIRED_DOCS[@]}"; do
  file="${entry%%:*}"
  min="${entry##*:}"
  if [[ ! -f "$file" ]]; then
    echo "[FAIL] 缺件：$file" >&2
    FAIL=1
    continue
  fi
  lines="$(wc -l < "$file")"
  if (( lines < min )); then
    echo "[FAIL] $file 只有 $lines 行（要求 ≥ $min）⇒ ⇒ ⇒ 空壳交差" >&2
    FAIL=1
  else
    echo "[OK]   $file（$lines 行 ≥ $min）"
  fi
done

echo "=== ② FAQ 条数 ≥ 20（SPEC §3.2.5 硬指标）"
if [[ -f docs/manual/faq.md ]]; then
  q_count="$(grep -c '^### Q\.' docs/manual/faq.md || true)"
  if (( q_count < 20 )); then
    echo "[FAIL] FAQ 只有 $q_count 条（要求 ≥ 20）" >&2
    FAIL=1
  else
    echo "[OK]   FAQ $q_count 条"
  fi
fi

echo "=== ③ ADR 索引在位"
if [[ ! -f docs/adr/README.md ]]; then
  echo "[FAIL] 缺 docs/adr/README.md（ADR 索引）" >&2
  FAIL=1
else
  adr_count="$(find docs/adr -maxdepth 1 -name '*.md' ! -name 'README.md' | wc -l | tr -d ' ')"
  if (( adr_count < 30 )); then
    echo "[FAIL] ADR 只有 $adr_count 份（要求 ≥ 30）" >&2
    FAIL=1
  else
    echo "[OK]   ADR $adr_count 份 + 索引"
  fi
fi

echo "=== ④ 模块依赖图与代码一致（可再生成的图不许过期）"
if [[ -x "$REPO_ROOT/pcs-backend/.venv/bin/python" ]]; then
  # ⚠️ **必须绝对路径** —— 下一行会 `cd pcs-backend` ⇒ ⇒ ⇒ 相对路径会变成
  # ⇒ ⇒ ⇒ `pcs-backend/pcs-backend/.venv/bin/python` ⇒ ⇒ ⇒ ⇒ 直接「文件不存在」
  py="$REPO_ROOT/pcs-backend/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  py="$(command -v python3)"
else
  py=""
fi
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 依赖图漂移检查本机跑不了（CI 会跑）"
else
  if (cd pcs-backend && "$py" scripts/gen_module_dependencies.py --check); then
    echo "[OK]   依赖图与代码一致"
  else
    echo "[FAIL] 依赖图过期 ⇒ ⇒ ⇒ 跑：cd pcs-backend && uv run python scripts/gen_module_dependencies.py" >&2
    FAIL=1
  fi
fi

echo "=== ⑤ 每个前端路由都有手册落点（P10-E · D-E4 · TODO-215）"
# ⚠️ 复用 ④ 解析出来的 `$py`（④ 的 if/elif/else **三个分支都赋值** ⇒ ⇒ ⇒ 一定已定义）
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 路由覆盖检查本机跑不了（CI 会跑）"
else
  if "$py" scripts/check_route_doc_coverage.py; then
    echo "[OK]   路由 → 手册落点全覆盖"
  else
    echo "[FAIL] 有前端路由**没有手册落点** ⇒ ⇒ ⇒ 新增页面而不写手册 ⇒ ⇒ ⇒ 闸门必须拦" >&2
    echo "       ⇒ ⇒ ⇒ 跑：$py scripts/check_route_doc_coverage.py 看缺哪几条" >&2
    FAIL=1
  fi
fi

echo "=== ⑥ TODO 台账自洽（TODO-217）"
# ⚠️ 「已关闭 N 条」这类**声明**最容易漂 ⇒ ⇒ ⇒ 而漂了没人知道
# ⇒ ⇒ ⇒ 闸门断的是**集合**（不是数量）⇒ ⇒ ⇒ 数量相等但内容错位 ⇒ ⇒ ⇒ 也红
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 台账检查本机跑不了（CI 会跑）"
else
  if "$py" scripts/check_todo_ledger.py; then
    echo "[OK]   TODO 台账自洽"
  else
    echo "[FAIL] TODO 台账**不自洽**（声明与表对不上 / 两份真相源 / 漏列 / 幽灵行）" >&2
    echo "       ⇒ ⇒ ⇒ 跑：$py scripts/check_todo_ledger.py 看是哪几条" >&2
    FAIL=1
  fi
fi

echo "=== ⑦ CLAUDE.md 闸门清单里的脚本路径必须真实存在（TODO-285）"
# ⚠️ **闸门清单是手抄的** ⇒ ⇒ ⇒ 手抄就会漂 ⇒ ⇒ ⇒ ⇒ 漂了 ⇒ ⇒ ⇒ ⇒
# 「照着跑」得到 `No such file or directory` ⇒ ⇒ ⇒ ⇒ ⇒ **闸门假绿**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 路径存在性检查本机跑不了（CI 会跑）"
else
  if "$py" scripts/check_claude_md_gate_paths.py; then
    echo "[OK]   CLAUDE.md 闸门清单里的脚本路径全部存在"
  else
    echo "[FAIL] CLAUDE.md 闸门清单里有**不存在的脚本路径** ⇒ ⇒ ⇒ 照抄会「文件不存在」⇒ ⇒ ⇒ 闸门假绿" >&2
    echo "       ⇒ ⇒ ⇒ 跑：$py scripts/check_claude_md_gate_paths.py 看是哪几条" >&2
    FAIL=1
  fi
fi

echo "=== ⑧ CLAUDE.md 闸门清单里关于脚本的说法必须与源码一致（bug-2363）"
# ⚠️ **清单里的语义也是手写的** ⇒ ⇒ ⇒ 手写就会漂 ⇒ ⇒ ⇒ ⇒ 漂了没人发现
# ⇒ ⇒ ⇒ ⇒ 典型：说「退出码恒 0」而脚本其实 `return 1` ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 「教人忽略退出码」⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **闸门假绿**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 语义核对本机跑不了（CI 会跑）"
else
  if "$py" scripts/check_claude_md_gate_semantics.py; then
    echo "[OK]   CLAUDE.md 闸门清单的判据形态与运行环境与脚本源码一致"
  else
    echo "[FAIL] CLAUDE.md 闸门清单里关于脚本的说法与源码**对不上** ⇒ ⇒ ⇒ 照着错话跑 ⇒ ⇒ ⇒ 闸门假绿" >&2
    echo "       ⇒ ⇒ ⇒ 跑：$py scripts/check_claude_md_gate_semantics.py 看是哪几条" >&2
    FAIL=1
  fi
fi

echo "=== ⑨ 基础镜像的 digest 钉法必须逐处一致（TODO-221）"
# ⚠️ **钉 digest 是可复现构建的前提** ⇒ ⇒ ⇒ 而「两处钉得不一样」这件事
# ⇒ ⇒ ⇒ **没有任何闸门能发现** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ **假绿**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 附带一条：**有 Dockerfile 没人构建** ⇒ ⇒ ⇒ ⇒ 「worker 已打补丁」是假的
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 镜像钉法检查本机跑不了（CI 会跑）"
else
  if "$py" scripts/check_base_image_pin.py; then
    echo "[OK]   基础镜像 digest 钉法逐处一致"
  else
    echo "[FAIL] 基础镜像**没钉 digest** / **各处不一致** / **有镜像没人构建** ⇒ ⇒ ⇒ 构建不可复现 ⇒ ⇒ ⇒ 漏洞修不掉也证明不了" >&2
    echo "       ⇒ ⇒ ⇒ 跑：$py scripts/check_base_image_pin.py 看是哪几条" >&2
    FAIL=1
  fi
fi

echo "=== ⑩ 词表一致性审计（TODO-046 / TODO-055 / TODO-062 · 清理计划 §1.3）"
# ⚠️ **为什么要有这道闸**：`record_type` 过去有 **5 个注册表键不是类名**
# ⇒ ⇒ ⇒ 而**写库那一侧**写的是 `record.__class__.__name__` ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ 那 5 个类型的血缘行**永远查不到** ⇒ ⇒ ⇒ **静默**
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 而这种漂移**没有任何闸门能发现** ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ 词表会继续漂 ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
# ⚠️ 本脚本是**纯 AST**（不 import `app.*`）⇒ ⇒ ⇒ 无依赖 · 无副作用 ·
# ⇒ ⇒ ⇒ ⇒ 跨机器一致（`python3` 就能跑）⇒ ⇒ ⇒ ⇒ ⇒ ⇒ ⇒
if [[ -z "$py" ]]; then
  echo "[SKIP] 找不到 python ⇒ ⇒ ⇒ 词表审计本机跑不了（CI 会跑）"
else
  if "$py" scripts/check_vocab_consistency.py; then
    echo "[OK]   词表一致（注册表键 == 类名 == 写库值）"
  else
    echo "[FAIL] 词表漂移 ⇒ ⇒ ⇒ 注册表键与写库那一侧**不同形** ⇒ ⇒ ⇒ 血缘 / 并发令牌会**静默查不到**" >&2
    echo "       ⇒ ⇒ ⇒ 跑：$py scripts/check_vocab_consistency.py 看是哪几条" >&2
    FAIL=1
  fi
fi

if (( FAIL != 0 )); then
  echo ""
  echo "[FAIL] 文档交付物不完整 ⇒ ⇒ ⇒ SPEC §3.2.5「文档未完成不得合并 P10」" >&2
  exit 1
fi

echo ""
echo "[OK] 文档交付物完整"
exit 0
