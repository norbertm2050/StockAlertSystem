#!/usr/bin/env python
"""Run one BreakoutAnalysis cycle immediately and write a local Markdown report."""

import argparse
import json
import os
import sys
from datetime import datetime

import pandas as pd
import pytz
import requests

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.llms.llm_client import LLMClient
from src.newscollector.news_collector import NewsCollector
from src.notifications.markdown_notifier import write_markdown_notifications
from src.reports.screening_report import write_screening_report
from src.screeners.market_gainers import build_request_payload as build_market_payload
from src.screeners.premarket_gappers import build_request_payload as build_premarket_payload
from src.screeners.screener_client import EASTERN_TZ, get_screener_data, is_premarket_hours, normalize_dataframe
from src.tradealerts import prepare_notification_content
from src.utils.config_loader import load_config

API_URL = "https://scanner.tradingview.com/america/scan"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate one local Markdown report immediately.")
    parser.add_argument("--limit", type=int, default=1, help="Maximum candidates to analyze.")
    parser.add_argument(
        "--sample-if-empty",
        action="store_true",
        help="If strict filters produce no candidates, use the top raw screener row as a clearly marked manual sample.",
    )
    parser.add_argument("--no-history-filter", action="store_true", help="Skip Alpaca historical quality filtering.")
    parser.add_argument("--no-screening-report", action="store_true", help="Do not write the full screener pipeline report.")
    parser.add_argument("--output-dir", default=None, help="Markdown output directory. Defaults to config/env setting.")
    args = parser.parse_args()

    config = load_config(os.path.join(PROJECT_ROOT, "config", "config.json"))
    output_language = config.get("llms", {}).get("output_language")
    output_dir = args.output_dir or config.get("local_outputs", {}).get("markdown_dir", "local_reports")
    screening_report = None
    if not args.no_screening_report:
        screening_report = write_screening_report(
            config=config,
            output_dir=output_dir,
            screener="auto",
            include_history=not args.no_history_filter,
        )

    data = get_screener_data(filter_weak_stocks=not args.no_history_filter)
    source = "strict"
    notes = []

    if data is None:
        data = pd.DataFrame()

    if data.empty and args.sample_if_empty:
        data, screener_type, raw_total = fetch_raw_sample(config, args.limit)
        source = f"manual_sample_{screener_type}"
        if is_chinese_language(output_language):
            screener_label = "盘前" if screener_type == "premarket" else "盘中"
            notes.append(
                f"严格突破筛选没有候选；本报告使用{screener_label}筛选器的第一条原始结果，用于验证格式、模型和本地 Markdown 输出链路。"
            )
            notes.append(f"后处理前原始筛选结果数量：{raw_total}。")
        else:
            notes.append(
                f"Strict breakout filters produced no candidates; this report uses the top raw {screener_type} screener row for formatting validation."
            )
            notes.append(f"Raw screener total before post-filtering: {raw_total}.")

    if data.empty:
        empty_content = (
            "本次手动运行没有发现符合筛选条件的候选股票，因此未生成个股分析。"
            if is_chinese_language(output_language)
            else "This manual run found no candidates that matched the filters, so no stock analysis was generated."
        )
        empty_report = [{
            "title": "手动触发报告" if is_chinese_language(output_language) else "Manual Report",
            "content": empty_content
        }]
        paths = write_markdown_notifications(empty_report, output_dir, output_language)
        print(json.dumps({
            "status": "empty",
            "paths": [str(p) for p in paths],
            "screening_report": screening_report,
        }, ensure_ascii=False))
        return 0

    candidates = data.head(max(args.limit, 1)).copy()
    tickers = [ticker for ticker in candidates.get("Ticker", pd.Series(dtype=str)).dropna().astype(str).tolist()]
    news_results = {}
    if tickers:
        try:
            exchange_map = {}
            if "Exchange" in candidates.columns:
                exchange_map = {
                    row["Ticker"]: row["Exchange"]
                    for _, row in candidates[["Ticker", "Exchange"]].dropna().iterrows()
                }
            news_results = NewsCollector().collect_news(tickers, exchange_map=exchange_map)
        except Exception as exc:
            notes.append(f"News collection failed: {exc}")

    llm_client = LLMClient(config_path=os.path.join(PROJECT_ROOT, "config", "config.json"))
    notifications = prepare_notification_content(candidates, llm_client, news_results)
    generated_at = datetime.now().isoformat(timespec="seconds")

    for item in notifications:
        item["manual_run"] = True
        item["manual_source"] = source
        item["manual_generated_at"] = generated_at
        if notes:
            item["manual_notes"] = notes

    paths = write_markdown_notifications(notifications, output_dir, output_language)
    print(json.dumps({
        "status": "ok",
        "source": source,
        "tickers": tickers,
        "paths": [str(p) for p in paths],
        "screening_report": screening_report,
        "notes": notes,
    }, ensure_ascii=False))
    return 0


def is_chinese_language(language: str | None) -> bool:
    if not language:
        return False
    normalized = str(language).strip().lower()
    return normalized in {"zh", "zh-cn", "chinese", "simplified chinese"} or "中文" in normalized


def fetch_raw_sample(config: dict, limit: int) -> tuple[pd.DataFrame, str, int]:
    now_eastern = datetime.now(pytz.utc).astimezone(EASTERN_TZ)
    if is_premarket_hours(now_eastern):
        screener_type = "premarket"
        payload = build_premarket_payload()
    else:
        screener_type = "market"
        payload = build_market_payload(config.get("screeners", {}).get("filters", {}))

    headers = config.get("screeners", {}).get("browser_headers", {"Content-Type": "application/json"})
    if "Content-Type" not in headers:
        headers["Content-Type"] = "application/json"

    response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
    response.raise_for_status()
    api_data = response.json()
    rows = api_data.get("data", [])
    total_count = api_data.get("totalCount", len(rows))

    processed = []
    columns = payload["columns"]
    for row in rows:
        values = row.get("d", [])
        if len(values) == len(columns):
            processed.append(dict(zip(columns, values)))

    if not processed:
        return pd.DataFrame(), screener_type, total_count

    normalized = normalize_dataframe(pd.DataFrame(processed), screener_type)
    return normalized.head(max(limit, 1)), screener_type, total_count


if __name__ == "__main__":
    raise SystemExit(main())

# Refactoring

# Refactoring

# Performance enhancement

# Code improvement

# Code improvement

# Refactoring

# Bug fix

# Added documentation

# Added documentation

# Code improvement

# Added documentation

# Refactoring

# Enhancement

# Refactor

# Enhancement

# Small fix

# Enhancement

# Refactor

# Enhancement

# 优化性能

# 添加验证

# 优化性能

# 改进错误处理

# 重构代码

# 添加日志记录

# 修复边界情况

# 添加验证

# 改进错误处理

# 改进错误处理 - 29

# 添加验证 - 61

# 添加验证 - 150

# 更新文档 - 157

# 添加日志记录 - 175

# 更新文档 - 126

# 改进错误处理 - 228

# 优化性能 - 241

# 重构代码 - 245

# 添加日志记录 - 339

# 重构代码 - 384

# 重构代码 - 464

# 改进错误处理 - 601

# 补充提交 395
