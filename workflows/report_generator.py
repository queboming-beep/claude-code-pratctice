"""
Report Generator — 自动生成客户分析报告

用法:
    python workflows/report_generator.py --client <客户档案名>
    python workflows/report_generator.py --client acme-corp --output reports/

依赖: anthropic, python-dotenv
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"
OPS_DIR = Path(__file__).parent.parent / "ops"
LOGS_DIR = Path(__file__).parent.parent / "logs"


def load_template(template_name: str) -> str:
    path = PROMPTS_DIR / template_name
    if not path.exists():
        raise FileNotFoundError(f"模板不存在: {path}")
    return path.read_text(encoding="utf-8")


def load_client_data(client_name: str) -> str:
    path = OPS_DIR / "clients" / f"{client_name}.md"
    if not path.exists():
        raise FileNotFoundError(f"客户档案不存在: {path}\n请先运行 /new-client {client_name}")
    return path.read_text(encoding="utf-8")


def load_project_data(client_name: str) -> str:
    projects_dir = OPS_DIR / "projects"
    relevant = []
    for f in projects_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        if client_name.lower().replace("-", " ") in content.lower() or client_name in content:
            relevant.append(f"### {f.stem}\n{content}")
    return "\n\n".join(relevant) if relevant else "（暂无关联项目记录）"


def log_api_call(client_name: str, prompt_tokens: int, output_tokens: int):
    LOGS_DIR.mkdir(exist_ok=True)
    log_file = LOGS_DIR / "api_calls.log"
    timestamp = datetime.now().isoformat()
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"{timestamp} | client={client_name} | prompt_tokens={prompt_tokens} | output_tokens={output_tokens}\n")


def generate_report(client_name: str, output_dir: str = "reports") -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("错误: 未设置 ANTHROPIC_API_KEY 环境变量", file=sys.stderr)
        sys.exit(1)

    client_data = load_client_data(client_name)
    project_data = load_project_data(client_name)
    template = load_template("analysis_report.md")

    user_message = f"""请根据以下信息生成一份分析报告。

## 客户档案
{client_data}

## 项目记录
{project_data}

## 报告模板要求
{template}
"""

    print(f"正在为客户 [{client_name}] 生成报告...")
    claude = anthropic.Anthropic(api_key=api_key)
    message = claude.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": user_message}],
    )

    report_content = message.content[0].text
    log_api_call(client_name, message.usage.input_tokens, message.usage.output_tokens)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    report_file = output_path / f"{client_name}-report-{date_str}.md"
    report_file.write_text(report_content, encoding="utf-8")

    print(f"报告已生成: {report_file}")
    print(f"Token 用量: 输入 {message.usage.input_tokens} / 输出 {message.usage.output_tokens}")
    print("\n[!] 请在发送给客户前进行人工审核")
    return str(report_file)


def main():
    parser = argparse.ArgumentParser(description="自动生成客户分析报告")
    parser.add_argument("--client", required=True, help="客户档案名（如 acme-corp）")
    parser.add_argument("--output", default="reports", help="输出目录（默认: reports/）")
    args = parser.parse_args()
    generate_report(args.client, args.output)


if __name__ == "__main__":
    main()
