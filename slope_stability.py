"""
边坡稳定性分析计算程序
Slope Stability Analysis Calculator

实现方法：简化毕肖普法（Simplified Bishop Method）
应用场景：岩土工程边坡稳定性评估

Author: Claude
Date: 2026-02-05
"""

import math
from dataclasses import dataclass
from typing import List, Tuple, Optional


@dataclass
class SoilLayer:
    """土层参数类"""
    name: str           # 土层名称
    cohesion: float     # 粘聚力 c (kPa)
    friction_angle: float  # 内摩擦角 φ (度)
    unit_weight: float  # 天然重度 γ (kN/m³)
    sat_unit_weight: float  # 饱和重度 γsat (kN/m³)


@dataclass
class Slice:
    """土条参数类"""
    width: float        # 土条宽度 b (m)
    height: float       # 土条平均高度 h (m)
    base_angle: float   # 土条底部倾角 α (度)
    cohesion: float     # 土条底部粘聚力 c (kPa)
    friction_angle: float  # 土条底部内摩擦角 φ (度)
    unit_weight: float  # 土条重度 γ (kN/m³)
    pore_pressure: float = 0.0  # 孔隙水压力 u (kPa)


class SlopeStabilityAnalyzer:
    """
    边坡稳定性分析器

    采用简化毕肖普法计算边坡安全系数

    简化毕肖普法公式:
    Fs = Σ[c'·b + (W - u·b)tanφ'] / mα / Σ(W·sinα)

    其中: mα = cosα + (tanφ'·sinα)/Fs
    """

    def __init__(self, slices: List[Slice], tolerance: float = 0.001, max_iterations: int = 100):
        """
        初始化分析器

        Args:
            slices: 土条列表
            tolerance: 迭代收敛容差
            max_iterations: 最大迭代次数
        """
        self.slices = slices
        self.tolerance = tolerance
        self.max_iterations = max_iterations

    def calculate_slice_weight(self, slice_obj: Slice) -> float:
        """
        计算土条重量

        Args:
            slice_obj: 土条对象

        Returns:
            土条重量 W (kN/m)
        """
        return slice_obj.unit_weight * slice_obj.width * slice_obj.height

    def calculate_m_alpha(self, slice_obj: Slice, fs: float) -> float:
        """
        计算mα系数

        Args:
            slice_obj: 土条对象
            fs: 当前安全系数估计值

        Returns:
            mα系数
        """
        alpha_rad = math.radians(slice_obj.base_angle)
        phi_rad = math.radians(slice_obj.friction_angle)

        m_alpha = math.cos(alpha_rad) + (math.tan(phi_rad) * math.sin(alpha_rad)) / fs

        # 防止mα过小导致数值不稳定
        return max(m_alpha, 0.2)

    def bishop_iteration(self, fs_estimate: float) -> float:
        """
        执行一次Bishop迭代计算

        Args:
            fs_estimate: 安全系数估计值

        Returns:
            新的安全系数计算值
        """
        numerator = 0.0  # 分子求和
        denominator = 0.0  # 分母求和

        for slice_obj in self.slices:
            # 计算土条重量
            W = self.calculate_slice_weight(slice_obj)

            # 转换角度为弧度
            alpha_rad = math.radians(slice_obj.base_angle)
            phi_rad = math.radians(slice_obj.friction_angle)

            # 计算mα
            m_alpha = self.calculate_m_alpha(slice_obj, fs_estimate)

            # 计算有效法向力分量
            # N' = (W - u·b) / mα
            effective_normal = (W - slice_obj.pore_pressure * slice_obj.width)

            # 分子: [c'·b + (W - u·b)·tanφ'] / mα
            c_term = slice_obj.cohesion * slice_obj.width
            phi_term = effective_normal * math.tan(phi_rad)
            numerator += (c_term + phi_term) / m_alpha

            # 分母: W·sinα
            denominator += W * math.sin(alpha_rad)

        # 防止除以零
        if abs(denominator) < 1e-10:
            return float('inf')

        return numerator / denominator

    def calculate_safety_factor(self, initial_fs: float = 1.0) -> Tuple[float, int, bool]:
        """
        计算边坡安全系数（迭代求解）

        Args:
            initial_fs: 初始安全系数估计值

        Returns:
            (安全系数, 迭代次数, 是否收敛)
        """
        fs_old = initial_fs

        for iteration in range(1, self.max_iterations + 1):
            fs_new = self.bishop_iteration(fs_old)

            # 检查收敛
            if abs(fs_new - fs_old) < self.tolerance:
                return (fs_new, iteration, True)

            fs_old = fs_new

        # 未收敛
        return (fs_old, self.max_iterations, False)

    def get_detailed_results(self, safety_factor: float) -> List[dict]:
        """
        获取每个土条的详细计算结果

        Args:
            safety_factor: 计算得到的安全系数

        Returns:
            每个土条的详细计算数据列表
        """
        results = []

        for i, slice_obj in enumerate(self.slices):
            W = self.calculate_slice_weight(slice_obj)
            alpha_rad = math.radians(slice_obj.base_angle)
            phi_rad = math.radians(slice_obj.friction_angle)
            m_alpha = self.calculate_m_alpha(slice_obj, safety_factor)

            results.append({
                'slice_no': i + 1,
                'width': slice_obj.width,
                'height': slice_obj.height,
                'weight': W,
                'base_angle': slice_obj.base_angle,
                'm_alpha': m_alpha,
                'driving_force': W * math.sin(alpha_rad),
                'resisting_force': (slice_obj.cohesion * slice_obj.width +
                                   (W - slice_obj.pore_pressure * slice_obj.width) *
                                   math.tan(phi_rad)) / m_alpha
            })

        return results


def create_circular_slip_surface(
    slope_height: float,
    slope_angle: float,
    num_slices: int,
    soil: SoilLayer,
    water_table_depth: Optional[float] = None
) -> List[Slice]:
    """
    根据圆弧滑动面自动生成土条

    采用简化的几何模型：
    - 假设滑动面为通过坡脚的圆弧
    - 圆心位于坡顶延长线上方
    - 土条均匀分布在滑动面上

    Args:
        slope_height: 边坡高度 (m)
        slope_angle: 边坡角度 (度)
        num_slices: 土条数量
        soil: 土层参数
        water_table_depth: 地下水位深度 (m)，从坡顶算起

    Returns:
        土条列表
    """
    slices = []
    H = slope_height
    beta = math.radians(slope_angle)

    # 边坡水平投影长度
    L = H / math.tan(beta)

    # 经验公式：临界滑动圆参数
    # 圆心位于坡脚上方、坡面外侧
    R = H * 1.5  # 滑动圆半径
    cx = L * 0.3  # 圆心x坐标（以坡脚为原点）
    cy = H * 0.8  # 圆心y坐标

    # 计算滑动圆与地面的交点
    # 左侧交点（被动区）
    x_left = cx - math.sqrt(max(0, R*R - cy*cy))
    # 右侧交点（主动区）
    x_right = cx + math.sqrt(max(0, R*R - cy*cy))

    # 确保交点在合理范围内
    x_left = max(-L * 0.5, x_left)
    x_right = min(L * 1.5, x_right)

    # 土条宽度
    total_width = x_right - x_left
    slice_width = total_width / num_slices

    for i in range(num_slices):
        # 土条中心x坐标
        x_mid = x_left + (i + 0.5) * slice_width

        # 计算土条底部y坐标（在滑动圆上）
        dx = x_mid - cx
        if abs(dx) < R:
            y_base = cy - math.sqrt(R*R - dx*dx)
        else:
            y_base = 0

        # 计算地面高程（边坡表面）
        if x_mid <= 0:
            # 坡脚左侧（平地）
            y_surface = 0
        elif x_mid >= L:
            # 坡顶右侧（平台）
            y_surface = H
        else:
            # 边坡面上
            y_surface = x_mid * math.tan(beta)

        # 土条高度
        height = max(0.5, y_surface - y_base)

        # 底部倾角（切线方向的法线与垂直方向的夹角）
        if abs(dx) < R:
            base_angle = math.degrees(math.atan(dx / math.sqrt(max(0.01, R*R - dx*dx))))
        else:
            base_angle = 45 if dx > 0 else -45

        # 孔隙水压力计算
        pore_pressure = 0.0
        if water_table_depth is not None and water_table_depth < H:
            # 水位线以下的水头高度
            water_level = H - water_table_depth
            if y_base < water_level:
                water_head = water_level - y_base
                pore_pressure = 9.81 * water_head  # γw ≈ 9.81 kN/m³

        # 确定土层重度
        if pore_pressure > 0:
            unit_wt = soil.sat_unit_weight
        else:
            unit_wt = soil.unit_weight

        slices.append(Slice(
            width=slice_width,
            height=height,
            base_angle=base_angle,
            cohesion=soil.cohesion,
            friction_angle=soil.friction_angle,
            unit_weight=unit_wt,
            pore_pressure=pore_pressure
        ))

    return slices


def simple_slope_analysis(
    slope_height: float,
    slope_angle: float,
    cohesion: float,
    friction_angle: float,
    unit_weight: float,
    num_slices: int = 10,
    water_table_depth: Optional[float] = None
) -> Tuple[float, bool]:
    """
    简化的边坡稳定性分析（快速计算）

    适用于均质土坡的初步估算

    Args:
        slope_height: 边坡高度 (m)
        slope_angle: 边坡角度 (度)
        cohesion: 粘聚力 c (kPa)
        friction_angle: 内摩擦角 φ (度)
        unit_weight: 重度 γ (kN/m³)
        num_slices: 土条数量
        water_table_depth: 地下水位深度 (m)

    Returns:
        (安全系数, 是否收敛)
    """
    # 创建土层
    soil = SoilLayer(
        name="均质土层",
        cohesion=cohesion,
        friction_angle=friction_angle,
        unit_weight=unit_weight,
        sat_unit_weight=unit_weight + 2.0  # 简化假设
    )

    # 生成土条
    slices = create_circular_slip_surface(
        slope_height=slope_height,
        slope_angle=slope_angle,
        num_slices=num_slices,
        soil=soil,
        water_table_depth=water_table_depth
    )

    # 计算安全系数
    analyzer = SlopeStabilityAnalyzer(slices)
    fs, iterations, converged = analyzer.calculate_safety_factor()

    return (fs, converged)


def evaluate_stability(safety_factor: float) -> str:
    """
    评估边坡稳定性状态

    根据《建筑边坡工程技术规范》GB 50330-2013

    Args:
        safety_factor: 安全系数

    Returns:
        稳定性评估结论
    """
    if safety_factor >= 1.35:
        return "稳定 (Fs ≥ 1.35): 边坡处于稳定状态，满足一级边坡安全要求"
    elif safety_factor >= 1.30:
        return "基本稳定 (1.30 ≤ Fs < 1.35): 满足二级边坡安全要求"
    elif safety_factor >= 1.25:
        return "欠稳定 (1.25 ≤ Fs < 1.30): 满足三级边坡安全要求，建议加强监测"
    elif safety_factor >= 1.0:
        return "不稳定 (1.0 ≤ Fs < 1.25): 边坡处于临界状态，需要采取加固措施"
    else:
        return "失稳 (Fs < 1.0): 边坡将发生滑动破坏，必须立即采取工程措施"


# ==================== 示例计算 ====================

def example_manual_slices():
    """
    示例1：手动定义土条进行计算
    """
    print("=" * 60)
    print("示例1：手动定义土条计算")
    print("=" * 60)

    # 定义土条数据（某实际工程案例）
    slices = [
        Slice(width=2.0, height=1.5, base_angle=-25, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=3.2, base_angle=-15, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=4.5, base_angle=-5, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=5.0, base_angle=5, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=4.8, base_angle=15, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=4.0, base_angle=25, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=2.8, base_angle=35, cohesion=15, friction_angle=22, unit_weight=18.5),
        Slice(width=2.0, height=1.2, base_angle=45, cohesion=15, friction_angle=22, unit_weight=18.5),
    ]

    # 创建分析器并计算
    analyzer = SlopeStabilityAnalyzer(slices)
    fs, iterations, converged = analyzer.calculate_safety_factor()

    print(f"\n计算参数:")
    print(f"  土条数量: {len(slices)}")
    print(f"  粘聚力 c = 15 kPa")
    print(f"  内摩擦角 φ = 22°")
    print(f"  重度 γ = 18.5 kN/m³")

    print(f"\n计算结果:")
    print(f"  安全系数 Fs = {fs:.3f}")
    print(f"  迭代次数: {iterations}")
    print(f"  收敛状态: {'是' if converged else '否'}")

    print(f"\n稳定性评估:")
    print(f"  {evaluate_stability(fs)}")

    # 输出详细结果
    print(f"\n各土条详细计算结果:")
    print("-" * 80)
    print(f"{'土条':<6}{'宽度(m)':<10}{'高度(m)':<10}{'重量(kN)':<12}{'倾角(°)':<10}{'mα':<8}{'滑动力(kN)':<12}{'抗滑力(kN)':<12}")
    print("-" * 80)

    details = analyzer.get_detailed_results(fs)
    for d in details:
        print(f"{d['slice_no']:<6}{d['width']:<10.2f}{d['height']:<10.2f}{d['weight']:<12.2f}"
              f"{d['base_angle']:<10.1f}{d['m_alpha']:<8.3f}{d['driving_force']:<12.2f}{d['resisting_force']:<12.2f}")

    return fs


def example_simple_analysis():
    """
    示例2：简化分析（只需输入基本参数）
    """
    print("\n" + "=" * 60)
    print("示例2：简化边坡稳定性分析")
    print("=" * 60)

    # 边坡参数
    slope_height = 12.0  # 边坡高度 12m
    slope_angle = 35.0   # 边坡角度 35°
    cohesion = 20.0      # 粘聚力 20 kPa
    friction_angle = 25.0  # 内摩擦角 25°
    unit_weight = 19.0   # 重度 19 kN/m³

    print(f"\n边坡参数:")
    print(f"  边坡高度 H = {slope_height} m")
    print(f"  边坡角度 β = {slope_angle}°")
    print(f"  粘聚力 c = {cohesion} kPa")
    print(f"  内摩擦角 φ = {friction_angle}°")
    print(f"  重度 γ = {unit_weight} kN/m³")

    # 无地下水情况
    fs_dry, converged_dry = simple_slope_analysis(
        slope_height=slope_height,
        slope_angle=slope_angle,
        cohesion=cohesion,
        friction_angle=friction_angle,
        unit_weight=unit_weight
    )

    print(f"\n计算结果（无地下水）:")
    print(f"  安全系数 Fs = {fs_dry:.3f}")
    print(f"  {evaluate_stability(fs_dry)}")

    # 有地下水情况
    water_table = 3.0  # 地下水位距坡顶3m
    fs_wet, converged_wet = simple_slope_analysis(
        slope_height=slope_height,
        slope_angle=slope_angle,
        cohesion=cohesion,
        friction_angle=friction_angle,
        unit_weight=unit_weight,
        water_table_depth=water_table
    )

    print(f"\n计算结果（地下水位深度 {water_table}m）:")
    print(f"  安全系数 Fs = {fs_wet:.3f}")
    print(f"  {evaluate_stability(fs_wet)}")

    print(f"\n地下水影响分析:")
    print(f"  安全系数降低: {((fs_dry - fs_wet) / fs_dry * 100):.1f}%")

    return fs_dry, fs_wet


def example_sensitivity_analysis():
    """
    示例3：参数敏感性分析
    """
    print("\n" + "=" * 60)
    print("示例3：参数敏感性分析")
    print("=" * 60)

    # 基准参数
    base_params = {
        'slope_height': 10.0,
        'slope_angle': 40.0,
        'cohesion': 18.0,
        'friction_angle': 24.0,
        'unit_weight': 18.5
    }

    print(f"\n基准参数: H=10m, β=40°, c=18kPa, φ=24°, γ=18.5kN/m³")

    # 计算基准安全系数
    fs_base, _ = simple_slope_analysis(**base_params)
    print(f"基准安全系数: Fs = {fs_base:.3f}")

    # 粘聚力敏感性
    print(f"\n粘聚力敏感性分析:")
    print("-" * 40)
    for c in [12, 15, 18, 21, 24]:
        params = base_params.copy()
        params['cohesion'] = c
        fs, _ = simple_slope_analysis(**params)
        change = (fs - fs_base) / fs_base * 100
        print(f"  c = {c:2d} kPa: Fs = {fs:.3f} ({change:+.1f}%)")

    # 内摩擦角敏感性
    print(f"\n内摩擦角敏感性分析:")
    print("-" * 40)
    for phi in [18, 21, 24, 27, 30]:
        params = base_params.copy()
        params['friction_angle'] = phi
        fs, _ = simple_slope_analysis(**params)
        change = (fs - fs_base) / fs_base * 100
        print(f"  φ = {phi:2d}°: Fs = {fs:.3f} ({change:+.1f}%)")

    # 边坡角度敏感性
    print(f"\n边坡角度敏感性分析:")
    print("-" * 40)
    for beta in [30, 35, 40, 45, 50]:
        params = base_params.copy()
        params['slope_angle'] = beta
        fs, _ = simple_slope_analysis(**params)
        change = (fs - fs_base) / fs_base * 100
        print(f"  β = {beta:2d}°: Fs = {fs:.3f} ({change:+.1f}%)")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("       边坡稳定性分析计算程序")
    print("    Slope Stability Analysis Calculator")
    print("       (简化毕肖普法 Simplified Bishop Method)")
    print("=" * 60)

    # 运行示例
    example_manual_slices()
    example_simple_analysis()
    example_sensitivity_analysis()

    print("\n" + "=" * 60)
    print("计算完成")
    print("=" * 60)
