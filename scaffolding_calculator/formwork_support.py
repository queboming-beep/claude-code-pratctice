"""
模板支撑体系计算模块
依据JGJ162-2008 建筑施工模板安全技术规范
"""

from dataclasses import dataclass, field
from typing import Tuple, List, Dict
import math

from .materials import (
    SteelPipe, WoodBoard, LoadParameters,
    PIPE_48_3, PLYWOOD_18, TIMBER_50x100, LOAD_FACTORS
)
from .pole_stability import PoleStabilityCalculator


@dataclass
class FormworkSupportCalculator:
    """
    模板支撑体系计算器

    用于计算楼板/梁模板支撑系统，包括：
    - 面板强度和刚度验算
    - 次楞（小梁）强度和刚度验算
    - 主楞（主梁）强度和刚度验算
    - 支撑立杆稳定性验算
    """
    # 结构参数
    slab_thickness: float = 0.15       # 楼板厚度 (m)
    pour_height: float = 3.0           # 层高/浇筑高度 (m)

    # 模板系统
    panel: WoodBoard = None            # 模板面板
    secondary_beam: WoodBoard = None   # 次楞（小梁）
    primary_beam: SteelPipe = None     # 主楞（可用钢管或木方）

    # 布置参数
    secondary_beam_spacing: float = 0.3   # 次楞间距 (m)
    primary_beam_spacing: float = 0.9     # 主楞间距 (m)
    support_spacing_x: float = 0.9        # 立杆纵向间距 (m)
    support_spacing_y: float = 0.9        # 立杆横向间距 (m)
    step_height: float = 1.5              # 步距 (m)

    # 荷载参数
    loads: LoadParameters = None

    def __post_init__(self):
        if self.panel is None:
            self.panel = PLYWOOD_18
        if self.secondary_beam is None:
            self.secondary_beam = TIMBER_50x100
        if self.primary_beam is None:
            self.primary_beam = PIPE_48_3
        if self.loads is None:
            self.loads = LoadParameters()

    def calculate_loads(self) -> Dict[str, float]:
        """
        计算作用在模板上的荷载

        Returns:
            荷载字典 (kN/m² 或 kN/m)
        """
        # 恒荷载
        G1 = self.loads.formwork_weight  # 模板自重
        G2 = (self.loads.concrete_density + self.loads.reinforcement_density) * self.slab_thickness  # 新浇混凝土

        # 活荷载
        Q1 = self.loads.construction_load  # 施工荷载

        # 标准值组合
        qk = G1 + G2 + Q1

        # 设计值组合 (强度验算)
        q_strength = (LOAD_FACTORS["permanent_unfavorable"] * (G1 + G2) +
                      LOAD_FACTORS["variable"] * Q1)

        # 设计值组合 (刚度验算用标准值)
        q_deflection = qk

        return {
            "formwork_weight": G1,
            "concrete_load": G2,
            "construction_load": Q1,
            "total_standard": qk,
            "total_design": q_strength,
            "total_deflection": q_deflection,
        }

    def check_panel(self) -> Tuple[bool, Dict]:
        """
        面板验算（强度、刚度）

        模板面板按多跨连续梁计算，跨度为次楞间距
        """
        loads = self.calculate_loads()
        L = self.secondary_beam_spacing * 1000  # 跨度 (mm)
        b = 1000  # 计算宽度 (mm)

        # 均布荷载 (N/mm)
        # 1 kN/m² × 1m宽度 = 1 kN/m = 1 N/mm
        q_strength = loads["total_design"] * (b / 1000)  # N/mm
        q_deflection = loads["total_deflection"] * (b / 1000)  # N/mm

        # 面板参数 (1m宽度)
        t = self.panel.thickness
        I = b * t**3 / 12  # mm⁴
        W = b * t**2 / 6   # mm³
        E = self.panel.elastic_modulus

        # 三跨连续梁计算（取最不利）
        # 最大弯矩 M = 0.1 * q * L²
        M_max = 0.1 * q_strength * L**2  # N·mm

        # 最大剪力 V = 0.6 * q * L
        V_max = 0.6 * q_strength * L  # N

        # 最大挠度 w = 0.677 * q * L⁴ / (100 * E * I)
        w_max = 0.677 * q_deflection * L**4 / (100 * E * I)  # mm

        # 强度验算
        sigma = M_max / W  # 弯曲应力
        tau = 3 * V_max / (2 * b * t)  # 剪应力

        # 刚度验算
        w_limit = min(L / 250, 1.5)  # 挠度限值

        # 判定
        bending_ok = sigma <= self.panel.bending_strength
        shear_ok = tau <= self.panel.shear_strength
        deflection_ok = w_max <= w_limit

        result = {
            "span_mm": L,
            "load_design_kPa": loads["total_design"],
            "max_moment_Nmm": M_max,
            "max_shear_N": V_max,
            "max_deflection_mm": w_max,
            "bending_stress_MPa": sigma,
            "shear_stress_MPa": tau,
            "bending_strength_MPa": self.panel.bending_strength,
            "shear_strength_MPa": self.panel.shear_strength,
            "deflection_limit_mm": w_limit,
            "bending_ratio": sigma / self.panel.bending_strength,
            "shear_ratio": tau / self.panel.shear_strength,
            "deflection_ratio": w_max / w_limit,
            "bending_ok": bending_ok,
            "shear_ok": shear_ok,
            "deflection_ok": deflection_ok,
            "is_safe": bending_ok and shear_ok and deflection_ok,
        }

        return result["is_safe"], result

    def check_secondary_beam(self) -> Tuple[bool, Dict]:
        """
        次楞（小梁）验算

        次楞按多跨连续梁计算，跨度为主楞间距，荷载为面板传来的线荷载
        """
        loads = self.calculate_loads()
        L = self.primary_beam_spacing * 1000  # 跨度 (mm)
        tributary_width = self.secondary_beam_spacing * 1000  # 受荷宽度 (mm)

        # 线荷载 (N/mm)
        # 1 kN/m² × 0.3m宽度 = 0.3 kN/m = 0.3 N/mm
        q_strength = loads["total_design"] * (tributary_width / 1000)  # N/mm
        q_deflection = loads["total_deflection"] * (tributary_width / 1000)  # N/mm

        # 次楞参数
        b = self.secondary_beam.thickness  # 宽
        h = self.secondary_beam.height     # 高
        I = b * h**3 / 12
        W = b * h**2 / 6
        E = self.secondary_beam.elastic_modulus

        # 三跨连续梁
        M_max = 0.1 * q_strength * L**2
        V_max = 0.6 * q_strength * L
        w_max = 0.677 * q_deflection * L**4 / (100 * E * I)

        # 验算
        sigma = M_max / W
        tau = 3 * V_max / (2 * b * h)
        w_limit = min(L / 250, 1.5)

        bending_ok = sigma <= self.secondary_beam.bending_strength
        shear_ok = tau <= self.secondary_beam.shear_strength
        deflection_ok = w_max <= w_limit

        result = {
            "span_mm": L,
            "tributary_width_mm": tributary_width,
            "line_load_N_per_mm": q_strength,
            "max_moment_Nmm": M_max,
            "max_shear_N": V_max,
            "max_deflection_mm": w_max,
            "bending_stress_MPa": sigma,
            "shear_stress_MPa": tau,
            "deflection_limit_mm": w_limit,
            "bending_ratio": sigma / self.secondary_beam.bending_strength,
            "shear_ratio": tau / self.secondary_beam.shear_strength,
            "deflection_ratio": w_max / w_limit,
            "bending_ok": bending_ok,
            "shear_ok": shear_ok,
            "deflection_ok": deflection_ok,
            "is_safe": bending_ok and shear_ok and deflection_ok,
        }

        return result["is_safe"], result

    def check_primary_beam(self) -> Tuple[bool, Dict]:
        """
        主楞（钢管）验算

        主楞承受次楞传来的集中荷载，简化为均布荷载计算
        """
        loads = self.calculate_loads()
        L = self.support_spacing_x * 1000  # 跨度 (mm)
        tributary_width = self.primary_beam_spacing * 1000  # 受荷宽度 (mm)

        # 等效线荷载 (N/mm)
        # 1 kN/m² × 0.9m宽度 = 0.9 kN/m = 0.9 N/mm
        q_strength = loads["total_design"] * (tributary_width / 1000)  # N/mm
        q_deflection = loads["total_deflection"] * (tributary_width / 1000)  # N/mm

        # 钢管参数
        I = self.primary_beam.moment_of_inertia
        W = self.primary_beam.section_modulus
        E = self.primary_beam.elastic_modulus
        f = self.primary_beam.yield_strength

        # 简支梁计算
        M_max = q_strength * L**2 / 8
        V_max = q_strength * L / 2
        w_max = 5 * q_deflection * L**4 / (384 * E * I)

        # 验算
        sigma = M_max / W
        w_limit = min(L / 150, 10)

        bending_ok = sigma <= f
        deflection_ok = w_max <= w_limit

        result = {
            "span_mm": L,
            "line_load_N_per_mm": q_strength,
            "max_moment_Nmm": M_max,
            "max_shear_N": V_max,
            "max_deflection_mm": w_max,
            "bending_stress_MPa": sigma,
            "design_strength_MPa": f,
            "deflection_limit_mm": w_limit,
            "bending_ratio": sigma / f,
            "deflection_ratio": w_max / w_limit,
            "bending_ok": bending_ok,
            "deflection_ok": deflection_ok,
            "is_safe": bending_ok and deflection_ok,
        }

        return result["is_safe"], result

    def check_support_pole(self) -> Tuple[bool, Dict]:
        """
        立杆稳定性验算
        """
        loads = self.calculate_loads()

        # 单根立杆承担的荷载面积
        tributary_area = self.support_spacing_x * self.support_spacing_y  # m²

        # 轴向力 (kN)
        # 包括：模板及支架自重 + 新浇混凝土 + 施工荷载
        N = loads["total_design"] * tributary_area

        # 支架自重附加
        pole_weight = self.primary_beam.weight_per_meter * self.pour_height * 1.2  # kN
        N += pole_weight * 0.01  # 转换单位

        # 使用立杆稳定性计算器
        calculator = PoleStabilityCalculator(
            steel_pipe=self.primary_beam,
            step_height=self.step_height,
            column_spacing_la=self.support_spacing_x,
            column_spacing_lb=self.support_spacing_y,
        )

        is_safe, pole_result = calculator.check_axial_compression(N)

        result = {
            "tributary_area_m2": tributary_area,
            "axial_force_kN": N,
            "pole_calculation": pole_result,
            "is_safe": is_safe,
        }

        return is_safe, result

    def check_all(self) -> Dict:
        """
        执行所有验算

        Returns:
            所有验算结果的汇总
        """
        panel_ok, panel_result = self.check_panel()
        secondary_ok, secondary_result = self.check_secondary_beam()
        primary_ok, primary_result = self.check_primary_beam()
        pole_ok, pole_result = self.check_support_pole()

        all_ok = panel_ok and secondary_ok and primary_ok and pole_ok

        return {
            "panel": {"is_safe": panel_ok, "details": panel_result},
            "secondary_beam": {"is_safe": secondary_ok, "details": secondary_result},
            "primary_beam": {"is_safe": primary_ok, "details": primary_result},
            "support_pole": {"is_safe": pole_ok, "details": pole_result},
            "overall_safe": all_ok,
        }

    def generate_report(self) -> str:
        """
        生成完整的模板支撑体系计算报告
        """
        results = self.check_all()
        loads = self.calculate_loads()

        report = []
        report.append("=" * 70)
        report.append("模板支撑体系稳定性计算书")
        report.append("依据规范: JGJ162-2008《建筑施工模板安全技术规范》")
        report.append("=" * 70)

        # 一、工程概况
        report.append("\n一、工程概况及计算参数")
        report.append("-" * 50)
        report.append(f"楼板厚度: {self.slab_thickness*1000} mm")
        report.append(f"层高(浇筑高度): {self.pour_height} m")
        report.append(f"面板: {self.panel.wood_type} 厚{self.panel.thickness}mm")
        report.append(f"次楞: 方木 {self.secondary_beam.thickness}×{self.secondary_beam.height}mm @ {self.secondary_beam_spacing*1000}mm")
        report.append(f"主楞: {self.primary_beam} @ {self.primary_beam_spacing*1000}mm")
        report.append(f"立杆间距: {self.support_spacing_x}m × {self.support_spacing_y}m")
        report.append(f"步距: {self.step_height}m")

        # 二、荷载计算
        report.append("\n二、荷载计算")
        report.append("-" * 50)
        report.append(f"模板自重: {loads['formwork_weight']:.2f} kN/m²")
        report.append(f"新浇混凝土: {loads['concrete_load']:.2f} kN/m²")
        report.append(f"施工荷载: {loads['construction_load']:.2f} kN/m²")
        report.append(f"荷载标准值合计: {loads['total_standard']:.2f} kN/m²")
        report.append(f"荷载设计值合计: {loads['total_design']:.2f} kN/m²")
        report.append(f"  (恒载×1.2 + 活载×1.4)")

        # 三、面板验算
        report.append("\n三、面板验算")
        report.append("-" * 50)
        pr = results["panel"]["details"]
        report.append(f"计算跨度: {pr['span_mm']} mm")
        report.append(f"抗弯验算: σ = {pr['bending_stress_MPa']:.2f} MPa ≤ [σ] = {pr['bending_strength_MPa']} MPa")
        report.append(f"  应力比: {pr['bending_ratio']:.3f} {'✓' if pr['bending_ok'] else '✗'}")
        report.append(f"抗剪验算: τ = {pr['shear_stress_MPa']:.2f} MPa ≤ [τ] = {pr['shear_strength_MPa']} MPa")
        report.append(f"  应力比: {pr['shear_ratio']:.3f} {'✓' if pr['shear_ok'] else '✗'}")
        report.append(f"挠度验算: w = {pr['max_deflection_mm']:.2f} mm ≤ [w] = {pr['deflection_limit_mm']:.2f} mm")
        report.append(f"  挠度比: {pr['deflection_ratio']:.3f} {'✓' if pr['deflection_ok'] else '✗'}")
        report.append(f"面板验算结论: {'满足要求 ✓' if results['panel']['is_safe'] else '不满足要求 ✗'}")

        # 四、次楞验算
        report.append("\n四、次楞（小梁）验算")
        report.append("-" * 50)
        sr = results["secondary_beam"]["details"]
        report.append(f"计算跨度: {sr['span_mm']} mm")
        report.append(f"受荷宽度: {sr['tributary_width_mm']} mm")
        report.append(f"抗弯验算: σ = {sr['bending_stress_MPa']:.2f} MPa ≤ [σ] = {self.secondary_beam.bending_strength} MPa")
        report.append(f"  应力比: {sr['bending_ratio']:.3f} {'✓' if sr['bending_ok'] else '✗'}")
        report.append(f"抗剪验算: τ = {sr['shear_stress_MPa']:.2f} MPa ≤ [τ] = {self.secondary_beam.shear_strength} MPa")
        report.append(f"  应力比: {sr['shear_ratio']:.3f} {'✓' if sr['shear_ok'] else '✗'}")
        report.append(f"挠度验算: w = {sr['max_deflection_mm']:.2f} mm ≤ [w] = {sr['deflection_limit_mm']:.2f} mm")
        report.append(f"  挠度比: {sr['deflection_ratio']:.3f} {'✓' if sr['deflection_ok'] else '✗'}")
        report.append(f"次楞验算结论: {'满足要求 ✓' if results['secondary_beam']['is_safe'] else '不满足要求 ✗'}")

        # 五、主楞验算
        report.append("\n五、主楞（主梁）验算")
        report.append("-" * 50)
        mr = results["primary_beam"]["details"]
        report.append(f"计算跨度: {mr['span_mm']} mm")
        report.append(f"抗弯验算: σ = {mr['bending_stress_MPa']:.2f} MPa ≤ f = {mr['design_strength_MPa']} MPa")
        report.append(f"  应力比: {mr['bending_ratio']:.3f} {'✓' if mr['bending_ok'] else '✗'}")
        report.append(f"挠度验算: w = {mr['max_deflection_mm']:.2f} mm ≤ [w] = {mr['deflection_limit_mm']:.2f} mm")
        report.append(f"  挠度比: {mr['deflection_ratio']:.3f} {'✓' if mr['deflection_ok'] else '✗'}")
        report.append(f"主楞验算结论: {'满足要求 ✓' if results['primary_beam']['is_safe'] else '不满足要求 ✗'}")

        # 六、立杆稳定性验算
        report.append("\n六、立杆稳定性验算")
        report.append("-" * 50)
        pr_pole = results["support_pole"]["details"]
        pc = pr_pole["pole_calculation"]
        report.append(f"立杆承担面积: {pr_pole['tributary_area_m2']:.2f} m²")
        report.append(f"轴向力 N: {pr_pole['axial_force_kN']:.2f} kN")
        report.append(f"长细比 λ: {pc['slenderness_ratio']:.2f} ≤ 210 {'✓' if pc['slenderness_ratio'] <= 210 else '✗'}")
        report.append(f"稳定系数 φ: {pc['stability_factor']:.4f}")
        report.append(f"计算应力: {pc['calculated_stress_MPa']:.2f} MPa")
        report.append(f"设计强度: {pc['design_strength_MPa']} MPa")
        report.append(f"应力比: {pc['stress_ratio']:.3f} {'✓' if pc['is_safe'] else '✗'}")
        report.append(f"允许承载力: {pc['allowable_force_kN']:.2f} kN")
        report.append(f"立杆稳定性验算结论: {'满足要求 ✓' if results['support_pole']['is_safe'] else '不满足要求 ✗'}")

        # 七、结论
        report.append("\n" + "=" * 70)
        report.append("七、计算结论")
        report.append("=" * 70)
        if results["overall_safe"]:
            report.append("本模板支撑体系各项验算均满足规范要求，设计安全可靠。")
        else:
            report.append("本模板支撑体系存在以下不满足要求的项目：")
            if not results["panel"]["is_safe"]:
                report.append("  - 面板验算不满足要求")
            if not results["secondary_beam"]["is_safe"]:
                report.append("  - 次楞验算不满足要求")
            if not results["primary_beam"]["is_safe"]:
                report.append("  - 主楞验算不满足要求")
            if not results["support_pole"]["is_safe"]:
                report.append("  - 立杆稳定性验算不满足要求")
            report.append("请调整设计参数后重新计算。")

        report.append("\n" + "=" * 70)

        return "\n".join(report)
