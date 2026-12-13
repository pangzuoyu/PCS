"""交付物读服务（P1-7+ D 模块 / P8 前置）。

P8 REPORT 的实际依赖是「从 `deliverables` / `deliverable_versions` 读数据」——
`docs/PCS-NOTE-P8前置清单与3项修订-2026-10-07.md` ② 列出该缺口时，确认现状是
**有 9 个模型、有 ChangeNoticeService，但无 service / schema / API**。

P9A B lane 起本服务**同时承载写面**：`issue`（本轮）→ `sign_step`（B2）→
代录（B3）。写面放在这里而不是新建 service，是因为签署流程的所有读写都围着
`deliverables` / `deliverable_versions` 两张表转，拆开只会让同一个事务跨两个 service。

## 仍不在本轮实现的写端点

`POST /deliverables`（创建）与 `POST /deliverables/{id}/customer-approval/proxy`
（B3）。前者 P9A 范围外（现有 doc_no 由既有流程给定），后者待 B3。

## 事务写法

跟随同族的 `change_notice_service`（同为交付物表族的写 service）：显式
`await db.commit()`，不用 `commit_or_rollback`。ADR-0047 §尚未解决 的
「以该写入点所在 service 内的邻近代码为准」规则在这里的裁决依据即此。

## ⚠️ **本文件已按「方法簇」拆分**（TODO-098 · 纯重构 · 行为零变化）

本文件曾达 **1864 行**（超出本仓 800 行上限）⇒ ⇒ ⇒ 现按方法簇拆成
`app/services/deliverable/` 下的五个 mixin 模块：

| 模块 | 方法簇 |
|---|---|
| `deliverable/query.py` | 读面（列表 / 当前版本 / 进度段 / Rev 历史 / 快照） |
| `deliverable/issue.py` | 签发（`issue` / `create_version_row` / 绑定判定） |
| `deliverable/numbering.py` | 编号（doc_no 渲染 / 序列配置 / rev 计算） |
| `deliverable/sign.py` | 签署（`sign_step` / 矩阵步骤 / 通知） |
| `deliverable/proxy.py` | 客户批准代录 + 动作时间线 |

⇒ ⇒ ⇒ **本文件保留**：模块 docstring、公共常量、三个 dataclass、两个 stmt
builder、以及 `DeliverableService` 的**组合声明**（mixin 组合）。
⇒ ⇒ ⇒ **公开 API 与行为逐字不变**：`DeliverableService.<方法名>` 全部照旧可用
（mixin 组合 + MRO ⇒ 方法集合与拆分前完全相同）。
⚠️ 各 mixin 的类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮
（`tests/architecture/test_deliverable_sign_status_writes.py`）的**限定名**
（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径、不改限定名**。
"""
from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.enums import WorkflowProgressState
from app.core.errors import PcsError
from app.db.locking import apply_row_lock
from app.models.deliverable import (
    CustomerApprovalAttachment,
    Deliverable,
    DeliverableVersion,
)
from app.models.project import Project
from app.services.deliverable.issue import DeliverableService as _IssueMethods
from app.services.deliverable.numbering import DeliverableService as _NumberingMethods
from app.services.deliverable.proxy import DeliverableService as _ProxyMethods
from app.services.deliverable.query import DeliverableService as _QueryMethods
from app.services.deliverable.sign import DeliverableService as _SignMethods

#: `segments_json` 里已登记的占位符（P2 计划设计 §3.5 的示例段名）。
#: 匹配「标识符形状」（小写 + 下划线）的段一律按占位符解析，
#: 解析不到 ⇒ 报错；其余（`-` / `/` 等）按字面量原样拼接。
_TOKEN_SHAPE = re.compile(r"^[a-z][a-z0-9_]*$")


def _utcnow() -> datetime:
    return datetime.now(UTC)


#: 凭证附件大小上限 20 MB（SPEC P9A-DLV-008 / ADR-0007）。
#: 在**读进内存之前**判大小：先读后判的话，一个超大文件会先把进程打死。
_MAX_CREDENTIAL_BYTES = 20 * 1024 * 1024


def _read_credential(file_path: str) -> tuple[bytes, str]:
    """读凭证文件并算 SHA-256。路径逃逸由 `resolve_path` 拦（400）。

    Returns:
        `(内容, sha256 十六进制)`。
    """
    from app.services.report import paths as report_paths

    target = report_paths.resolve_path(file_path)  # 逃逸 ⇒ PcsError 400
    if not target.is_file():
        raise PcsError(
            code="PROXY_ATTACHMENT_MISSING",
            message=f"凭证文件不存在：{file_path}",
            status=400,
        )
    size = target.stat().st_size
    if size > _MAX_CREDENTIAL_BYTES:
        raise PcsError(
            code="PROXY_ATTACHMENT_TOO_LARGE",
            message=f"凭证文件 {size} 字节，超过 {_MAX_CREDENTIAL_BYTES} 上限",
            status=400,
        )
    payload = target.read_bytes()
    return payload, hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class SignStepOutcome:
    """`sign_step` 的返回值 —— API 层据此组装响应。

    刻意不返回 ORM 对象给 API 直接序列化：响应模型显式声明（P9A-DLV-010），
    ORM 上多一列就会自动多一字段，那是零裸字段约束要防的事。
    """

    deliverable: Deliverable
    version: DeliverableVersion
    step_index: int
    step_role: str
    decision: str
    state: WorkflowProgressState
    signed_at: datetime


@dataclass(frozen=True)
class CustomerApprovalProxyOutcome:
    """`record_customer_approval_proxy` 的返回值。"""

    deliverable: Deliverable
    version: DeliverableVersion
    attachment: CustomerApprovalAttachment
    signed_at: datetime


@dataclass(frozen=True)
class ProjectSequenceConfig:
    """项目级版本序列配置（SUP-004 §3.5 · 批 I 起**有消费者**了）。

    ⚠️ **这三个字段之前是「写而不读」的死配置**（`project_template_service`
    会写，**没有任何读者**）⇒ ⇒ ⇒ 批 I 把它们接上：

    - `allowed_purposes`：本项目允许的版本目的（**空 = 不限制**）
      ⇒ ⚠️ 历史模板里存的是**旧词表**（DRAFT/PUBLISHED/CHANGE_NOTICE）
      ⇒ **迁移已把旧值置 NULL** ⇒ ⇒ ⇒ 否则「开始消费」会把所有签发全拒；
    - `skip_alpha_versions`：跳过开发段（A/B/C）⇒ 只走正式版；
    - `special_suffixes`：特殊后缀（如 `["R"]` = Demolition P&ID）。

    ⚠️ **批 J 又接上三项**（SUP-004 §3.5 的剩余可做项）：

    - `enable_as_built`：是否启用竣工版（默认 **True** = 现状）；
    - `enable_information_only`：是否启用信息参考版（默认 **True** = 现状）；
    - `sequence_name`：序列名称（默认 `"STANDARD"` · SUP-004 §3.5 的默认值）
      ⇒ ⚠️ **纯标识**（不参与 rev 算法）⇒ ⇒ ⇒ 它的消费者是**回显**
      （项目配置读取端点）⇒ ⇒ ⇒ 不落任何「算法」责任。
    """

    allowed_purposes: tuple[str, ...]
    skip_alpha_versions: bool
    special_suffixes: tuple[str, ...]
    enable_as_built: bool
    enable_information_only: bool
    sequence_name: str

    @classmethod
    def from_project(cls, project: Project | None) -> ProjectSequenceConfig:
        raw = (project.version_sequence_allowed_purposes if project else None) or []
        purposes = tuple(p for p in raw if isinstance(p, str))
        suffixes = tuple(
            s
            for s in ((project.version_sequence_special_suffixes if project else None) or [])
            if isinstance(s, str) and s
        )
        # ⚠️ **三态 → 二态**：DB 列可空 ⇒ `None` 一律当**默认值**
        # ⇒ ⇒ ⇒ 存量行（迁移后为 NULL）行为**与迁移前完全一致**
        # ⇒ ⇒ ⇒ （迁移只加列 ⇒ 没有「默认 false」的存量数据）
        enable_as_built = (
            project.version_sequence_enable_as_built
            if project and project.version_sequence_enable_as_built is not None
            else True
        )
        enable_info = (
            project.version_sequence_enable_information_only
            if project and project.version_sequence_enable_information_only is not None
            else True
        )
        sequence_name = (
            (project.version_sequence_name if project else None) or "STANDARD"
        )
        return cls(
            allowed_purposes=purposes,
            skip_alpha_versions=bool(
                project.version_sequence_skip_alpha_versions if project else False
            ),
            special_suffixes=suffixes,
            enable_as_built=bool(enable_as_built),
            enable_information_only=bool(enable_info),
            sequence_name=sequence_name,
        )

def build_version_for_update_stmt(version_id: uuid.UUID, deliverable_id: uuid.UUID):
    """构造「加锁读一个交付物版本」的 SELECT（**只构造，不执行**）。

    ## 为什么单独抽一个「只构造」的函数（TODO-119）

    两条断言都要钉**生产路径实际用的那条语句**：
    - **方言级**：`with_for_update()` 在 SQLite 上被**方言省略**（单测里等于
      压根没有锁）⇒ 只能靠「用 PG 方言编译这条语句、断言 SQL 里含
      `FOR UPDATE`」来钉住机制；
    - **`populate_existing`**：它是 **C-1 的修复点** ⇒ 删掉它测试仍然绿
      ⇒ 必须单独断言。

    ⚠️ 若把 select 写在执行函数里，测试只能**照抄**一遍 ⇒ 照抄的那份与生产
    代码可以各改各的 ⇒ 删掉锁 / 删掉 populate_existing，测试照样绿。

    ⚠️ **加锁 + `populate_existing` 由共用核心 `apply_row_lock` 一并施加**
    ⇒ ⇒ ⇒ 本仓**唯一**能写 `with_for_update()` 的地方是 `app/db/locking.py`
    ⇒ ⇒ ⇒ 铁律（C-1）由**结构**保证，不靠人记住。

    ⚠️ **归属校验并进这条语句**（TODO-233）—— WHERE **同时**含 `deliverable_id`：
    - 归属校验因此**结构上不可能**落在锁窗口**之后**（不再是「先锁后查归属」
      ⇒ 不再是 `stream_batch_service.py:258` 那种**锁序侧信道** · bug-2148）；
    - 不属主的版本行**根本不会被锁**（PG 只锁通过 WHERE 的行）⇒ ⇒ ⇒
      未授权者无法靠「拿别人的 version_id」把别人的行锁住。

    ⚠️ **锁序**：本仓加锁点共 4 处，本处是 **Deliverable → DeliverableVersion → 记录行**
    ⇒ ⇒ ⇒ 新增加锁点必须遵守这个顺序（否则成环）。
    """
    return apply_row_lock(
        select(DeliverableVersion).where(
            DeliverableVersion.version_id == version_id,
            DeliverableVersion.deliverable_id == deliverable_id,
        )
    )


def build_deliverable_for_update_stmt(deliverable_id: uuid.UUID):
    """构造「加锁读一个交付物」的 SELECT（**只构造，不执行**）。

    ## 为什么需要它（TODO-230）

    `sign_step` 的闸 `deliverable.sign_status != PENDING` 之前读的是
    `get_or_404`（`db.get`）放进 identity map 的**那份副本** ⇒ ⇒ ⇒ **从不重查**
    ⇒ ⇒ ⇒ 而 `deliverables` 行**全仓从来不被加锁** ⇒ ⇒ ⇒
    **这条闸与它守护的写（APPROVED / DRAFT）之间没有原子性**：
    并发下另一个事务把单推成 APPROVED / 退回成 DRAFT，本请求仍按旧的 PENDING 放行
    ⇒ ⇒ ⇒ **在已被退回（或已批准）的交付物上继续签署**。

    ⚠️ **只重读不锁是不够的**：`cancel_change_notice` 写 `sign_status=OBSOLETE`
    **不取任何锁** ⇒ ⇒ ⇒ 「重读」与「写」之间仍有窗口 ⇒ ⇒ ⇒ 必须**持锁读**
    ⇒ ⇒ ⇒ 别的写者要改这一行**必须等** ⇒ ⇒ ⇒ 闸与写**原子**。

    ⚠️ 同上：**加锁 + `populate_existing` 由共用核心 `apply_row_lock` 一并施加**
    ⇒ ⇒ ⇒ 本仓**唯一**能写 `with_for_update()` 的地方是 `app/db/locking.py`
    ⇒ ⇒ ⇒ 铁律（C-1）由**结构**保证，不靠人记住。
    """
    return apply_row_lock(
        select(Deliverable).where(Deliverable.deliverable_id == deliverable_id)
    )


class DeliverableService(
    _QueryMethods,
    _IssueMethods,
    _NumberingMethods,
    _SignMethods,
    _ProxyMethods,
):
    """交付物读写面。全部 classmethod，与 ChangeNoticeService 同风格。

    ## ⚠️ **本类是「组合声明」**（TODO-098）

    实现按方法簇拆在 `app/services/deliverable/` 下的五个 mixin 模块里
    ⇒ ⇒ ⇒ 本类**不再有任何方法体** ⇒ ⇒ ⇒ 但 `DeliverableService.<方法名>`
    全部照旧可用（MRO）⇒ ⇒ ⇒ **公开 API 与行为逐字不变**。

    ⚠️ 各 mixin 的类名**刻意仍叫 `DeliverableService`** ⇒ ⇒ ⇒ 架构棘轮的
    **限定名**（`类名.方法名`）保持不变 ⇒ ⇒ ⇒ 白名单**只改路径**。
    """
