"""前端角色词表 ↔ 后端 `ALLOWED_ROLES`（TODO-092）。

## 为什么要有这条

`PUT /admin/users/{id}/roles` 的请求体是**裸 `role: str`**（契约
`UserRolesIn` 明写「词表由**端点**校验」⇒ ⇒ ⇒ 契约里**派生不出来**）
⇒ ⇒ ⇒ 前端必须**自己**有一份角色清单来渲染下拉框
⇒ ⇒ ⇒ **两份真相** ⇒ ⇒ ⇒ 后端加了一个角色 ⇒ ⇒ ⇒ 前端**选不到它**
⇒ ⇒ ⇒ 而前端**不会报错**（它只是少一个选项）⇒ ⇒ ⇒ **假绿**：
管理员以为「只有这几种角色」，其实后端认七种。

⇒ ⇒ ⇒ 前端清单落成 `pcs-frontend/src/constants/roles.json`
⇒ ⇒ ⇒ 本测试逐条比对 ⇒ ⇒ ⇒ **两边漂移即红**。

## ⚠️ 跨包耦合 ⇒ **skipif**（不是失败）—— 但**只**在「前端包整个不在」时

⚠️ **跳过条件只能是「前端包整个不在」**（后端-only 的检出）⇒
**包在但文件不在 ⇒ 失败** ⇒ 否则守卫会在无人察觉的情况下消失
（照 `test_equipment_status_vocabulary.py` 的形状）。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.api.v1.config import ALLOWED_ROLES

#: 仓库根 = 本文件的上三级（tests/architecture/ → tests/ → pcs-backend/ → 根）
_REPO_ROOT = Path(__file__).resolve().parents[3]
#: 前端角色清单（**相对**路径 ⇒ 不写死绝对路径）
_ROLES_REL = Path("pcs-frontend") / "src" / "constants" / "roles.json"

#: 前端**包**目录（相对仓库根）
_FRONTEND_DIR = _REPO_ROOT / "pcs-frontend"

pytestmark = pytest.mark.skipif(
    not _FRONTEND_DIR.is_dir(),
    reason="前端包不在本次检出里（后端-only 检出 ⇒ 跳过，不是失败）",
)


def _roles_path() -> Path:
    """清单文件路径（**存在性是守卫的一部分** ⇒ 缺文件 ⇒ 失败，不是跳过）。"""
    path = _REPO_ROOT / _ROLES_REL
    assert path.is_file(), (
        f"前端角色清单不见了：{_ROLES_REL} —— "
        "⚠️ 守卫会**整模块跳过**（exit 0）⇒ 前后端角色词表漂移从此没人抓 ⇒ "
        "恢复这个文件，或同步删掉这条守卫。"
    )
    return path


def test_前端角色清单与后端白名单一致() -> None:
    """前端清单的**码值集合** == 后端 `ALLOWED_ROLES`。"""
    frontend = json.loads(_roles_path().read_text(encoding="utf-8"))
    assert isinstance(frontend, list), "角色清单必须是**数组**（码值列表）"
    backend = set(ALLOWED_ROLES)

    assert set(frontend) == backend, (
        f"前后端角色词表漂移："
        f"前端多出 {sorted(set(frontend) - backend)} / "
        f"前端缺 {sorted(backend - set(frontend))} ⇒ ⇒ ⇒ "
        "前端下拉框里选不到后端认的角色（或选得到后端不认的 ⇒ 422）"
    )


def test_前端角色清单没有重复() -> None:
    """重复 ⇒ ⇒ ⇒ 下拉框里同一个角色出现两次（用户以为能选两种）。"""
    frontend = json.loads(_roles_path().read_text(encoding="utf-8"))
    assert len(frontend) == len(set(frontend)), f"角色清单有重复：{frontend}"


def test_后端白名单不为空() -> None:
    """⚠️ 后端白名单空了 ⇒ ⇒ ⇒ 前端清单也该是空的 ⇒ ⇒ ⇒ 那不是「一致」，
    是「两边都坏了」⇒ ⇒ ⇒ 守卫要红。"""
    assert ALLOWED_ROLES, "后端 `ALLOWED_ROLES` 空了 ⇒ 所有角色都会被 422"
