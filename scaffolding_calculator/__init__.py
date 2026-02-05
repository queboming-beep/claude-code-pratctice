"""
建筑模板支撑体系与脚手架稳定性计算程序
Scaffolding and Formwork Support System Stability Calculator

依据规范:
- JGJ130-2011 建筑施工扣件式钢管脚手架安全技术规范
- JGJ162-2008 建筑施工模板安全技术规范
- GB50009-2012 建筑结构荷载规范
"""

__version__ = "1.0.0"
__author__ = "Scaffolding Calculator"

from .pole_stability import PoleStabilityCalculator
from .formwork_support import FormworkSupportCalculator
from .external_scaffold import ExternalScaffoldCalculator
from .materials import SteelPipe, Fastener, WoodBoard

__all__ = [
    "PoleStabilityCalculator",
    "FormworkSupportCalculator",
    "ExternalScaffoldCalculator",
    "SteelPipe",
    "Fastener",
    "WoodBoard",
]
