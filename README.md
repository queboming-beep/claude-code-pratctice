# 建筑模板支撑体系与脚手架稳定性计算程序

Scaffolding & Formwork Support System Stability Calculator

## 功能特点

本程序用于快速计算建筑施工中的模板支撑体系和外墙作业脚手架的架体稳定性。

### 支持的计算类型

1. **模板支撑体系计算** (楼板模板)
   - 面板强度和刚度验算
   - 次楞（小梁）强度和刚度验算
   - 主楞（主梁）强度和刚度验算
   - 支撑立杆稳定性验算

2. **外墙落地式脚手架计算**
   - 纵向水平杆强度验算
   - 横向水平杆强度验算
   - 立杆稳定性验算（含风荷载）
   - 连墙件计算
   - 扣件抗滑验算
   - 地基承载力验算

3. **立杆稳定性计算**
   - 长细比验算
   - 轴心受压稳定性
   - 偏心受压稳定性
   - 允许承载力计算

## 依据规范

- JGJ130-2011 建筑施工扣件式钢管脚手架安全技术规范
- JGJ162-2008 建筑施工模板安全技术规范
- GB50009-2012 建筑结构荷载规范

## 安装与使用

### 运行要求

- Python 3.7+
- 无需额外依赖包

### 快速开始

```bash
# 交互式菜单
python main.py

# 运行模板支撑计算示例
python main.py --formwork

# 运行外墙脚手架计算示例
python main.py --scaffold

# 运行立杆稳定性计算示例
python main.py --pole

# 运行全部示例
python main.py --all
```

### 作为模块使用

```python
from scaffolding_calculator import (
    FormworkSupportCalculator,
    ExternalScaffoldCalculator,
    PoleStabilityCalculator,
)

# 模板支撑计算
calc = FormworkSupportCalculator(
    slab_thickness=0.15,      # 楼板厚度 (m)
    pour_height=3.0,          # 层高 (m)
    secondary_beam_spacing=0.3,   # 次楞间距 (m)
    primary_beam_spacing=0.9,     # 主楞间距 (m)
    support_spacing_x=0.9,        # 立杆纵向间距 (m)
    support_spacing_y=0.9,        # 立杆横向间距 (m)
)
print(calc.generate_report())

# 外墙脚手架计算
scaffold = ExternalScaffoldCalculator(
    height=24.0,              # 搭设高度 (m)
    span_la=1.5,              # 纵距 (m)
    span_lb=1.05,             # 横距 (m)
    step_height=1.8,          # 步距 (m)
)
print(scaffold.generate_report(bearing_capacity=150))

# 立杆稳定性计算
pole = PoleStabilityCalculator(
    step_height=1.5,
    column_spacing_la=1.5,
    column_spacing_lb=1.05,
)
print(pole.generate_report(axial_force=25.0))
```

## 项目结构

```
scaffolding_calculator/
├── __init__.py           # 包入口
├── materials.py          # 材料参数定义
├── pole_stability.py     # 立杆稳定性计算
├── formwork_support.py   # 模板支撑体系计算
└── external_scaffold.py  # 外墙脚手架计算

main.py                   # 主程序入口
```

## 计算示例输出

```
======================================================================
模板支撑体系稳定性计算书
依据规范: JGJ162-2008《建筑施工模板安全技术规范》
======================================================================

一、工程概况及计算参数
--------------------------------------------------
楼板厚度: 150.0 mm
层高(浇筑高度): 3.0 m
面板: 胶合板 厚18mm
次楞: 方木 50×100mm @ 300.0mm
主楞: 钢管 Φ48×3.0 @ 900.0mm
立杆间距: 0.9m × 0.9m
步距: 1.5m

二、荷载计算
--------------------------------------------------
模板自重: 0.50 kN/m²
新浇混凝土: 3.77 kN/m²
施工荷载: 2.50 kN/m²
荷载标准值合计: 6.77 kN/m²
荷载设计值合计: 8.62 kN/m²

三、面板验算
--------------------------------------------------
计算跨度: 300.0 mm
抗弯验算: σ = 1.44 MPa ≤ [σ] = 13.0 MPa
  应力比: 0.110 ✓
...

七、计算结论
======================================================================
本模板支撑体系各项验算均满足规范要求，设计安全可靠。
```

## 许可证

MIT License
