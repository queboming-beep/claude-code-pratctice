"""
Data Processor — 批量数据处理与 AI 分析摘要

用法:
    python workflows/data_processor.py --input data/raw.csv
    python workflows/data_processor.py --input data/raw.json --type json

依赖: anthropic, python-dotenv
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

LOGS_DIR = Path(__file__).parent.parent / "logs"


def read_csv(file_path: Path) -> str:
    rows = []
    with open(file_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    if not rows:
        return "（文件为空）"
    headers = list(rows[0].keys())
    preview = rows[:50]  # 限制前50行避免超出 token 限制
    lines = [",".join(headers)]
    for row in preview:
        lines.append(",".join(str(v) for v in row.values()))
    note = f"\n\n（共 {len(rows)} 行数据，上方显示前 {len(preview)} 行）" if len(rows) > 50 else ""
    return "\n".join(lines) + note


def read_json(file_path: Path) -> str:
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if len(text) > 8000:
        text = text[:8000] + "\n\n...（内容过长，已截断）"
    return text


def process_data(input_path: str, data_type: str = "auto") -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("错误: 未设置 ANTHROPIC_API_KEY 环境变量", file=sys.stderr)
        sys.exit(1)

    path = Path(input_path)
    if not path.exists():
        print(f"错误: 文件不存在: {path}", file=sys.stderr)
        sys.exit(1)

    if data_type == "auto":
        data_type = path.suffix.lstrip(".")

    if data_type == "csv":
        raw_data = read_csv(path)
    elif data_type == "json":
        raw_data = read_json(path)
    else:
        raw_data = path.read_text(encoding="utf-8")[:8000]

    prompt = f"""你是一位数据分析专家。请分析以下数据并提供结构化摘要。

## 数据内容
```
{raw_data}
```

请输出以下内容（JSON 格式）：
{{
  "summary": "一段话总结数据的主要特征",
  "key_metrics": {{"指标名": "值或描述"}},
  "insights": ["洞察1", "洞察2", "洞察3"],
  "anomalies": ["异常或需关注的点"],
  "recommendations": ["建议1", "建议2"]
}}

只输出 JSON，不要额外解释。"""

    print(f"正在分析文件: {path.name}...")
    claude = anthropic.Anthropic(api_key=api_key)
    message = claude.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    result_text = message.content[0].text.strip()
    # 提取 JSON（可能被 markdown 代码块包裹）
    if result_text.startswith("```"):
        lines = result_text.split("\n")
        result_text = "\n".join(lines[1:-1])

    result = json.loads(result_text)

    # 记录日志
    LOGS_DIR.mkdir(exist_ok=True)
    log_file = LOGS_DIR / "api_calls.log"
    with open(log_file, "a", encoding="utf-8") as f:
        timestamp = datetime.now().isoformat()
        f.write(f"{timestamp} | data_processor | file={path.name} | input={message.usage.input_tokens} | output={message.usage.output_tokens}\n")

    # 输出结果
    print("\n=== 分析结果 ===")
    print(f"摘要: {result.get('summary', '')}")
    print(f"\n关键指标:")
    for k, v in result.get("key_metrics", {}).items():
        print(f"  - {k}: {v}")
    print(f"\n洞察:")
    for item in result.get("insights", []):
        print(f"  * {item}")
    if result.get("anomalies"):
        print(f"\n需关注:")
        for item in result["anomalies"]:
            print(f"  ! {item}")
    print(f"\n建议:")
    for item in result.get("recommendations", []):
        print(f"  -> {item}")

    # 保存结果
    output_file = path.with_suffix(".analysis.json")
    output_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n分析结果已保存至: {output_file}")
    return result


def main():
    parser = argparse.ArgumentParser(description="批量数据处理与 AI 分析摘要")
    parser.add_argument("--input", required=True, help="输入数据文件路径（CSV/JSON）")
    parser.add_argument("--type", default="auto", choices=["auto", "csv", "json", "text"], help="数据类型（默认自动检测）")
    args = parser.parse_args()
    process_data(args.input, args.type)


if __name__ == "__main__":
    main()
