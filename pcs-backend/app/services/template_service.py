"""TemplateService — 模板文件上传 + sha256 + Jinja2 渲染（Task 2.6）。

薄包装：TemplateFile CRUD + 本地文件系统写入 + Jinja2 渲染 + 审计。

实现注意（与 brief 偏差，防御性）：
1. TemplateFile.version 列 NOT NULL String(50) 无默认值；upload() 显式填 "v1"。
2. TemplateFile 无 sha256 列；sha 仅编码在文件名 {sha}.{file_name} 中，
   测试通过读回文件验证一致性。
3. 补全 brief 缺失的 AsyncSession / Path / UUID 导入。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import UUID

from jinja2 import (
    Environment,
    FileSystemLoader,
    StrictUndefined,
    TemplateError,
    select_autoescape,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction
from app.models.config_domain import TemplateFile
from app.models.htri_template import VALID_HTRI_DEVICE_TYPES, HtriTemplateSchema
from app.services.audit_service import AuditService
from app.services.exceptions import PcsError


class TemplateRenderError(Exception):
    """模板渲染失败或查不到 template_id 时抛出。"""


#: ⚠️ **产出即 HTML/XML 的扩展名**（TODO-219 · 裁决 E8）⇒ ⇒ ⇒ 这几种**必须转义**。
#: `.j2`（Jinja 源文件）/ `.txt` **不转义**（存量断言 `P&ID Report` 仍过）。
AUTOESCAPE_EXTENSIONS: tuple[str, ...] = ("html", "htm", "xml")


class TemplateService:
    """模板文件服务（template_files + 文件存储 + Jinja2 渲染）。

    业务：管理 template_files 元数据 + 物理文件（storage_root 子目录）；read/write
    走 storage_root + 文件名；Jinja2 StrictUndefined 渲染（缺变量抛错，避免静默
    空字符串）；绑定 template_version_seq（V1.4 P2-OPEN-005 顺序版本号）。
    """

    def __init__(self, session: AsyncSession, storage_root: Path):
        """构造 TemplateService（session + storage_root + AuditService + Jinja2 env）。"""
        self.session = session
        self.storage_root = Path(storage_root)
        self.audit = AuditService(session)
        self.storage_root.mkdir(parents=True, exist_ok=True)
        # ⚠️ **autoescape 按「模板文件扩展名」判**（TODO-219 · 裁决 E8）——
        #   产出**可能是 HTML** ⇒ ⇒ ⇒ `.html` / `.htm` / `.xml` **转义**
        #   ⇒ ⇒ ⇒ 而 `.j2`（Jinja 源文件）/ `.txt` **不转义**
        #   ⇒ ⇒ ⇒（存量断言 `P&ID Report` 仍过 ⇒ ⇒ ⇒ 契约零变化）。
        # ⚠️ **必须给 `Environment` 配 `loader`** —— `select_autoescape` 是
        #   **按模板名**求值的可调用对象 ⇒ ⇒ ⇒ `from_string`（名 = None）
        #   ⇒ ⇒ ⇒ 只会走 `default_for_string` ⇒ ⇒ ⇒ **扩展名永远不生效**。
        self.jinja = Environment(
            loader=FileSystemLoader([str(self.storage_root)]),
            undefined=StrictUndefined,
            autoescape=select_autoescape(
                enabled_extensions=AUTOESCAPE_EXTENSIONS,
                default_for_string=False,
            ),
        )

    async def upload(
        self,
        *,
        asset_id: UUID,
        file_bytes: bytes,
        file_name: str,
        file_type: str,
    ) -> TemplateFile:
        """上传模板文件到存储（按内容 SHA-256 去重文件名）。

        步骤：
        1. 计算 file_bytes SHA-256，存储路径 = {sha}.{file_name}
        2. 写文件到 storage_root（path.write_bytes）
        3. 自动续 template_version_seq（取 max + 1，V1.4 P2-OPEN-005）
        4. 插 TemplateFile 行（DRAFT，version='v1'，placeholders_json 占位 {"vars": []}）

        注意：不主动 commit，flush 后由调用方决定是否落库。
        """
        sha = hashlib.sha256(file_bytes).hexdigest()
        path = self.storage_root / f"{sha}.{file_name}"
        path.write_bytes(file_bytes)
        # V1.4 P2-OPEN-005：自动续 template_version_seq
        result = await self.session.execute(
            select(func.coalesce(func.max(TemplateFile.template_version_seq), 0))
        )
        next_seq = (result.scalar() or 0) + 1
        tpl = TemplateFile(
            asset_id=asset_id,
            name=file_name,
            file_type=file_type,
            file_path=str(path),
            placeholders_json={"vars": []},
            version="v1",
            template_version_seq=next_seq,
            status="DRAFT",
        )
        self.session.add(tpl)
        await self.session.flush()
        return tpl

    async def render(self, template_id: UUID, context: dict) -> str:
        """按 template_id 渲染 Jinja2 模板。

        步骤：
        1. 取 TemplateFile 行（不存在 → TemplateRenderError 404）
        2. **按文件名取模板**（`get_template`）⇒ ⇒ ⇒ autoescape 得以按
           **扩展名**生效（`.html` 转义 · `.j2` 不转义）
        3. 文件不在 `storage_root` 下（存量/外部种子）⇒ 退回 `from_string`
        4. Jinja2 TemplateError → 包成 TemplateRenderError 抛给上游

        安全：模板文件路径由 TemplateFile.file_path 决定，调用方应保证
        文件来源可信（系统种子模板），不接受用户上传路径。
        """
        tpl = await self.session.get(TemplateFile, template_id)
        if tpl is None:
            raise TemplateRenderError(f"未找到 template_id={template_id}")
        path = Path(tpl.file_path)
        try:
            # ⚠️ **走 loader** ⇒ 模板名 = 文件名 ⇒ `select_autoescape` 才判得准。
            template = self.jinja.get_template(path.name)
        except TemplateError:
            # ⚠️ 文件不在 `storage_root` 下 ⇒ loader 找不到 ⇒ 退回直读。
            #   ⇒ `from_string` 的模板名是 None ⇒ autoescape 取
            #   `default_for_string=False` ⇒ **不转义**（与 `.j2` 同口径）。
            # ⚠️ **但 `.html` / `.htm` / `.xml` 仍必须转义**（M2）——
            #   `from_string` 判不出扩展名 ⇒ ⇒ ⇒ 显式 overlay 一个
            #   `autoescape=True` 的环境 ⇒ ⇒ ⇒ **产出即 HTML 时不漏转义**。
            body = path.read_text(encoding="utf-8")
            env = self.jinja
            if path.suffix.lower().lstrip(".") in AUTOESCAPE_EXTENSIONS:
                env = self.jinja.overlay(autoescape=True)
            try:
                return env.from_string(body).render(**context)
            except TemplateError as e:
                raise TemplateRenderError(str(e)) from e
        try:
            return template.render(**context)
        except TemplateError as e:
            raise TemplateRenderError(str(e)) from e

    async def update_placeholders(
        self,
        template_id: UUID,
        placeholders_json: dict,
        *,
        actor: UUID,
    ) -> TemplateFile:
        """更新模板的占位符元数据（template_id 对应 TemplateFile 行）。

        步骤：
        1. 查行（不存在 → TemplateRenderError，未用 try/except 包装因上层
           已有 PcsError envelope 转化）
        2. 直接覆盖 placeholders_json（整段替换，非合并；调用方传完整字典）
        3. flush 不 commit（调用方负责事务边界）
        4. 写 Audit（CONFIG_VERSION_CREATED，resource_id=str(template_id)，
           标识 placeholder 配置变更与版本生成同 action——历史约定）

        返回更新后的 TemplateFile。
        """
        tpl = await self.session.get(TemplateFile, template_id)
        if tpl is None:
            raise TemplateRenderError(f"未找到 template_id={template_id}")
        tpl.placeholders_json = placeholders_json
        await self.session.flush()
        await self.audit.write(
            user_id=actor,
            action=AuditAction.CONFIG_VERSION_CREATED,
            resource_type="template_file",
            resource_id=str(template_id),
        )
        return tpl

    async def register_htri_schema(
        self,
        *,
        device_type: str,
        column_count: int,
        version: str = "HTRI-V1.0",
        columns_json: list | None = None,
        source_file_ref: str | None = None,
        tema_type: str | None = None,
    ) -> HtriTemplateSchema:
        """注册 HTRI 解析模板 schema（V1.4 P2-OPEN-005，async instance method 匹配现有签名）"""
        if device_type not in VALID_HTRI_DEVICE_TYPES:
            raise PcsError(
                f"未知 HTRI device_type: {device_type}",
                code="HTRI_INVALID_DEVICE_TYPE",
                status=422,
                details={"valid_types": sorted(VALID_HTRI_DEVICE_TYPES)},
            )
        schema = HtriTemplateSchema(
            device_type=device_type, column_count=column_count,
            columns_json=columns_json or [], version=version,
            source_file_ref=source_file_ref, tema_type=tema_type,
        )
        self.session.add(schema)
        await self.session.flush()
        return schema


# 模块级函数（非实例方法），用于加载 JSON seed 元数据
def load_seed_metadata(template_id: str) -> dict:
    """加载 DETAIL 模板元数据（V1.4 P2-OPEN-005）"""
    seeds_dir = Path(__file__).parent.parent / "seeds" / "templates"
    file_map = {
        "detail_121_a_101": seeds_dir / "detail_121_a_101.json",
        "detail_131_e_102_eor": seeds_dir / "detail_131_e_102_eor.json",
    }
    if template_id not in file_map:
        raise PcsError(f"未知 DETAIL 模板：{template_id}", code="TEMPLATE_NOT_FOUND", status=404)
    return json.loads(file_map[template_id].read_text(encoding="utf-8"))
