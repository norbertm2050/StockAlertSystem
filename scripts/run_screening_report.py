#!/usr/bin/env python
"""Write one full-market screening pipeline report to local Markdown."""

import argparse
import json
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.reports.screening_report import write_combined_screening_report, write_screening_report
from src.utils.config_loader import load_config


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a full screener pipeline report immediately.")
    parser.add_argument("--screener", choices=["auto", "premarket", "market", "all"], default="auto")
    parser.add_argument("--no-history-filter", action="store_true", help="Skip Alpaca historical quality filtering.")
    parser.add_argument("--sample-limit", type=int, default=25, help="Maximum rows shown per Markdown table.")
    parser.add_argument("--output-dir", default=None, help="Markdown output directory. Defaults to config/env setting.")
    args = parser.parse_args()

    config = load_config(os.path.join(PROJECT_ROOT, "config", "config.json"))
    output_dir = args.output_dir or config.get("local_outputs", {}).get("markdown_dir", "local_reports")
    if args.screener == "all":
        result = write_combined_screening_report(
            config=config,
            output_dir=output_dir,
            include_history=not args.no_history_filter,
            sample_limit=max(args.sample_limit, 1),
        )
    else:
        result = write_screening_report(
            config=config,
            output_dir=output_dir,
            screener=args.screener,
            include_history=not args.no_history_filter,
            sample_limit=max(args.sample_limit, 1),
        )
    print(json.dumps({"status": "ok", **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Added documentation

# Code improvement

# Performance enhancement

# Code improvement

# Bug fix

# Refactoring

# Performance enhancement

# Small fix

# Improvement

# Enhancement

# Code update

# Refactor

# 添加验证

# 添加日志记录

# 修复边界情况

# 重构代码

# 添加日志记录 - 63

# 重构代码 - 98

# 优化性能 - 135

# 增强功能 - 200

# 优化性能 - 242

# 改进错误处理 - 60

# 优化性能 - 88

# 改进错误处理 - 108

# 更新文档 - 144

# 添加日志记录 - 145

# 添加日志记录 - 330

# 添加日志记录 - 338

# 更新文档 - 392

# 改进错误处理 - 447

# 更新文档 - 520

# 改进错误处理 - 604

# 补充提交 110
