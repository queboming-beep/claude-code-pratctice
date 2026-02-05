#!/usr/bin/env python3
"""
建筑模板支撑体系与脚手架稳定性计算程序
主程序入口

使用方法:
    python main.py                    # 交互式菜单
    python main.py --formwork         # 模板支撑计算示例
    python main.py --scaffold         # 外墙脚手架计算示例
    python main.py --pole             # 立杆稳定性计算示例
"""

import argparse
import sys

from scaffolding_calculator import (
    PoleStabilityCalculator,
    FormworkSupportCalculator,
    ExternalScaffoldCalculator,
    SteelPipe,
    WoodBoard,
)
from scaffolding_calculator.materials import (
    PIPE_48_3, PIPE_48_35,
    PLYWOOD_15, PLYWOOD_18,
    TIMBER_50x100, TIMBER_80x80,
    LoadParameters,
)


def print_banner():
    """打印程序标题"""
    print("\n" + "=" * 70)
    print("  建筑模板支撑体系与脚手架稳定性计算程序 v1.0")
    print("  Scaffolding & Formwork Stability Calculator")
    print("=" * 70)
    print("  依据规范:")
    print("  - JGJ130-2011 建筑施工扣件式钢管脚手架安全技术规范")
    print("  - JGJ162-2008 建筑施工模板安全技术规范")
    print("=" * 70 + "\n")


def interactive_menu():
    """交互式菜单"""
    while True:
        print("\n请选择计算类型:")
        print("-" * 40)
        print("  1. 模板支撑体系计算 (楼板模板)")
        print("  2. 外墙落地式脚手架计算")
        print("  3. 立杆稳定性单独计算")
        print("  4. 运行全部示例")
        print("  0. 退出程序")
        print("-" * 40)

        choice = input("\n请输入选项 [0-4]: ").strip()

        if choice == "0":
            print("\n感谢使用，再见！")
            break
        elif choice == "1":
            run_formwork_calculation()
        elif choice == "2":
            run_scaffold_calculation()
        elif choice == "3":
            run_pole_calculation()
        elif choice == "4":
            run_all_examples()
        else:
            print("\n无效选项，请重新输入。")


def get_float_input(prompt: str, default: float) -> float:
    """获取浮点数输入"""
    while True:
        try:
            value = input(f"{prompt} [{default}]: ").strip()
            if value == "":
                return default
            return float(value)
        except ValueError:
            print("请输入有效数字。")


def run_formwork_calculation():
    """运行模板支撑计算"""
    print("\n" + "=" * 70)
    print("模板支撑体系计算")
    print("=" * 70)

    print("\n请输入计算参数 (直接回车使用默认值):")
    print("-" * 40)

    slab_thickness = get_float_input("楼板厚度 (m)", 0.15)
    pour_height = get_float_input("层高/浇筑高度 (m)", 3.0)
    secondary_spacing = get_float_input("次楞间距 (m)", 0.3)
    primary_spacing = get_float_input("主楞间距 (m)", 0.9)
    support_x = get_float_input("立杆纵向间距 (m)", 0.9)
    support_y = get_float_input("立杆横向间距 (m)", 0.9)
    step_height = get_float_input("步距 (m)", 1.5)

    print("\n正在计算...")

    calculator = FormworkSupportCalculator(
        slab_thickness=slab_thickness,
        pour_height=pour_height,
        secondary_beam_spacing=secondary_spacing,
        primary_beam_spacing=primary_spacing,
        support_spacing_x=support_x,
        support_spacing_y=support_y,
        step_height=step_height,
    )

    report = calculator.generate_report()
    print("\n" + report)

    # 保存报告
    save = input("\n是否保存计算书到文件? [y/N]: ").strip().lower()
    if save == "y":
        filename = "formwork_calculation_report.txt"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"计算书已保存到: {filename}")


def run_scaffold_calculation():
    """运行外墙脚手架计算"""
    print("\n" + "=" * 70)
    print("外墙落地式脚手架计算")
    print("=" * 70)

    print("\n请输入计算参数 (直接回车使用默认值):")
    print("-" * 40)

    height = get_float_input("搭设高度 (m)", 24.0)
    span_la = get_float_input("立杆纵距 (m)", 1.5)
    span_lb = get_float_input("立杆横距 (m)", 1.05)
    step_height = get_float_input("步距 (m)", 1.8)
    working_layers = int(get_float_input("同时作业层数", 2))
    bearing_capacity = get_float_input("地基承载力 (kPa)", 120)

    print("\n正在计算...")

    calculator = ExternalScaffoldCalculator(
        height=height,
        span_la=span_la,
        span_lb=span_lb,
        step_height=step_height,
        working_layers=working_layers,
    )

    report = calculator.generate_report(bearing_capacity)
    print("\n" + report)

    # 保存报告
    save = input("\n是否保存计算书到文件? [y/N]: ").strip().lower()
    if save == "y":
        filename = "scaffold_calculation_report.txt"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"计算书已保存到: {filename}")


def run_pole_calculation():
    """运行立杆稳定性计算"""
    print("\n" + "=" * 70)
    print("立杆稳定性计算")
    print("=" * 70)

    print("\n请输入计算参数 (直接回车使用默认值):")
    print("-" * 40)

    step_height = get_float_input("步距 (m)", 1.5)
    span_la = get_float_input("纵距 (m)", 1.5)
    span_lb = get_float_input("横距 (m)", 1.05)
    axial_force = get_float_input("轴向力 (kN)", 20.0)
    moment = get_float_input("弯矩 (kN·m, 无弯矩输入0)", 0.0)

    print("\n正在计算...")

    calculator = PoleStabilityCalculator(
        steel_pipe=PIPE_48_3,
        step_height=step_height,
        column_spacing_la=span_la,
        column_spacing_lb=span_lb,
    )

    report = calculator.generate_report(axial_force, moment)
    print("\n" + report)


def run_all_examples():
    """运行全部示例"""
    print("\n" + "=" * 70)
    print("运行全部计算示例")
    print("=" * 70)

    # 示例1: 模板支撑计算
    print("\n\n【示例1】楼板模板支撑体系计算")
    print("=" * 70)
    print("工况: 150mm厚楼板, 层高3.0m")
    print("=" * 70)

    formwork_calc = FormworkSupportCalculator(
        slab_thickness=0.15,
        pour_height=3.0,
        secondary_beam_spacing=0.3,
        primary_beam_spacing=0.9,
        support_spacing_x=0.9,
        support_spacing_y=0.9,
        step_height=1.5,
    )
    print(formwork_calc.generate_report())

    input("\n按回车继续...\n")

    # 示例2: 外墙脚手架计算
    print("\n\n【示例2】外墙落地式脚手架计算")
    print("=" * 70)
    print("工况: 24m高外墙脚手架")
    print("=" * 70)

    scaffold_calc = ExternalScaffoldCalculator(
        height=24.0,
        step_height=1.8,
        span_la=1.5,
        span_lb=1.05,
        working_layers=2,
    )
    print(scaffold_calc.generate_report(bearing_capacity=120))

    input("\n按回车继续...\n")

    # 示例3: 立杆稳定性计算
    print("\n\n【示例3】立杆稳定性计算")
    print("=" * 70)
    print("工况: Φ48×3.0钢管, 步距1.5m, 轴向力25kN")
    print("=" * 70)

    pole_calc = PoleStabilityCalculator(
        steel_pipe=PIPE_48_3,
        step_height=1.5,
        column_spacing_la=1.5,
        column_spacing_lb=1.05,
    )
    print(pole_calc.generate_report(axial_force=25.0))

    print("\n全部示例运行完成！")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="建筑模板支撑体系与脚手架稳定性计算程序"
    )
    parser.add_argument(
        "--formwork", "-f",
        action="store_true",
        help="运行模板支撑计算示例"
    )
    parser.add_argument(
        "--scaffold", "-s",
        action="store_true",
        help="运行外墙脚手架计算示例"
    )
    parser.add_argument(
        "--pole", "-p",
        action="store_true",
        help="运行立杆稳定性计算示例"
    )
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="运行全部计算示例"
    )

    args = parser.parse_args()

    print_banner()

    if args.all:
        run_all_examples()
    elif args.formwork:
        # 使用默认参数运行示例
        print("运行模板支撑计算示例 (使用默认参数)...\n")
        calc = FormworkSupportCalculator()
        print(calc.generate_report())
    elif args.scaffold:
        print("运行外墙脚手架计算示例 (使用默认参数)...\n")
        calc = ExternalScaffoldCalculator()
        print(calc.generate_report())
    elif args.pole:
        print("运行立杆稳定性计算示例 (使用默认参数)...\n")
        calc = PoleStabilityCalculator()
        print(calc.generate_report(axial_force=20.0))
    else:
        # 无参数时进入交互式菜单
        interactive_menu()


if __name__ == "__main__":
    main()
