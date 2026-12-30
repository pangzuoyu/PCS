"""Flash 计算服务包（P4-1+）。

子模块：
- thermo_factory：P4-1-1 thermo 后端抽象 + 工厂
- flash_service：P4-1-2 step 1~3 PT_FLASH + BUBBLE/DEW/PH/PS + SATURATION
- flash_persist：P4-1-2 step 4 ORM 落库
- saturation_helper：flash 端饱和水含量接口（委托 psychro 生产服务 +
  ASHRAE 黄金 fixture 对账）
"""
from app.services.flash.saturation_helper import (  # P6-4 Task 4 (C-17)
    flash_saturation_water_content,
    get_golden_saturation_w_kg_kg,
    verify_saturation_w,
)

__all__ = [
    # flash 端饱和水含量接口 + cross-check
    "flash_saturation_water_content",
    "get_golden_saturation_w_kg_kg",
    "verify_saturation_w",
]