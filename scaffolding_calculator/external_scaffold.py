"""
外墙落地式脚手架计算模块
依据JGJ130-2011 建筑施工扣件式钢管脚手架安全技术规范
"""

from dataclasses import dataclass
from typing import Tuple, Dict, List
import math

from .materials import (
    SteelPipe, Fastener, LoadParameters,
    PIPE_48_3, RIGHT_ANGLE_FASTENER, LOAD_FACTORS
)
from .pole_stability import PoleStabilityCalculator


@dataclass
class ExternalScaffoldCalculator:
    """
    外墙落地式脚手架计算器

    用于计算外墙作业脚手架，包括：
    - 纵向水平杆强度验算
    - 横向水平杆强度验算
    - 立杆稳定性验算
    - 连墙件计算
    - 扣件抗滑验算
    - 立杆地基承载力验算
    """
    # 架体尺寸
    height: float = 24.0              # 架体高度 (m)
    step_height: float = 1.8          # 步距 (m)
    span_la: float = 1.5              # 纵向间距 (m)
    span_lb: float = 1.05             # 横向间距 (m)

    # 构件
    pole_pipe: SteelPipe = None       # 立杆钢管
    ledger_pipe: SteelPipe = None     # 水平杆钢管
    fastener: Fastener = None         # 扣件

    # 作业层参数
    working_layers: int = 2           # 同时作业层数
    board_layers: int = 2             # 脚手板铺设层数

    # 荷载参数
    loads: LoadParameters = None

    # 连墙件布置
    wall_tie_span_h: float = 6.0      # 连墙件竖向间距 (m) (三步三跨)
    wall_tie_span_v: float = 4.5      # 连墙件横向间距 (m)

    def __post_init__(self):
        if self.pole_pipe is None:
            self.pole_pipe = PIPE_48_3
        if self.ledger_pipe is None:
            self.ledger_pipe = PIPE_48_3
        if self.fastener is None:
            self.fastener = RIGHT_ANGLE_FASTENER
        if self.loads is None:
            self.loads = LoadParameters()

    def calculate_loads(self) -> Dict[str, float]:
        """
        计算作用荷载

        Returns:
            荷载字典
        """
        # 恒荷载 (每米立杆)
        # 钢管自重
        G_pipe = self.pole_pipe.weight_per_meter * 10 / 1000  # kN/m
        # 脚手板等构配件
        G_board = 0.35  # kN/m² (每层)

        # 架体结构自重 (按立杆纵距计算)
        # 立杆 + 横杆 + 脚手板 + 栏杆 + 安全网等
        gk = 0.13 * self.height  # kN/m (简化计算)

        # 活荷载 (施工荷载)
        # 装修脚手架: 2.0 kN/m²
        # 结构脚手架: 3.0 kN/m²
        qk = self.loads.construction_load * self.span_la  # kN/m

        # 风荷载
        wk = self.loads.get_wind_load(self.height) * self.span_la  # kN/m

        return {
            "self_weight_per_meter": gk / self.height,  # 每米高度自重
            "total_self_weight": gk,
            "live_load": qk,
            "live_load_per_m2": self.loads.construction_load,
            "wind_load": wk,
            "wind_load_per_m2": self.loads.get_wind_load(self.height),
        }

    def check_longitudinal_ledger(self) -> Tuple[bool, Dict]:
        """
        纵向水平杆验算

        纵向水平杆按三跨连续梁计算，承受脚手板传来的荷载
        """
        loads = self.calculate_loads()
        L = self.span_la * 1000  # 跨度 (mm)

        # 荷载计算 (每米纵向水平杆)
        # 脚手板自重 + 施工活荷载
        board_weight = 0.35  # kN/m² (脚手板+护栏)
        live_load = self.loads.construction_load  # kN/m²

        # 线荷载 (受荷宽度为横向间距的一半)
        tributary_width = self.span_lb / 2
        q_k = (board_weight + live_load) * tributary_width  # kN/m
        q_d = (LOAD_FACTORS["permanent_unfavorable"] * board_weight +
               LOAD_FACTORS["variable"] * live_load) * tributary_width  # kN/m

        # 转换为 N/mm
        q = q_d * 1000 / 1000  # N/mm

        # 钢管参数
        W = self.ledger_pipe.section_modulus
        I = self.ledger_pipe.moment_of_inertia
        E = self.ledger_pipe.elastic_modulus
        f = self.ledger_pipe.yield_strength

        # 三跨连续梁
        M_max = 0.1 * q * L**2  # N·mm
        w_max = 0.677 * q_k * L**4 / (100 * E * I)  # mm (用标准值)

        # 验算
        sigma = M_max / W
        w_limit = min(L / 150, 10)

        bending_ok = sigma <= f
        deflection_ok = w_max <= w_limit

        result = {
            "span_mm": L,
            "line_load_kN_m": q_d,
            "max_moment_Nmm": M_max,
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

    def check_transverse_ledger(self) -> Tuple[bool, Dict]:
        """
        横向水平杆验算

        横向水平杆按简支梁计算，承受纵向水平杆传来的集中荷载
        """
        loads = self.calculate_loads()
        L = self.span_lb * 1000  # 跨度 (mm)

        # 集中荷载 (纵向水平杆传来)
        board_weight = 0.35  # kN/m²
        live_load = self.loads.construction_load

        # 纵向水平杆传来的反力作为集中荷载
        P_k = (board_weight + live_load) * self.span_la * self.span_lb / 2  # kN
        P_d = (LOAD_FACTORS["permanent_unfavorable"] * board_weight +
               LOAD_FACTORS["variable"] * live_load) * self.span_la * self.span_lb / 2  # kN

        P = P_d * 1000  # N

        # 钢管参数
        W = self.ledger_pipe.section_modulus
        I = self.ledger_pipe.moment_of_inertia
        E = self.ledger_pipe.elastic_modulus
        f = self.ledger_pipe.yield_strength

        # 简支梁跨中集中荷载
        M_max = P * L / 4  # N·mm
        w_max = P_k * 1000 * L**3 / (48 * E * I)  # mm (用标准值)

        # 验算
        sigma = M_max / W
        w_limit = min(L / 150, 10)

        bending_ok = sigma <= f
        deflection_ok = w_max <= w_limit

        result = {
            "span_mm": L,
            "concentrated_load_kN": P_d,
            "max_moment_Nmm": M_max,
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

    def check_pole_stability(self) -> Tuple[bool, Dict]:
        """
        立杆稳定性验算

        考虑风荷载作用下的组合工况
        """
        loads = self.calculate_loads()

        # 不组合风荷载时的立杆轴向力
        # 恒载 + 活载 (两个作业层)
        NG = loads["total_self_weight"]  # 架体自重
        NQ = loads["live_load_per_m2"] * self.span_la * self.span_lb * self.working_layers

        # 设计值
        N = LOAD_FACTORS["permanent_unfavorable"] * NG + LOAD_FACTORS["variable"] * NQ

        # 风荷载产生的附加轴力和弯矩
        wk = self.loads.get_wind_load(self.height)
        Mw = 0.9 * wk * self.span_la * self.step_height**2 / 10  # kN·m (弯矩简化)

        # 组合风荷载时的轴力 (可取0.9系数组合)
        N_wind = 0.9 * N + LOAD_FACTORS["wind"] * 0

        # 使用立杆稳定性计算器
        calculator = PoleStabilityCalculator(
            steel_pipe=self.pole_pipe,
            step_height=self.step_height,
            column_spacing_la=self.span_la,
            column_spacing_lb=self.span_lb,
        )

        # 不组合风荷载
        is_safe_no_wind, result_no_wind = calculator.check_axial_compression(N)

        # 组合风荷载
        is_safe_wind, result_wind = calculator.check_eccentric_compression(N, Mw)

        # 取最不利
        is_safe = is_safe_no_wind and is_safe_wind

        result = {
            "axial_force_no_wind_kN": N,
            "axial_force_with_wind_kN": N_wind,
            "wind_moment_kNm": Mw,
            "no_wind_check": result_no_wind,
            "with_wind_check": result_wind,
            "slenderness_ratio": calculator.slenderness_ratio,
            "allowable_force_kN": calculator.calculate_allowable_load(),
            "is_safe": is_safe,
        }

        return is_safe, result

    def check_wall_tie(self) -> Tuple[bool, Dict]:
        """
        连墙件验算

        计算连墙件承受的风荷载和约束力
        """
        # 连墙件承担面积
        Aw = self.wall_tie_span_h * self.wall_tie_span_v  # m²

        # 风荷载标准值
        wk = self.loads.get_wind_load(self.height)  # kN/m²

        # 风荷载产生的连墙件轴向力
        Nwk = 1.4 * wk * Aw  # kN (设计值)

        # 连墙件约束脚手架平面外变形产生的力
        No = 3.0  # kN (双排架取3kN)

        # 连墙件轴向力设计值
        Nl = Nwk + No  # kN

        # 连墙件采用钢管，按压杆稳定验算
        # 假设连墙件长度0.5m
        tie_length = 0.5  # m
        calculator = PoleStabilityCalculator(
            steel_pipe=self.pole_pipe,
            step_height=tie_length,
            effective_length_factor=1.0,
        )

        allowable = calculator.calculate_allowable_load()
        is_safe = Nl <= allowable

        result = {
            "wall_tie_area_m2": Aw,
            "wind_load_kPa": wk,
            "wind_force_kN": Nwk,
            "constraint_force_kN": No,
            "total_force_kN": Nl,
            "allowable_force_kN": allowable,
            "force_ratio": Nl / allowable,
            "is_safe": is_safe,
        }

        return is_safe, result

    def check_fastener_slip(self) -> Tuple[bool, Dict]:
        """
        扣件抗滑验算

        验算立杆与横向水平杆连接扣件的抗滑承载力
        """
        loads = self.calculate_loads()

        # 扣件承受的竖向力 (传递到单个扣件的荷载)
        # 一般取最大反力
        R = (loads["live_load_per_m2"] * self.span_la * self.span_lb / 2 +
             0.35 * self.span_la * self.span_lb / 2)  # kN

        R_design = (LOAD_FACTORS["permanent_unfavorable"] * 0.35 +
                    LOAD_FACTORS["variable"] * loads["live_load_per_m2"]) * self.span_la * self.span_lb / 2

        # 单扣件抗滑承载力
        Rc = self.fastener.slip_resistance

        is_safe = R_design <= Rc
        ratio = R_design / Rc

        # 是否需要双扣件
        need_double = R_design > Rc

        result = {
            "vertical_force_kN": R_design,
            "single_fastener_capacity_kN": Rc,
            "double_fastener_capacity_kN": self.fastener.double_slip_resistance,
            "force_ratio": ratio,
            "need_double_fastener": need_double,
            "is_safe": is_safe or (need_double and R_design <= self.fastener.double_slip_resistance),
        }

        return result["is_safe"], result

    def check_foundation(self, bearing_capacity: float = 120) -> Tuple[bool, Dict]:
        """
        地基承载力验算

        Args:
            bearing_capacity: 地基承载力特征值 (kPa)
        """
        loads = self.calculate_loads()

        # 立杆基础反力
        N = loads["total_self_weight"] + loads["live_load_per_m2"] * self.span_la * self.span_lb * self.working_layers
        N_design = N * 1.2  # 考虑荷载分项系数

        # 底座及垫板面积 (假设使用200×200垫板)
        base_area = 0.04  # m² (200mm × 200mm)

        # 基础底面压力
        p = N_design / base_area  # kPa

        is_safe = p <= bearing_capacity

        result = {
            "base_reaction_kN": N_design,
            "base_area_m2": base_area,
            "foundation_pressure_kPa": p,
            "bearing_capacity_kPa": bearing_capacity,
            "pressure_ratio": p / bearing_capacity,
            "is_safe": is_safe,
            "recommended_base_size": math.sqrt(N_design / bearing_capacity) * 1000,  # mm
        }

        return is_safe, result

    def check_all(self, bearing_capacity: float = 120) -> Dict:
        """
        执行所有验算

        Args:
            bearing_capacity: 地基承载力特征值 (kPa)
        """
        long_ok, long_result = self.check_longitudinal_ledger()
        trans_ok, trans_result = self.check_transverse_ledger()
        pole_ok, pole_result = self.check_pole_stability()
        tie_ok, tie_result = self.check_wall_tie()
        fastener_ok, fastener_result = self.check_fastener_slip()
        found_ok, found_result = self.check_foundation(bearing_capacity)

        all_ok = long_ok and trans_ok and pole_ok and tie_ok and fastener_ok and found_ok

        return {
            "longitudinal_ledger": {"is_safe": long_ok, "details": long_result},
            "transverse_ledger": {"is_safe": trans_ok, "details": trans_result},
            "pole_stability": {"is_safe": pole_ok, "details": pole_result},
            "wall_tie": {"is_safe": tie_ok, "details": tie_result},
            "fastener_slip": {"is_safe": fastener_ok, "details": fastener_result},
            "foundation": {"is_safe": found_ok, "details": found_result},
            "overall_safe": all_ok,
        }

    def generate_report(self, bearing_capacity: float = 120) -> str:
        """
        生成完整的外墙脚手架计算报告
        """
        results = self.check_all(bearing_capacity)
        loads = self.calculate_loads()

        report = []
        report.append("=" * 70)
        report.append("外墙落地式脚手架稳定性计算书")
        report.append("依据规范: JGJ130-2011《建筑施工扣件式钢管脚手架安全技术规范》")
        report.append("=" * 70)

        # 一、工程概况
        report.append("\n一、工程概况及计算参数")
        report.append("-" * 50)
        report.append(f"脚手架类型: 双排落地式脚手架")
        report.append(f"搭设高度: {self.height} m")
        report.append(f"立杆纵距 la: {self.span_la} m")
        report.append(f"立杆横距 lb: {self.span_lb} m")
        report.append(f"步距: {self.step_height} m")
        report.append(f"立杆钢管: {self.pole_pipe}")
        report.append(f"水平杆钢管: {self.ledger_pipe}")
        report.append(f"连墙件间距: {self.wall_tie_span_h}m(竖向) × {self.wall_tie_span_v}m(横向)")
        report.append(f"同时作业层数: {self.working_layers} 层")

        # 二、荷载计算
        report.append("\n二、荷载计算")
        report.append("-" * 50)
        report.append(f"架体自重: {loads['total_self_weight']:.2f} kN")
        report.append(f"施工活荷载: {loads['live_load_per_m2']:.2f} kN/m²")
        report.append(f"风荷载 (H={self.height}m): {loads['wind_load_per_m2']:.3f} kN/m²")

        # 三、纵向水平杆验算
        report.append("\n三、纵向水平杆验算")
        report.append("-" * 50)
        lr = results["longitudinal_ledger"]["details"]
        report.append(f"计算跨度: {lr['span_mm']} mm")
        report.append(f"线荷载: {lr['line_load_kN_m']:.3f} kN/m")
        report.append(f"抗弯验算: σ = {lr['bending_stress_MPa']:.2f} MPa ≤ f = {lr['design_strength_MPa']} MPa")
        report.append(f"  应力比: {lr['bending_ratio']:.3f} {'✓' if lr['bending_ok'] else '✗'}")
        report.append(f"挠度验算: w = {lr['max_deflection_mm']:.2f} mm ≤ [w] = {lr['deflection_limit_mm']:.2f} mm")
        report.append(f"  挠度比: {lr['deflection_ratio']:.3f} {'✓' if lr['deflection_ok'] else '✗'}")

        # 四、横向水平杆验算
        report.append("\n四、横向水平杆验算")
        report.append("-" * 50)
        tr = results["transverse_ledger"]["details"]
        report.append(f"计算跨度: {tr['span_mm']} mm")
        report.append(f"集中荷载: {tr['concentrated_load_kN']:.3f} kN")
        report.append(f"抗弯验算: σ = {tr['bending_stress_MPa']:.2f} MPa ≤ f = {tr['design_strength_MPa']} MPa")
        report.append(f"  应力比: {tr['bending_ratio']:.3f} {'✓' if tr['bending_ok'] else '✗'}")
        report.append(f"挠度验算: w = {tr['max_deflection_mm']:.2f} mm ≤ [w] = {tr['deflection_limit_mm']:.2f} mm")
        report.append(f"  挠度比: {tr['deflection_ratio']:.3f} {'✓' if tr['deflection_ok'] else '✗'}")

        # 五、立杆稳定性验算
        report.append("\n五、立杆稳定性验算")
        report.append("-" * 50)
        pr = results["pole_stability"]["details"]
        nw = pr["no_wind_check"]
        report.append(f"长细比: λ = {pr['slenderness_ratio']:.2f} ≤ 210 {'✓' if pr['slenderness_ratio'] <= 210 else '✗'}")
        report.append(f"\n(1) 不组合风荷载:")
        report.append(f"  轴向力 N = {pr['axial_force_no_wind_kN']:.2f} kN")
        report.append(f"  应力比: {nw['stress_ratio']:.3f} {'✓' if nw['is_safe'] else '✗'}")
        if pr["with_wind_check"]["stress_ratio"] > 0:
            ww = pr["with_wind_check"]
            report.append(f"\n(2) 组合风荷载:")
            report.append(f"  风弯矩 Mw = {pr['wind_moment_kNm']:.4f} kN·m")
            report.append(f"  应力比: {ww['stress_ratio']:.3f} {'✓' if ww['is_safe'] else '✗'}")
        report.append(f"\n单根立杆允许承载力: {pr['allowable_force_kN']:.2f} kN")

        # 六、连墙件验算
        report.append("\n六、连墙件验算")
        report.append("-" * 50)
        wr = results["wall_tie"]["details"]
        report.append(f"连墙件承担面积: {wr['wall_tie_area_m2']:.2f} m²")
        report.append(f"风荷载产生轴力: {wr['wind_force_kN']:.2f} kN")
        report.append(f"约束力: {wr['constraint_force_kN']:.2f} kN")
        report.append(f"连墙件轴力设计值: {wr['total_force_kN']:.2f} kN")
        report.append(f"允许承载力: {wr['allowable_force_kN']:.2f} kN")
        report.append(f"应力比: {wr['force_ratio']:.3f} {'✓' if wr['is_safe'] else '✗'}")

        # 七、扣件抗滑验算
        report.append("\n七、扣件抗滑验算")
        report.append("-" * 50)
        fr = results["fastener_slip"]["details"]
        report.append(f"扣件承受竖向力: {fr['vertical_force_kN']:.2f} kN")
        report.append(f"单扣件抗滑承载力: {fr['single_fastener_capacity_kN']:.2f} kN")
        report.append(f"应力比: {fr['force_ratio']:.3f}")
        if fr["need_double_fastener"]:
            report.append(f"需采用双扣件, 双扣件承载力: {fr['double_fastener_capacity_kN']:.2f} kN {'✓' if fr['is_safe'] else '✗'}")
        else:
            report.append(f"单扣件满足要求 ✓")

        # 八、地基承载力验算
        report.append("\n八、地基承载力验算")
        report.append("-" * 50)
        gr = results["foundation"]["details"]
        report.append(f"立杆基础反力: {gr['base_reaction_kN']:.2f} kN")
        report.append(f"底座面积: {gr['base_area_m2']*1e6:.0f} mm² ({math.sqrt(gr['base_area_m2'])*1000:.0f}×{math.sqrt(gr['base_area_m2'])*1000:.0f})")
        report.append(f"地基压力: {gr['foundation_pressure_kPa']:.2f} kPa")
        report.append(f"地基承载力: {gr['bearing_capacity_kPa']:.2f} kPa")
        report.append(f"压力比: {gr['pressure_ratio']:.3f} {'✓' if gr['is_safe'] else '✗'}")
        if not gr["is_safe"]:
            report.append(f"建议垫板尺寸: ≥ {gr['recommended_base_size']:.0f}×{gr['recommended_base_size']:.0f} mm")

        # 九、结论
        report.append("\n" + "=" * 70)
        report.append("九、计算结论")
        report.append("=" * 70)
        if results["overall_safe"]:
            report.append("本外墙脚手架各项验算均满足规范要求，设计安全可靠。")
        else:
            report.append("本外墙脚手架存在以下不满足要求的项目：")
            if not results["longitudinal_ledger"]["is_safe"]:
                report.append("  - 纵向水平杆验算不满足要求")
            if not results["transverse_ledger"]["is_safe"]:
                report.append("  - 横向水平杆验算不满足要求")
            if not results["pole_stability"]["is_safe"]:
                report.append("  - 立杆稳定性验算不满足要求")
            if not results["wall_tie"]["is_safe"]:
                report.append("  - 连墙件验算不满足要求")
            if not results["fastener_slip"]["is_safe"]:
                report.append("  - 扣件抗滑验算不满足要求")
            if not results["foundation"]["is_safe"]:
                report.append("  - 地基承载力验算不满足要求")
            report.append("请调整设计参数后重新计算。")

        report.append("\n" + "=" * 70)

        return "\n".join(report)
