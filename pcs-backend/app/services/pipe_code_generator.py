"""PipeCodeGenerator — 管道代码生成/验证（SUP-002 §11.5 + FMT-OPEN-01 scope）。

- generate()：按项目 PUBLISHED 配置的 format_definition_json 拼接管道代码。
  auto_increment 段调用 ``_next_sequence()``（UPSERT 原子自增，10 并发全部唯一）。
- validate()：反向解析管道代码段，回填 segments dict。
- FMT-OPEN-01：scope_key 默认 ``f"{project_id}:{stream_symbol}"``，项目内
  与 stream_symbol 联动；同 stream_symbol 内从 1 起递增。
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calc import PipingResult
from app.models.config_domain import PipeClass
from app.models.pipe_code_template import (
    PipeCodeTemplate,
    ProjectPipeCodeConfig,
)
from app.models.project import Project
from app.services.exceptions import PcsError
from app.services.pipe_size_format import format_pipe_size
from app.services.stream_symbol_service import StreamSymbolService


@dataclass
class ValidationOutcome:
    """管架代号格式验证结果。

    字段：valid 是否通过 + errors 错误信息列表 + segments 已解析的段映射（段名→值）。
    """

    valid: bool
    errors: list[str] = field(default_factory=list)
    segments: dict = field(default_factory=dict)


class PipeCodeGenerator:
    """FMT 段生成器 + 验证器。"""

    # ---------- 内部工具 ----------

    @classmethod
    async def _get_effective_format(
        cls, db: AsyncSession, project_id: uuid.UUID,
    ) -> tuple[uuid.UUID, bool, dict]:
        """项目级 PUBLISHED 配置优先；无则退回公司级 PUBLISHED 模板。

        Returns ``(counter_id, is_template_counter, fmt)``：项目配置用
        ``config_id`` 写 ``project_pipe_code_sequences``；公司模板回退用
        ``template_id`` 写 ``pipe_code_template_sequences``，避免跨表外键违反。
        """
        cfg = (
            await db.execute(
                select(ProjectPipeCodeConfig).where(
                    ProjectPipeCodeConfig.project_id == project_id,
                    ProjectPipeCodeConfig.status == "PUBLISHED",
                ).order_by(ProjectPipeCodeConfig.created_at.desc()).limit(1)
            )
        ).scalar_one_or_none()
        if cfg:
            return cfg.config_id, False, cfg.format_definition_json
        # 公司级 PUBLISHED 回退：用最新的一个
        tpl = (
            await db.execute(
                select(PipeCodeTemplate).where(
                    PipeCodeTemplate.status == "PUBLISHED",
                ).order_by(PipeCodeTemplate.created_at.desc()).limit(1)
            )
        ).scalar_one_or_none()
        if tpl:
            return tpl.template_id, True, tpl.format_definition_json
        raise PcsError(
            f"项目 {project_id} 无已发布的管道代码配置",
            code="PIPE_CODE_NO_CONFIG",
            status=409,
        )

    @classmethod
    async def _next_sequence(
        cls,
        db: AsyncSession,
        counter_id: uuid.UUID,
        scope_key: str,
        *,
        is_template: bool = False,
    ) -> int:
        """原子自增；10 并发全部唯一。

        使用 Postgres UPSERT (``INSERT ... ON CONFLICT DO UPDATE``) 保证
        一次性写入 + 自增 + 返回。SQLite 测试也支持 UPSERT（自 3.24）。
        公司模板回退写独立计数器表，不混用项目配置外键列。
        """
        table = (
            "pipe_code_template_sequences" if is_template
            else "project_pipe_code_sequences"
        )
        id_col = "template_id" if is_template else "config_id"
        row = (
            await db.execute(
                text(
                    f"""
                    INSERT INTO {table} ({id_col}, scope_key, next_value)
                    VALUES (:cfg, :scope, 2)
                    ON CONFLICT ({id_col}, scope_key)
                    DO UPDATE SET next_value = {table}.next_value + 1
                    RETURNING next_value - 1 AS value
                    """
                ),
                {"cfg": str(counter_id), "scope": scope_key},
            )
        ).first()
        await db.commit()
        return int(row.value)

    @classmethod
    async def _project_symbol_keys(
        cls, db: AsyncSession, project_id: uuid.UUID,
    ) -> set[str]:
        """查项目内已激活的物流符号 key 集合（管道代号生成冲突检测用）。

        业务：list_project 含 include_company=True（合并公司级共享符号）；
        仅保留 is_active=True 行；返回 set[str] 用于生成新代号时的快速去重。
        """
        items = await StreamSymbolService.list_project(
            db, project_id=project_id, include_company=True,
        )
        return {it["symbol"] for it in items if it.get("is_active", True)}

    # ---------- 生成辅助 ----------

    @classmethod
    async def _project_unit_system(
        cls, db: AsyncSession, project_id: uuid.UUID,
    ) -> str:
        project = await db.get(Project, project_id)
        return (getattr(project, "unit_system", None) or "SI").upper()

    @classmethod
    async def _pipe_class_catalog(
        cls, db: AsyncSession,
    ) -> tuple[set[str], set[str]]:
        """返回等级表可选的材料代码集合与等级代码集合（忽略 OBSOLETE）。"""
        rows = (
            await db.execute(
                select(PipeClass).where(PipeClass.status != "OBSOLETE")
            )
        ).scalars().all()
        materials: set[str] = set()
        classes: set[str] = set()
        for row in rows:
            classes.add(str(row.class_id))
            for value in (row.base_material, row.material_standard):
                if value:
                    materials.add(str(value))
        return materials, classes

    @staticmethod
    def _segment_key(seg: dict) -> str:
        return str(seg.get("key") or "")

    @classmethod
    def _is_pipe_size_segment(cls, seg: dict) -> bool:
        return seg.get("type") == "free_text" and cls._segment_key(seg).lower() in {
            "pipe_size", "pipe_size_mm", "diameter", "dn", "size",
        }

    @classmethod
    def _is_material_segment(cls, seg: dict) -> bool:
        return cls._segment_key(seg).lower() in {
            "material", "material_code", "material_class",
        }

    @classmethod
    def _is_pipe_class_segment(cls, seg: dict) -> bool:
        return cls._segment_key(seg).lower() in {
            "unit_class", "pipe_class", "class", "grade", "pipe_grade",
        }

    @classmethod
    async def _render_code(
        cls,
        db: AsyncSession,
        project_id: uuid.UUID,
        config_id: uuid.UUID,
        is_template: bool,
        segments: list[dict],
        separator: str,
        input_segments: dict,
        symbol_values: list[str],
        sym_value: str | None,
        unit_system: str,
        materials: set[str],
        class_codes: set[str],
    ) -> str:
        code_parts: list[str] = []
        sym_idx = 0
        for seg in segments:
            t = seg.get("type")
            if t == "delimiter":
                sep = str(seg.get("separator", separator) or "")
                code_parts.append(sep)
                continue
            if t == "stream_symbol":
                code_parts.append(symbol_values[sym_idx])
                sym_idx += 1
            elif t == "auto_increment":
                scope_key = (
                    f"{project_id}:{sym_value}" if sym_value else f"{project_id}:default"
                )
                nxt = await cls._next_sequence(
                    db, config_id, scope_key, is_template=is_template,
                )
                length = int(seg.get("length", 3) or 1)
                code_parts.append(str(nxt).zfill(length))
            elif t == "enum":
                key = cls._segment_key(seg)
                v = input_segments.get(key)
                if v is None:
                    if seg.get("required", True):
                        raise PcsError(
                            f"枚举段 {key!s} 必填",
                            code="PIPE_CODE_MISSING_ENUM",
                            status=422,
                        )
                    continue
                values = [str(x) for x in (seg.get("values") or [])]
                if cls._is_pipe_class_segment(seg) and class_codes:
                    if str(v) not in class_codes and str(v) not in values:
                        raise PcsError(
                            f"等级 {v!s} 不在管道等级表（可选：{sorted(class_codes)!s}）",
                            code="PIPE_CODE_BAD_ENUM",
                            status=422,
                        )
                elif str(v) not in values:
                    raise PcsError(
                        f"枚举值 {v!s} 不在 {values!s}",
                        code="PIPE_CODE_BAD_ENUM",
                        status=422,
                    )
                code_parts.append(str(v))
            elif t == "constant":
                code_parts.append(str(seg.get("value", "") or ""))
            elif t == "free_text":
                key = cls._segment_key(seg)
                if cls._is_pipe_size_segment(seg):
                    raw_dn = (
                        input_segments.get("pipe_size_mm")
                        or input_segments.get("selected_dn")
                        or input_segments.get("diameter_mm")
                    )
                    if raw_dn is None or str(raw_dn).strip() == "":
                        raise PcsError(
                            "管径段必须来自计算结果（缺少 pipe_size_mm）",
                            code="PIPE_CODE_MISSING_SIZE",
                            status=422,
                        )
                    try:
                        dn = float(str(raw_dn))
                    except ValueError as exc:
                        raise PcsError(
                            f"管径 {raw_dn!r} 不是有效数字",
                            code="PIPE_CODE_BAD_SIZE",
                            status=422,
                        ) from exc
                    code_parts.append(format_pipe_size(dn, unit_system))
                    continue
                v = input_segments.get(key, "")
                if cls._is_material_segment(seg) and materials:
                    if str(v) not in materials:
                        raise PcsError(
                            f"材料代码 {v!s} 不在管道等级表（可选：{sorted(materials)!s}）",
                            code="PIPE_CODE_BAD_MATERIAL",
                            status=422,
                        )
                pattern = seg.get("regex")
                if pattern and not re.fullmatch(pattern, str(v)):
                    raise PcsError(
                        f"free_text 段 {key!s} 不匹配 {pattern!s}",
                        code="PIPE_CODE_BAD_REGEX",
                        status=422,
                    )
                code_parts.append(str(v))
            else:
                raise PcsError(
                    f"未知段类型 {t!s}",
                    code="PIPE_CODE_BAD_TYPE",
                    status=422,
                )

        out = []
        prev_was_delimiter = False
        for i, part in enumerate(code_parts):
            if i == 0:
                out.append(part)
            else:
                seg = segments[i] if i < len(segments) else {}
                if seg.get("type") == "delimiter" or prev_was_delimiter:
                    out.append(part)
                else:
                    out.append(separator)
                    out.append(part)
            prev_was_delimiter = (
                i < len(segments) and segments[i].get("type") == "delimiter"
            )
        return "".join(out)

    # ---------- 生成 ----------

    @classmethod
    async def generate(
        cls,
        db: AsyncSession,
        project_id: uuid.UUID,
        input_segments: dict | None = None,
    ) -> str:
        """生成下一个管号（按项目模板 + segments + Sequence 自增 + 唯一检查）。

        规则：
        - ``stream_symbol`` 段按段自己的 key 取值，兼容旧入参 ``stream_symbol``；
        - ``pipe_size`` 段不读取人工文本，取 ``pipe_size_mm``（或 ``selected_dn``）
          并按项目 ``unit_system`` 格式化为 ``DN100`` / ``4"``；
        - ``material`` 段只能取等级表材料代码，``unit_class`` 等等级段只能取
          等级表等级代码（等级表为空时退回原正则/枚举校验）；
        - 自动流水号复用 ``_next_sequence`` 原子自增，并在 ``piping_results``
          中跳过已存在的同项目 ``line_no``（含 OBSOLETE），保证不重复。

        注意：``_next_sequence`` 会 commit 当前事务（历史行为）。
        """
        config_id, is_template, fmt = await cls._get_effective_format(db, project_id)
        segments = sorted(
            fmt.get("segments") or [],
            key=lambda s: s.get("position", 0),
        )
        separator = fmt.get("separator", "") or ""
        input_segments = input_segments or {}

        sym_keys = await cls._project_symbol_keys(db, project_id)
        symbol_values: list[str] = []
        for seg in segments:
            if seg.get("type") != "stream_symbol":
                continue
            key = cls._segment_key(seg)
            v = input_segments.get(key)
            if v is None:
                v = input_segments.get("stream_symbol")
            if not v:
                raise PcsError(
                    "stream_symbol 段必须提供",
                    code="PIPE_CODE_MISSING_SYM",
                    status=422,
                )
            if sym_keys and v not in sym_keys:
                raise PcsError(
                    f"符号 {v} 不在项目有效符号表",
                    code="PIPE_CODE_BAD_SYMBOL",
                    status=422,
                )
            symbol_values.append(str(v))
        sym_value = symbol_values[0] if symbol_values else None

        unit_system = await cls._project_unit_system(db, project_id)
        materials, class_codes = await cls._pipe_class_catalog(db)

        for _ in range(1000):
            code = await cls._render_code(
                db,
                project_id,
                config_id,
                is_template,
                segments,
                separator,
                input_segments,
                symbol_values,
                sym_value,
                unit_system,
                materials,
                class_codes,
            )
            exists = await db.scalar(
                select(PipingResult.pipe_id)
                .where(
                    PipingResult.project_id == project_id,
                    PipingResult.line_no == code,
                )
                .limit(1)
            )
            if exists is None:
                return code
        raise PcsError(
            "无法生成不重复的管道代码（流水号已耗尽）",
            code="PIPE_CODE_EXHAUSTED",
            status=409,
        )

    # ---------- 验证 ----------

    @classmethod
    async def validate(
        cls,
        db: AsyncSession,
        project_id: uuid.UUID,
        code: str,
    ) -> ValidationOutcome:
        """校验管号格式（dry-run，不落库）。

        步骤：
        1. 取项目内有效模板 (_get_effective_format)；
           失败 → ValidationOutcome(valid=False, errors=[...])，不抛异常
        2. 按 format.separator 切分 code（空 separator → 整体 1 段）
        3. 逐段校验（按 segments 顺序）：
           - auto_increment：必须全数字 + 长度 ≤ spec.length
           - stream_symbol：必须在项目有效符号表内
           - enum：值必须在 spec.values 白名单内
           - constant：值必须 = spec.value
           - free_text：可选 regex 校验
        4. 返回 ValidationOutcome{valid, errors[], segments{key: val}}

        与 generate 区别：validate 仅 dry-run，不写 Sequence、不落库；
        generate 走完整流程 + 落库 + 取号（写 ProjectPipeCodeSequence 自增 1）。
        """
        try:
            _, _, fmt = await cls._get_effective_format(db, project_id)
        except PcsError as e:
            return ValidationOutcome(valid=False, errors=[str(e)])
        segments = sorted(
            fmt.get("segments") or [],
            key=lambda s: s.get("position", 0),
        )
        # delimiter 段：作为分隔符在拼接时存在；解析时按 format 切片
        non_delim = [s for s in segments if s.get("type") != "delimiter"]
        sym_keys = await cls._project_symbol_keys(db, project_id)
        materials, class_codes = await cls._pipe_class_catalog(db)
        # 用 separator 切分（最简实现：适用于单字符 separator）
        sep = fmt.get("separator", "") or ""
        if sep:
            parts = code.split(sep)
        else:
            parts = [code]

        errors: list[str] = []
        out: dict = {}
        # 期望段数 = non_delim 段数
        if len(parts) < len(non_delim):
            errors.append(f"段数不足：期望 {len(non_delim)} 实际 {len(parts)}")
            return ValidationOutcome(valid=False, errors=errors, segments=out)
        for i, seg in enumerate(non_delim):
            t = seg.get("type")
            val = parts[i] if i < len(parts) else ""
            if t == "auto_increment":
                length = int(seg.get("length", 3) or 1)
                if not (val.isdigit() and len(val) <= length):
                    errors.append(
                        f"auto_increment 段 {val!r} 非数字或超长（≤{length}）",
                    )
                out[seg.get("key", f"seg{i}")] = val
            elif t == "stream_symbol":
                if sym_keys and val not in sym_keys:
                    errors.append(f"符号 {val!s} 不在项目有效符号表")
                out[seg.get("key", f"seg{i}")] = val
            elif t == "enum":
                values = [str(x) for x in (seg.get("values") or [])]
                if cls._is_pipe_class_segment(seg) and class_codes:
                    if val not in class_codes and val not in values:
                        errors.append(f"等级 {val!s} 不在管道等级表")
                elif val not in values:
                    errors.append(f"枚举值 {val!s} 不在 {values!s}")
                out[seg.get("key", f"seg{i}")] = val
            elif t == "constant":
                expected = str(seg.get("value", "") or "")
                if val != expected:
                    errors.append(f"常量段 {val!r} ≠ {expected!r}")
                out[seg.get("key", f"seg{i}")] = val
            elif t == "free_text":
                if cls._is_pipe_size_segment(seg):
                    if not re.fullmatch(r'(?:DN\d+|\d+(?: \d+/\d+)?")', val):
                        errors.append(f"管径段 {val!r} 不是 DN 或英制格式")
                else:
                    if cls._is_material_segment(seg) and materials and val not in materials:
                        errors.append(f"材料代码 {val!r} 不在管道等级表")
                    pattern = seg.get("regex")
                    if pattern and not re.fullmatch(pattern, str(val)):
                        errors.append(f"free_text 段 {val!r} 不匹配 {pattern!s}")
                out[seg.get("key", f"seg{i}")] = val
        return ValidationOutcome(valid=not errors, errors=errors, segments=out)


__all__ = ["PipeCodeGenerator", "ValidationOutcome"]
