"""系统支撑 ORM 模型（审计/血缘/导入历史）。

含 DataLineage（计算记录血缘图）+ AuditLog（操作审计）+
ImportBatch（批量导入任务）+ SimImportState（SIM 导入状态机持久化）。
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin
from app.models.vector_type import Vector


class DataLineage(Base):
    """任何记录的修改都应落库；SUP-006 可追溯。"""

    __tablename__ = "data_lineage"

    #: ⚠️ TODO-143 #2：物流血缘 Tab 的「按源引用查」（`source_ref_type` +
    #: `source_ref_id`）⇒ ⇒ ⇒ 无索引 ⇒ ⇒ ⇒ **每次开 Tab 扫 `data_lineage` 全表**
    #: ⇒ ⇒ ⇒ 而这张表**只增不删** ⇒ ⇒ ⇒ ⇒ 补**复合**索引（迁移 `p10_008`）。
    __table_args__ = (
        Index("ix_data_lineage_source_ref", "source_ref_type", "source_ref_id"),
        Index(
            "ix_data_lineage_record_latest",
            "record_type",
            "record_id",
            "occurred_at",
            "lineage_id",
        ),
        # ✅ **CHECK 约束已加**（2026-12-16 · 裁决实施批 I · `TODO-284` ② · 裁决 R1）
        # ⇒ ⇒ ⇒ 词表 = **`CALC` / `CIA` / `USER` / `AI`**
        # ⇒ ⇒ ⇒ 前两个是**真写入方**（`app/services/calc_lineage.py` /
        # ⇒ ⇒ ⇒ `app/services/cia_engine.py`）⇒ ⇒ ⇒ 后两个是**装饰器路径**的
        # ⇒ ⇒ ⇒ 默认值（`@lineage` / `lineage_ctx` · 当前不可达 ⇒ 留着不焊死）
        # ⇒ ⇒ ⇒ **排除** `UPLINK` / `IMPORT` / `REPLAY`（全仓**零写入方**）
        # ⚠️ **约束名必须与 DB 侧同名** ⇒ ⇒ ⇒ alembic 1.19 的
        # ⚠️ ⚠️ **check-constraint 插件按名字比对** ⇒ ⇒ ⇒ 不同名 ⇒ `alembic check`
        # ⚠️ ⚠️ ⚠️ 直接报漂移（迁移 `p10_026` 用**同一个名字**建）。
        # ⚠️ **扩展词表 = 改约束**（`DROP CONSTRAINT` + `ADD CONSTRAINT`）
        # ⚠️ ⇒ ⇒ ⇒ 两库各跑一次 `alembic check`（**独立进程**）。
        CheckConstraint(
            "source IN ('CALC','CIA','USER','AI')",
            name="data_lineage_source_chk",
        ),
    )
    lineage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    record_type: Mapped[str] = mapped_column(String(30), index=True)
    record_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    parent_lineage_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("data_lineage.lineage_id")
    )
    # ✅ **注释已对齐实际写入值**（2026-12-16 · 裁决实施批 H · `TODO-284` ①）
    # ⇒ ⇒ ⇒ 旧注释的 5 个值里 **3 个零写入方**（`UPLINK` / `IMPORT` / `REPLAY`）
    # ⇒ ⇒ ⇒ 而**真正在写**的 `CALC`（`app/services/calc_lineage.py`）/ `CIA`
    # ⇒ ⇒ ⇒ （`app/services/cia_engine.py`）**一个都不在**旧注释里
    # ⇒ ⇒ ⇒ ⇒ ⇒ `CALC` 恰恰是最常见那条路径 ⇒ ⇒ ⇒ ⇒ 看旧注释的人会以为
    # ⇒ ⇒ ⇒ ⇒ ⇒ 「计算产生的血缘没有 source」。
    # ⚠️ `USER` / `AI` 是**装饰器路径**的默认值（`@lineage` / `lineage_ctx` 在
    # ⚠️ `app/` 里零外部调用 ⇒ 当前**不可达**）⇒ ⇒ ⇒ 保留在注释里但标明状态。
    # ⚠️ **改注释 = 改 schema** ⇒ ⇒ ⇒ 已由迁移 `p10_025` 把 DB 侧一并改过来
    # ⚠️ ⇒ ⇒ ⇒ （⚠️ `alembic check` **不比列注释** ⇒ ⇒ ⇒ 只能**直查库**验）。
    # ✅ **CHECK 约束已加**（2026-12-16 · 裁决实施批 I · `TODO-284` ② · 裁决 R1）
    # ⇒ ⇒ ⇒ 词表 `CALC` / `CIA` / `USER` / `AI`（`__table_args__` 里的
    # ⇒ ⇒ ⇒ `data_lineage_source_chk`）⇒ ⇒ ⇒ 拼错的 `source` **静默入库**的老问题
    # ⇒ ⇒ ⇒ 已堵死（迁移 `p10_026` 建同名约束 ⇒ 两库各跑一次 `alembic check`）。
    source: Mapped[str] = mapped_column(
        String(30),
        comment=(
            "血缘来源；实际写入值 CALC（计算血缘）/ CIA（CIA 引擎）；"
            "USER/AI 为装饰器路径默认值（当前无写入方）"
        ),
    )
    source_ref_type: Mapped[str | None] = mapped_column(String(30))
    source_ref_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    actor_ai_agent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    change_summary: Mapped[str | None] = mapped_column(Text)
    change_diff_json: Mapped[dict | None] = mapped_column(JSONB)
    # P4-TASK0 D4/D5 扩展（ADR-0031 残余）
    # - record_hash_at_track：本次收口时 record.record_hash（16 hex）
    # - source_record_hash：上游 record_hash（无上游 → 退化 = record_hash）
    # - formula_version_at_track：本次公式版本
    # - config_version：上游配置版本（P4-TASK0 占位；CIA 引擎后续使用）
    record_hash_at_track: Mapped[str | None] = mapped_column(
        String(16), comment="收口时 record_hash（P4-TASK0 D4）"
    )
    source_record_hash: Mapped[str | None] = mapped_column(
        String(16), comment="上游 record_hash（P4-TASK0 D5）"
    )
    formula_version_at_track: Mapped[str | None] = mapped_column(
        String(50), comment="收口时公式版本（P4-TASK0 D4）"
    )
    config_version: Mapped[str | None] = mapped_column(
        String(50), comment="上游配置版本（P4-TASK0 占位）"
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class ProjectInputChecklist(TimestampMixin, Base):
    """项目级输入清单（前置完整性门禁，SUP-006 必备）。

    Sprint 1 升级：DICT-ALL-003 V3.1 表44 对齐——status 5态、source_type、
    verified_by/verified_at、assumption_reason、input_category、input_value_json。
    """

    __tablename__ = "project_input_checklist"
    checklist_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    item_key: Mapped[str] = mapped_column(String(100))
    item_label: Mapped[str] = mapped_column(String(200))
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str | None] = mapped_column(Text)
    # === Sprint 1 新增字段（DICT-ALL-003 V3.1 表44 对齐）===
    module: Mapped[str | None] = mapped_column(String(30))
    input_category: Mapped[str | None] = mapped_column(
        String(20), comment="REQUIRED/CONDITIONAL/OPTIONAL"
    )
    input_value_json: Mapped[dict | None] = mapped_column(JSONB)
    source_type: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(
        String(20),
        default="NOT_STARTED",
        comment="NOT_STARTED/IN_PROGRESS/VERIFIED/ASSUMED/NOT_APPLICABLE",
    )
    verified_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assumption_reason: Mapped[str | None] = mapped_column(Text)


class AuditLog(Base):
    """认证/安全审计，与 data_lineage 分工（后者关注业务记录变更）。"""

    __tablename__ = "audit_logs"
    # GIN + jsonb_path_ops: 迁移 p7_s1_002 建了它但 ORM 漏声明, 导致
    # `alembic check` 报 remove_index。参数与迁移逐字对齐 —— 改任一侧都会
    # 让另一侧漂移。jsonb_path_ops 只支持 @> containment, 体积 ~30% 更小。
    __table_args__ = (
        Index(
            "ix_audit_logs_detail_json_gin",
            "detail_json",
            postgresql_using="gin",
            postgresql_ops={"detail_json": "jsonb_path_ops"},
        ),
        # ⚠️ **(resource_type, resource_id) 复合索引**（TODO-291 #11a · 迁移 `p10_027`）
        #    —— 审计查询恒按「资源类型 + 资源 id」过滤（`resource_type == 'deliverable'`
        #    AND `resource_id == …`）⇒ ⇒ ⇒ 单列索引**用不上** ⇒ ⇒ ⇒ 复合索引。
        #    ⚠️ 名字必须与迁移侧**逐字相同**（alembic 按名字比对 ⇒ 不同名 ⇒ 报漂移）。
        Index(
            "ix_audit_logs_resource_type_resource_id",
            "resource_type",
            "resource_id",
        ),
    )
    audit_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    action: Mapped[str] = mapped_column(String(50), index=True)
    resource_type: Mapped[str | None] = mapped_column(String(50))
    resource_id: Mapped[str | None] = mapped_column(String(100))
    ip: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(String(500))
    request_id: Mapped[str | None] = mapped_column(String(50))
    detail_json: Mapped[dict | None] = mapped_column(JSONB)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class SystemSetting(Base):
    """全局键值（feature flag/限制阈值等）。"""

    __tablename__ = "system_settings"
    setting_key: Mapped[str] = mapped_column(String(100), primary_key=True)
    setting_value_json: Mapped[dict] = mapped_column(JSONB)
    description: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# ── 原 ReportDefinition / ReportExecutionLog 已移除（2026-10-08）──
# 两张表从 bootstrap 迁移 dd47298c9c38 起就存在，但**全仓无人使用**
# （无 service / API / 前端引用，真库 0 行），且字段与 SPEC-P8 §3.2.2(2)
# 定义的报表定义结构完全不同（旧的只有 report_id/report_name/query_json/
# template_id/enabled）。用户裁决：就地改造为 SPEC 的 schema，避免仓库里
# 同时存在两个「报表定义」概念。新定义见 app/models/report.py。


class DocumentChunk(Base):
    """RAG 切片（ADR-0021）。"""

    __tablename__ = "document_chunks"
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    source_type: Mapped[str] = mapped_column(
        String(30), comment="SPEC/ADR/PROCEDURE/REPORT"
    )
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("projects.project_id"), index=True
    )
    chunk_text: Mapped[str] = mapped_column(Text)
    #: ⚠️ **pgvector 机制**（TODO-147）⇒ ⇒ ⇒ 列类型是 `vector`（**不带 typmod**
    #: ⇒ ⇒ ⇒ **维度不在 DDL 里** ⇒ ⇒ ⇒ 「维度后定」的裁决成立 ✓）
    #: ⇒ ⇒ ⇒ ⚠️ **扩展由 DBA 先建**（`CREATE EXTENSION vector` 需 superuser）
    #: ⇒ ⇒ ⇒ 前置清单见 `docs/deploy-prerequisites.md`。
    embedding_vector: Mapped[list[float] | None] = mapped_column(
        Vector, comment="pgvector 向量（维度不锁）"
    )
    token_count: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class AiAuditLog(Base):
    """AI 决策与提示词审计（SUP-006 强制）。

    ## P10-A 加的 8 列（请求审计）

    SUP-006 的语义是「AI **决策**与提示词审计」（谁、什么 agent、什么操作、
    花了多少 token）⇒ 本迁移**加列**（不改既有列与语义）承载 P10 的
    「每个 AI **请求**都留痕」。

    ⚠️ **时间列复用既有 `occurred_at`**（偏离登记 D16）—— 不新增 `timestamp`
    ⇒ 两个语义重叠的时间列会让「该读哪个」变成一个谁也答不上来的问题。
    """

    __tablename__ = "ai_audit_log"
    __table_args__ = (
        # ⚠️ **partial** 唯一索引：既有 SUP-006 行的 `request_id` 为 NULL ⇒
        #    非 partial 会在存量表上因重复 NULL 直接失败。
        Index(
            "ux_ai_audit_log_request_id",
            "request_id",
            unique=True,
            postgresql_where=text("request_id IS NOT NULL"),
        ),
        # ⚠️ 复用既有 `occurred_at`（不新增时间列 · 偏离 D16）。
        Index(
            "ix_ai_audit_log_endpoint_occurred_at",
            "endpoint",
            "occurred_at",
        ),
    )
    ai_log_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    operation: Mapped[str] = mapped_column(String(50))
    prompt_text: Mapped[str | None] = mapped_column(Text)
    response_text: Mapped[str | None] = mapped_column(Text)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    response_tokens: Mapped[int | None] = mapped_column(Integer)
    model: Mapped[str | None] = mapped_column(String(50))
    cost_usd: Mapped[float | None] = mapped_column(Float)
    decision_ref_type: Mapped[str | None] = mapped_column(String(30))
    decision_ref_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    human_approved: Mapped[bool | None] = mapped_column(Boolean)
    human_approver_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    # === P10-A · 请求审计 8 列（全部 nullable）===
    #
    # ⚠️ 全部 nullable：既有 SUP-006 行没有这些值 ⇒ NOT NULL 会让迁移失败。
    # ⚠️ **没有 `timestamp`** —— 时间列复用既有 `occurred_at`（偏离登记 D16）。
    #: 服务端生成的 UUID（标准 UUID 串）⇒ AI 审计行的**幂等键**
    #: （同一请求重试 ⇒ 同一行 ⇒ 见 `app/workers/ai_audit_tasks.py`）。
    request_id: Mapped[str | None] = mapped_column(String(64))
    #: 客户端 `X-Request-ID`（**不生成、不信任**）—— 只是原样留痕。
    client_request_id: Mapped[str | None] = mapped_column(String(128))
    #: 被调端点（如 `/api/v1/ai/intent`）。
    endpoint: Mapped[str | None] = mapped_column(String(200))
    #: HTTP 状态码（含 501「未实现」）。
    status_code: Mapped[int | None] = mapped_column(Integer)
    #: 处理耗时（毫秒）。
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    #: 脱敏后请求体的规范化哈希（`"sha256:<hex>"`）—— **不记录原文**。
    sanitized_request_hash: Mapped[str | None] = mapped_column(String(80))
    #: 结果摘要（如 `AI_NOT_IMPLEMENTED`）。
    response_summary: Mapped[str | None] = mapped_column(Text)
    #: 模型版本标识（来自 `system_settings.ai_model_version`）。
    model_version: Mapped[str | None] = mapped_column(String(50))


class LicenseConfig(Base):
    """公司级 license；本期用单行 default = 'DEFAULT'。"""

    __tablename__ = "license_configs"
    __table_args__ = (
        UniqueConstraint("license_key", name="uq_license_configs_key"),
    )
    license_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    license_key: Mapped[str] = mapped_column(String(200))
    modules_json: Mapped[dict] = mapped_column(
        JSONB,
        comment='{"pipe":true,"pump":true,"psv":true,"flare":true,"heat":true,'
        '"vessel":true,"sep":true,"cool":true,"psychro":false,'
        '"cost":true,"ai":"ASSISTANT","max_users":50,"expiry":"2099-12-31"}',
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")


class EventIdempotency(Base):
    """事件幂等凭据（P7 Sprint 4 S4-0 / D4 裁决 4A）。

    业务：事件去重的**唯一权威凭据**。同一 `event_id` 重复投递时
    listener 一次都不再被调用（幂等 = 影响 0 行）。

    为什么不用 audit_logs（设计要点，见
    `docs/PCS-NOTE-CIA-反向恢复-推到P8-2026-10-05.md`）：
    - 去重是**业务正确性**要求，不能因进程重启而失效；内存态做不到。
    - `audit_logs` 是只增不改的审计流，且有保留期清理策略
      （D8 monthly partition 保留 6 月）—— 把幂等闸建在可能被清理的
      表上，清理后重复事件会被重新执行，是隐患。

    字段：
    - `event_id` 主键（反向事件复用原 id → 天然幂等，无需另设反向去重）
    - `payload_hash` **不可省**：同一 event_id 携带不同 payload 是上游 bug，
      静默按先到者处理会掩盖问题 → 显式报 EVENT_ID_CONFLICT
    - `before_json` P8 反向恢复的快照来源。**值一旦被覆盖就永久丢失**，
      故必须随事件持久化；用 deepcopy（浅拷贝在嵌套结构下会串）。
      `audit_logs.detail_json` 只记 event_id 引用与摘要，不重复存设计值全文
      —— 后者有保留期，清理后无法再做反向恢复。
    """

    __tablename__ = "event_idempotency"

    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, comment="事件 ID (反向事件复用原 id → 天然幂等)"
    )
    event_type: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True, comment="事件类型"
    )
    payload_hash: Mapped[str] = mapped_column(
        String(64), nullable=False,
        comment="payload 指纹; 同 id 不同 hash → EVENT_ID_CONFLICT",
    )
    before_json: Mapped[dict | None] = mapped_column(
        JSONB,
        comment="覆盖前快照 (P8 反向恢复来源; deepcopy 后存储, 只读)",
    )
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
        comment="处理时间",
    )
