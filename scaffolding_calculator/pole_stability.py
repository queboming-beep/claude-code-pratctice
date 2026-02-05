"""
立杆稳定性计算模块
依据JGJ130-2011 建筑施工扣件式钢管脚手架安全技术规范
"""

from dataclasses import dataclass
from typing import Tuple, Optional
import math

from .materials import SteelPipe, PIPE_48_3


@dataclass
class PoleStabilityCalculator:
    """
    立杆稳定性计算器

    用于计算脚手架立杆的稳定性，包括：
    - 长细比验算
    - 轴心受压稳定性
    - 偏心受压稳定性
    """
    steel_pipe: SteelPipe = None        # 钢管参数
    step_height: float = 1.5            # 步距 h (m)
    column_spacing_la: float = 1.5      # 纵距 la (m)
    column_spacing_lb: float = 1.05     # 横距 lb (m)
    effective_length_factor: float = 1.5  # 计算长度系数 μ

    def __post_init__(self):
        if self.steel_pipe is None:
            self.steel_pipe = PIPE_48_3

    @property
    def effective_length(self) -> float:
        """计算长度 l0 (mm)"""
        return self.effective_length_factor * self.step_height * 1000

    @property
    def slenderness_ratio(self) -> float:
        """
        长细比 λ = l0 / i
        依据JGJ130-2011 第6.3.3条
        """
        return self.effective_length / self.steel_pipe.radius_of_gyration

    def get_stability_factor(self, slenderness: float = None) -> float:
        """
        轴心受压构件稳定系数 φ
        依据JGJ130-2011 附录A

        Args:
            slenderness: 长细比，默认使用计算值
        Returns:
            稳定系数 φ
        """
        if slenderness is None:
            slenderness = self.slenderness_ratio

        # Q235钢的稳定系数表 (简化公式)
        # λ <= 2.96 时属于塑性区域
        # λ > 2.96 时属于弹塑性区域

        # 规范要求长细比不应超过210
        if slenderness > 210:
            raise ValueError(f"长细比 λ={slenderness:.1f} 超过限值210")

        # 依据GB50017-2017 附录C b类截面稳定系数公式
        alpha_1 = 0.41  # b类截面参数
        alpha_2 = 0.986
        alpha_3 = 0.152

        fy = self.steel_pipe.yield_strength
        E = self.steel_pipe.elastic_modulus
        lambda_n = slenderness / math.pi * math.sqrt(fy / E)  # 正则化长细比

        if lambda_n <= 0.215:
            phi = 1 - alpha_1 * lambda_n**2
        else:
            phi = (1 / (2 * lambda_n**2)) * (
                (alpha_2 + alpha_3 * lambda_n + lambda_n**2) -
                math.sqrt((alpha_2 + alpha_3 * lambda_n + lambda_n**2)**2 - 4 * lambda_n**2)
            )

        return phi

    def check_axial_compression(self, axial_force: float) -> Tuple[bool, dict]:
        """
        轴心受压立杆稳定性验算
        依据JGJ130-2011 公式6.3.3-1

        N / (φ·A) ≤ f

        Args:
            axial_force: 轴向压力设计值 N (kN)

        Returns:
            (是否满足, 详细结果字典)
        """
        N = axial_force * 1000  # 转换为 N
        phi = self.get_stability_factor()
        A = self.steel_pipe.cross_section_area
        f = self.steel_pipe.yield_strength

        stress = N / (phi * A)
        ratio = stress / f

        result = {
            "axial_force_kN": axial_force,
            "stability_factor": phi,
            "cross_section_area_mm2": A,
            "design_strength_MPa": f,
            "calculated_stress_MPa": stress,
            "stress_ratio": ratio,
            "slenderness_ratio": self.slenderness_ratio,
            "effective_length_mm": self.effective_length,
            "allowable_force_kN": phi * A * f / 1000,
            "is_safe": ratio <= 1.0,
            "formula": "N/(φ·A) ≤ f",
        }

        return ratio <= 1.0, result

    def check_eccentric_compression(
        self,
        axial_force: float,
        moment: float,
        eccentricity: float = 0
    ) -> Tuple[bool, dict]:
        """
        偏心受压立杆稳定性验算
        依据JGJ130-2011 公式6.3.3-2

        N/(φ·A) + Mw/(W·(1-0.8·N/N_E')) ≤ f

        Args:
            axial_force: 轴向压力设计值 N (kN)
            moment: 弯矩设计值 Mw (kN·m)
            eccentricity: 偏心距 e (mm)

        Returns:
            (是否满足, 详细结果字典)
        """
        N = axial_force * 1000  # N
        Mw = moment * 1e6  # N·mm

        # 如果给定偏心距，计算偏心弯矩
        if eccentricity > 0 and moment == 0:
            Mw = N * eccentricity

        phi = self.get_stability_factor()
        A = self.steel_pipe.cross_section_area
        W = self.steel_pipe.section_modulus
        I = self.steel_pipe.moment_of_inertia
        f = self.steel_pipe.yield_strength
        E = self.steel_pipe.elastic_modulus
        l0 = self.effective_length

        # 欧拉临界力
        N_E_prime = math.pi**2 * E * I / (1.1 * l0**2)

        # 验算公式
        term1 = N / (phi * A)
        term2 = Mw / (W * (1 - 0.8 * N / N_E_prime)) if Mw > 0 else 0
        stress = term1 + term2
        ratio = stress / f

        result = {
            "axial_force_kN": axial_force,
            "moment_kNm": moment,
            "eccentricity_mm": eccentricity,
            "stability_factor": phi,
            "euler_critical_force_kN": N_E_prime / 1000,
            "term1_stress_MPa": term1,
            "term2_stress_MPa": term2,
            "total_stress_MPa": stress,
            "design_strength_MPa": f,
            "stress_ratio": ratio,
            "is_safe": ratio <= 1.0,
            "formula": "N/(φ·A) + Mw/(W·(1-0.8N/N'E)) ≤ f",
        }

        return ratio <= 1.0, result

    def calculate_allowable_load(self, safety_factor: float = 1.0) -> float:
        """
        计算立杆允许承载力 (kN)

        Args:
            safety_factor: 安全系数

        Returns:
            允许承载力 (kN)
        """
        phi = self.get_stability_factor()
        A = self.steel_pipe.cross_section_area
        f = self.steel_pipe.yield_strength

        return phi * A * f / 1000 / safety_factor

    def get_recommended_parameters(self, height: float) -> dict:
        """
        根据架体高度推荐步距和立杆间距
        依据JGJ130-2011 表6.3.3

        Args:
            height: 架体高度 (m)

        Returns:
            推荐参数字典
        """
        # 落地式脚手架参数推荐表
        if height <= 25:
            params = {
                "step_height_range": (1.2, 2.0),
                "column_spacing_la_range": (1.2, 1.8),
                "column_spacing_lb_range": (0.9, 1.5),
                "recommended_step": 1.5,
                "recommended_la": 1.5,
                "recommended_lb": 1.05,
            }
        elif height <= 50:
            params = {
                "step_height_range": (1.2, 1.8),
                "column_spacing_la_range": (1.2, 1.5),
                "column_spacing_lb_range": (0.9, 1.2),
                "recommended_step": 1.5,
                "recommended_la": 1.5,
                "recommended_lb": 1.05,
            }
        else:
            params = {
                "step_height_range": (1.2, 1.5),
                "column_spacing_la_range": (1.2, 1.5),
                "column_spacing_lb_range": (0.6, 0.9),
                "recommended_step": 1.2,
                "recommended_la": 1.2,
                "recommended_lb": 0.6,
            }

        params["height_m"] = height
        return params

    def generate_report(self, axial_force: float, moment: float = 0) -> str:
        """
        生成立杆稳定性计算报告

        Args:
            axial_force: 轴向力 (kN)
            moment: 弯矩 (kN·m)

        Returns:
            计算报告文本
        """
        report = []
        report.append("=" * 60)
        report.append("立杆稳定性计算书")
        report.append("=" * 60)

        report.append("\n一、计算参数")
        report.append("-" * 40)
        report.append(f"钢管规格: {self.steel_pipe}")
        report.append(f"截面积 A = {self.steel_pipe.cross_section_area:.2f} mm²")
        report.append(f"惯性矩 I = {self.steel_pipe.moment_of_inertia:.2f} mm⁴")
        report.append(f"截面模量 W = {self.steel_pipe.section_modulus:.2f} mm³")
        report.append(f"回转半径 i = {self.steel_pipe.radius_of_gyration:.2f} mm")
        report.append(f"步距 h = {self.step_height} m")
        report.append(f"纵距 la = {self.column_spacing_la} m")
        report.append(f"横距 lb = {self.column_spacing_lb} m")
        report.append(f"计算长度系数 μ = {self.effective_length_factor}")

        report.append("\n二、长细比计算")
        report.append("-" * 40)
        report.append(f"计算长度 l₀ = μ × h = {self.effective_length_factor} × {self.step_height*1000} = {self.effective_length:.2f} mm")
        report.append(f"长细比 λ = l₀/i = {self.effective_length:.2f}/{self.steel_pipe.radius_of_gyration:.2f} = {self.slenderness_ratio:.2f}")
        report.append(f"限值: λ ≤ 210, {'满足要求 ✓' if self.slenderness_ratio <= 210 else '不满足要求 ✗'}")

        report.append("\n三、稳定系数")
        report.append("-" * 40)
        phi = self.get_stability_factor()
        report.append(f"稳定系数 φ = {phi:.4f}")

        if moment == 0:
            # 轴心受压
            report.append("\n四、轴心受压稳定性验算")
            report.append("-" * 40)
            is_safe, result = self.check_axial_compression(axial_force)
            report.append(f"轴向力 N = {axial_force} kN")
            report.append(f"验算公式: {result['formula']}")
            report.append(f"计算应力 σ = N/(φ·A) = {axial_force*1000:.2f}/({phi:.4f}×{self.steel_pipe.cross_section_area:.2f})")
            report.append(f"         = {result['calculated_stress_MPa']:.2f} N/mm²")
            report.append(f"设计强度 f = {result['design_strength_MPa']} N/mm²")
            report.append(f"应力比 = {result['stress_ratio']:.3f}")
            report.append(f"结论: {'满足要求 ✓' if is_safe else '不满足要求 ✗'}")
        else:
            # 偏心受压
            report.append("\n四、偏心受压稳定性验算")
            report.append("-" * 40)
            is_safe, result = self.check_eccentric_compression(axial_force, moment)
            report.append(f"轴向力 N = {axial_force} kN")
            report.append(f"弯矩 Mw = {moment} kN·m")
            report.append(f"验算公式: {result['formula']}")
            report.append(f"欧拉临界力 N'E = {result['euler_critical_force_kN']:.2f} kN")
            report.append(f"轴压项 = {result['term1_stress_MPa']:.2f} N/mm²")
            report.append(f"弯矩项 = {result['term2_stress_MPa']:.2f} N/mm²")
            report.append(f"总应力 = {result['total_stress_MPa']:.2f} N/mm²")
            report.append(f"设计强度 f = {result['design_strength_MPa']} N/mm²")
            report.append(f"应力比 = {result['stress_ratio']:.3f}")
            report.append(f"结论: {'满足要求 ✓' if is_safe else '不满足要求 ✗'}")

        report.append("\n五、允许承载力")
        report.append("-" * 40)
        allowable = self.calculate_allowable_load()
        report.append(f"单根立杆允许承载力 = φ × A × f = {allowable:.2f} kN")

        report.append("\n" + "=" * 60)

        return "\n".join(report)
