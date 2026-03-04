"""
Task Scheduler — 定时自动化任务调度器

功能:
  - 每周一 09:00 生成所有活跃客户的周报汇总
  - 每月 1 日 08:00 检查财务记录完整性
  - 每天 08:30 输出今日待办提醒

用法:
    python workflows/task_scheduler.py            # 启动调度器（持续运行）
    python workflows/task_scheduler.py --once     # 立即执行所有任务一次（测试用）

依赖: schedule, python-dotenv
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import schedule
import time

OPS_DIR = Path(__file__).parent.parent / "ops"
LOGS_DIR = Path(__file__).parent.parent / "logs"


def log(message: str):
    LOGS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {message}"
    print(line)
    with open(LOGS_DIR / "scheduler.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def task_daily_reminder():
    """每天早上：输出今日待办提醒"""
    log("=== 今日待办提醒 ===")
    projects_dir = OPS_DIR / "projects"
    in_progress = []
    for f in projects_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        if "状态：进行中" in content or "状态: 进行中" in content:
            in_progress.append(f.stem)

    if in_progress:
        log(f"进行中的项目 ({len(in_progress)} 个):")
        for p in in_progress:
            log(f"  - {p}")
    else:
        log("暂无进行中的项目")
    log("提示: 运行 `/status` 查看完整状态，或 `/weekly-report` 生成周报")


def task_weekly_summary():
    """每周一：汇总本周工作，提示生成报告"""
    log("=== 每周汇总任务触发 ===")
    clients_dir = OPS_DIR / "clients"
    clients = [f.stem for f in clients_dir.glob("*.md") if f.stem != "example-client"]

    if not clients:
        log("暂无活跃客户，跳过周报生成")
        return

    log(f"发现 {len(clients)} 个客户，建议为以下客户生成报告:")
    for c in clients:
        log(f"  python workflows/report_generator.py --client {c}")
    log("提示: 在 Claude Code 中运行 `/weekly-report` 生成综合周报")


def task_monthly_finance_check():
    """每月 1 日：检查上月财务记录是否存在"""
    log("=== 月度财务检查 ===")
    finance_dir = OPS_DIR / "finance"
    now = datetime.now()
    # 检查上个月的财务记录
    month = now.month - 1 if now.month > 1 else 12
    year = now.year if now.month > 1 else now.year - 1
    expected_file = finance_dir / f"{year}-{month:02d}.md"

    if expected_file.exists():
        log(f"财务记录已存在: {expected_file.name}")
    else:
        log(f"警告: 上月财务记录缺失！请创建 ops/finance/{year}-{month:02d}.md")


def run_all_once():
    """立即执行所有任务一次（用于测试）"""
    log("--- 立即执行所有任务（测试模式）---")
    task_daily_reminder()
    task_weekly_summary()
    task_monthly_finance_check()
    log("--- 所有任务执行完毕 ---")


def main():
    parser = argparse.ArgumentParser(description="定时任务调度器")
    parser.add_argument("--once", action="store_true", help="立即执行所有任务一次（测试用）")
    args = parser.parse_args()

    if args.once:
        run_all_once()
        return

    log("调度器启动...")
    schedule.every().day.at("08:30").do(task_daily_reminder)
    schedule.every().monday.at("09:00").do(task_weekly_summary)
    schedule.every().month.do(task_monthly_finance_check)

    log("已注册任务:")
    log("  - 每日 08:30: 今日待办提醒")
    log("  - 每周一 09:00: 周报汇总提示")
    log("  - 每月 1 日: 财务记录检查")
    log("按 Ctrl+C 停止调度器")

    try:
        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        log("调度器已停止")


if __name__ == "__main__":
    main()
