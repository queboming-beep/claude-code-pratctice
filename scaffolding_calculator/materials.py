"""
材料参数模块
定义脚手架常用材料的力学性能参数
"""

from dataclasses import dataclass
from typing import Optional
import math


@dataclass
class SteelPipe:
    """
    钢管参数类 (Q235钢)
    依据JGJ130-2011
    """
    outer_diameter: float  # 外径 D (mm)
    wall_thickness: float  # 壁厚 t (mm)

    # Q235钢材性能参数
    elastic_modulus: float = 206000  # 弹性模量 E (N/mm²)
    yield_strength: float = 205      # 屈服强度 fy (N/mm²)
    density: float = 7850            # 密度 (kg/m³)

    @property
    def inner_diameter(self) -> float:
        """内径 d (mm)"""
        return self.outer_diameter - 2 * self.wall_thickness

    @property
    def cross_section_area(self) -> float:
        """截面积 A (mm²)"""
        return math.pi / 4 * (self.outer_diameter**2 - self.inner_diameter**2)

    @property
    def moment_of_inertia(self) -> float:
        """惯性矩 I (mm⁴)"""
        return math.pi / 64 * (self.outer_diameter**4 - self.inner_diameter**4)

    @property
    def section_modulus(self) -> float:
        """截面模量 W (mm³)"""
        return math.pi / 32 * (self.outer_diameter**4 - self.inner_diameter**4) / self.outer_diameter

    @property
    def radius_of_gyration(self) -> float:
        """回转半径 i (mm)"""
        return math.sqrt(self.moment_of_inertia / self.cross_section_area)

    @property
    def weight_per_meter(self) -> float:
        """每米重量 (kg/m)"""
        return self.cross_section_area * self.density / 1e6

    def __str__(self) -> str:
        return f"钢管 Φ{self.outer_diameter}×{self.wall_thickness}"


# 常用钢管规格
PIPE_48_3 = SteelPipe(outer_diameter=48, wall_thickness=3.0)  # Φ48×3.0 常用立杆
PIPE_48_35 = SteelPipe(outer_diameter=48, wall_thickness=3.5) # Φ48×3.5 加强型


@dataclass
class Fastener:
    """
    扣件参数类
    依据JGJ130-2011
    """
    fastener_type: str  # 扣件类型: "直角扣件", "旋转扣件", "对接扣件"

    @property
    def slip_resistance(self) -> float:
        """
        扣件抗滑承载力设计值 Rc (kN)
        依据JGJ130-2011 表5.1.7
        """
        resistance_map = {
            "直角扣件": 8.0,   # 单扣件
            "旋转扣件": 8.0,
            "对接扣件": 3.2,
        }
        return resistance_map.get(self.fastener_type, 8.0)

    @property
    def double_slip_resistance(self) -> float:
        """双扣件抗滑承载力 (kN)"""
        if self.fastener_type in ["直角扣件", "旋转扣件"]:
            return 12.0
        return self.slip_resistance


# 常用扣件
RIGHT_ANGLE_FASTENER = Fastener("直角扣件")
ROTATING_FASTENER = Fastener("旋转扣件")
BUTT_FASTENER = Fastener("对接扣件")


@dataclass
class WoodBoard:
    """
    木模板/木方参数类
    """
    wood_type: str           # 木材类型
    thickness: float         # 厚度 (mm)
    width: Optional[float] = None   # 宽度 (mm), 模板用
    height: Optional[float] = None  # 高度 (mm), 木方用

    # 木材力学性能 (杉木/松木)
    bending_strength: float = 13.0      # 抗弯强度设计值 fm (N/mm²)
    shear_strength: float = 1.4         # 抗剪强度设计值 fv (N/mm²)
    elastic_modulus: float = 9000       # 弹性模量 E (N/mm²)
    compression_strength: float = 10.0  # 顺纹抗压强度 fc (N/mm²)

    @property
    def moment_of_inertia(self) -> float:
        """惯性矩 I (mm⁴) - 对于矩形截面"""
        if self.height:
            b = self.thickness
            h = self.height
        else:
            b = self.width if self.width else 1000
            h = self.thickness
        return b * h**3 / 12

    @property
    def section_modulus(self) -> float:
        """截面模量 W (mm³) - 对于矩形截面"""
        if self.height:
            b = self.thickness
            h = self.height
        else:
            b = self.width if self.width else 1000
            h = self.thickness
        return b * h**2 / 6


# 常用模板规格
PLYWOOD_15 = WoodBoard("胶合板", thickness=15, width=1000)
PLYWOOD_18 = WoodBoard("胶合板", thickness=18, width=1000)

# 常用木方规格
TIMBER_50x100 = WoodBoard("方木", thickness=50, height=100)
TIMBER_80x80 = WoodBoard("方木", thickness=80, height=80)


@dataclass
class LoadParameters:
    """
    荷载参数类
    依据JGJ130-2011和JGJ162-2008
    """
    # 恒荷载
    concrete_density: float = 24.0          # 混凝土容重 (kN/m³)
    reinforcement_density: float = 1.1      # 钢筋容重附加 (kN/m³)
    formwork_weight: float = 0.5            # 模板自重 (kN/m²)
    scaffold_weight: float = 0.35           # 架体自重 (kN/m²)

    # 活荷载 (施工荷载)
    construction_load: float = 2.5          # 施工均布荷载 (kN/m²)
    personnel_load: float = 2.0             # 施工人员及设备 (kN/m²)
    concentrated_load: float = 2.5          # 集中荷载 (kN)

    # 风荷载参数
    basic_wind_pressure: float = 0.35       # 基本风压 w0 (kN/m²)
    wind_load_height_factor: float = 1.0    # 风压高度变化系数 μz
    wind_load_shape_factor: float = 1.3     # 风荷载体型系数 μs
    wind_load_reduction: float = 0.6        # 脚手架挡风系数 φ

    def get_wind_load(self, height: float = 24) -> float:
        """
        计算风荷载 wk (kN/m²)

        Args:
            height: 计算高度 (m)
        """
        # 高度系数查表简化计算
        if height <= 10:
            uz = 1.0
        elif height <= 15:
            uz = 1.14
        elif height <= 20:
            uz = 1.25
        elif height <= 30:
            uz = 1.42
        elif height <= 40:
            uz = 1.56
        elif height <= 50:
            uz = 1.67
        else:
            uz = 1.8

        return self.wind_load_shape_factor * uz * self.basic_wind_pressure * self.wind_load_reduction


# 荷载分项系数
LOAD_FACTORS = {
    "permanent_unfavorable": 1.2,   # 恒荷载不利组合
    "permanent_favorable": 1.0,     # 恒荷载有利组合
    "variable": 1.4,                # 活荷载
    "wind": 1.4,                    # 风荷载
}

# 材料抗力分项系数
RESISTANCE_FACTORS = {
    "steel": 1.0,       # 钢材
    "wood": 1.0,        # 木材
    "fastener": 1.0,    # 扣件
}
