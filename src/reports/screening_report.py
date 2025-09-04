"""Generate local Markdown reports for the full screener pipeline."""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pytz
import requests

from src.screeners.market_gainers import build_request_payload as build_market_payload
from src.screeners.premarket_gappers import build_request_payload as build_premarket_payload
from src.screeners.screener_client import EASTERN_TZ, is_premarket_hours, normalize_dataframe
from src.utils.alpaca_client import AlpacaClient

API_URL = "https://scanner.tradingview.com/america/scan"


def write_screening_report(
    config: dict,
    output_dir: str = "local_reports",
    screener: str = "auto",
    include_history: bool = True,
    sample_limit: int = 25,
) -> dict:
    """Fetch current screener data, write Markdown plus JSON, and return paths/stats."""
    snapshot = build_screening_snapshot(config, screener, include_history)
    generated_at = datetime.now()
    target_dir = Path(output_dir) / generated_at.strftime("%Y-%m-%d")
    target_dir.mkdir(parents=True, exist_ok=True)

    stamp = generated_at.strftime("%H%M%S")
    markdown_path = target_dir / f"{stamp}-screening.md"
    json_path = target_dir / f"{stamp}-screening.json"
    language = config.get("llms", {}).get("output_language")

    markdown_path.write_text(
        render_screening_markdown(snapshot, generated_at, language, sample_limit),
        encoding="utf-8",
    )
    json_path.write_text(
        json.dumps(clean_for_json(snapshot), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    stats = snapshot.get("stats", {})
    return {
        "markdown_path": str(markdown_path),
        "json_path": str(json_path),
        "screener_type": snapshot.get("screener_type"),
        "stats": stats,
    }


def write_combined_screening_report(
    config: dict,
    output_dir: str = "local_reports",
    include_history: bool = True,
    sample_limit: int = 25,
) -> dict:
    """Write one report containing both premarket and regular-market screeners."""
    generated_at = datetime.now()
    target_dir = Path(output_dir) / generated_at.strftime("%Y-%m-%d")
    target_dir.mkdir(parents=True, exist_ok=True)

    snapshots = [
        build_screening_snapshot(config, "premarket", include_history),
        build_screening_snapshot(config, "market", include_history),
    ]
    stamp = generated_at.strftime("%H%M%S")
    markdown_path = target_dir / f"{stamp}-screening-all.md"
    json_path = target_dir / f"{stamp}-screening-all.json"
    language = config.get("llms", {}).get("output_language")

    markdown_path.write_text(
        render_combined_screening_markdown(snapshots, generated_at, language, sample_limit),
        encoding="utf-8",
    )
    json_path.write_text(
        json.dumps(clean_for_json({"generated_at": generated_at.isoformat(), "snapshots": snapshots}), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "markdown_path": str(markdown_path),
        "json_path": str(json_path),
        "screener_type": "all",
        "stats": {snapshot.get("screener_type"): snapshot.get("stats", {}) for snapshot in snapshots},
    }


def build_screening_snapshot(config: dict, screener: str = "auto", include_history: bool = True) -> dict:
    now_utc = datetime.now(pytz.utc)
    now_eastern = now_utc.astimezone(EASTERN_TZ)
    screener_type = _resolve_screener_type(screener, now_eastern)
    payload = _build_payload(config, screener_type)
    headers = _headers(config)

    universe_count = _fetch_universe_count(headers)
    try:
        api_data = _post_scan(payload, headers)
    except Exception as exc:
        return _error_snapshot(now_utc, now_eastern, screener_type, payload, universe_count, exc)
    raw_rows = api_data.get("data", []) if api_data else []
    server_total = api_data.get("totalCount", len(raw_rows)) if api_data else 0
    raw_df = _rows_to_dataframe(raw_rows, payload.get("columns", []))

    local_df, review_rows, local_stats = _apply_local_filters(raw_df, screener_type, config)
    normalized_local_df = normalize_dataframe(local_df, screener_type) if not local_df.empty else pd.DataFrame()
    history_df, review_rows, history_stats = _apply_history_filter(
        normalized_local_df,
        review_rows,
        include_history,
    )

    raw_preview = _records_from_df(normalize_dataframe(raw_df, screener_type) if not raw_df.empty else pd.DataFrame())
    local_preview = _records_from_df(normalized_local_df)
    final_candidates = _records_from_df(history_df)

    stats = {
        "universe_total_count": universe_count,
        "active_screener_total_count": server_total,
        "api_rows_returned": len(raw_df),
        "after_local_filters": len(local_df),
        "after_history_filter": len(history_df),
        **local_stats,
        **history_stats,
    }

    return {
        "generated_at_utc": now_utc.isoformat(),
        "generated_at_eastern": now_eastern.isoformat(),
        "screener_type": screener_type,
        "api_url": API_URL,
        "filters": payload.get("filter", []),
        "sort": payload.get("sort", {}),
        "range": payload.get("range", []),
        "stats": stats,
        "raw_preview": raw_preview,
        "local_preview": local_preview,
        "final_candidates": final_candidates,
        "review_rows": review_rows,
    }


def render_combined_screening_markdown(
    snapshots: list[dict],
    generated_at: datetime,
    language: str | None = None,
    sample_limit: int = 25,
) -> str:
    zh = _is_chinese_language(language)
    if zh:
        lines = [
            "# BreakoutAnalysis 综合股票筛选报告",
            "",
            f"生成时间: {generated_at.isoformat(timespec='seconds')}",
            "",
            "## 总览",
            "",
            "| 筛选器 | 服务端初筛 | 本地过滤后 | 历史过滤后 | 说明 |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
        for snapshot in snapshots:
            stats = snapshot.get("stats", {})
            label = "盘前跳空" if snapshot.get("screener_type") == "premarket" else "盘中/常规市场"
            note = "当前美东 9:30 前自动模式会用这个筛选器" if snapshot.get("screener_type") == "premarket" else "更宽的全市场常规涨幅筛选"
            lines.append(
                f"| {label} | {_fmt_count(stats.get('active_screener_total_count'))} | "
                f"{_fmt_count(stats.get('after_local_filters'))} | {_fmt_count(stats.get('after_history_filter'))} | {note} |"
            )
        lines.extend([
            "",
            "说明: `auto` 模式会按当前美东时间选择筛选器。盘前时段只看盘前跳空数据，因此可能只出现少数股票；要看更宽的全市场常规涨幅结果，请使用 `--screener market` 或本综合报告。",
            "",
        ])
    else:
        lines = [
            "# BreakoutAnalysis Combined Stock Screening Report",
            "",
            f"Generated: {generated_at.isoformat(timespec='seconds')}",
            "",
            "## Overview",
            "",
            "| Screener | Server Matches | After Local Filters | After History Filter | Notes |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
        for snapshot in snapshots:
            stats = snapshot.get("stats", {})
            label = "Premarket gap" if snapshot.get("screener_type") == "premarket" else "Regular market gainers"
            note = "Auto mode uses this before 9:30 AM US/Eastern" if snapshot.get("screener_type") == "premarket" else "Broader regular-market gainers scan"
            lines.append(
                f"| {label} | {_fmt_count(stats.get('active_screener_total_count'))} | "
                f"{_fmt_count(stats.get('after_local_filters'))} | {_fmt_count(stats.get('after_history_filter'))} | {note} |"
            )
        lines.append("")

    for snapshot in snapshots:
        lines.extend([
            "---",
            "",
            render_screening_markdown(snapshot, generated_at, language, sample_limit).rstrip(),
            "",
        ])
    return "\n".join(lines).rstrip() + "\n"


def render_screening_markdown(
    snapshot: dict,
    generated_at: datetime,
    language: str | None = None,
    sample_limit: int = 25,
) -> str:
    zh = _is_chinese_language(language)
    stats = snapshot.get("stats", {})
    screener_type = snapshot.get("screener_type", "market")
    final_candidates = snapshot.get("final_candidates", [])
    review_rows = snapshot.get("review_rows", [])
    raw_preview = snapshot.get("raw_preview", [])
    error = snapshot.get("error")

    if zh:
        title = "# BreakoutAnalysis 全市场筛选报告"
        screener_label = "盘前跳空筛选器" if screener_type == "premarket" else "盘中涨幅筛选器"
        lines = [
            title,
            "",
            f"生成时间: {generated_at.isoformat(timespec='seconds')}",
            f"美东时间: {snapshot.get('generated_at_eastern', 'N/A')}",
            f"当前筛选器: {screener_label}",
            "",
            "## 筛选流水",
            "",
            "| 阶段 | 数量 | 说明 |",
            "| --- | ---: | --- |",
            f"| TradingView America 市场估算 | {_fmt_count(stats.get('universe_total_count'))} | 无项目条件的市场池估算，来自 TradingView totalCount |",
            f"| TradingView 服务端初筛命中 | {_fmt_count(stats.get('active_screener_total_count'))} | 项目的基础价格、涨幅、成交量等条件 |",
            f"| API 本次返回行数 | {_fmt_count(stats.get('api_rows_returned'))} | 当前请求最多返回前 150 行 |",
            f"| 本地行业/市值/动态涨幅过滤后 | {_fmt_count(stats.get('after_local_filters'))} | 项目代码里的二次过滤 |",
            f"| Alpaca 历史质量过滤后 | {_fmt_count(stats.get('after_history_filter'))} | 剔除长期大幅下跌且未修复的标的 |",
            "",
            "## 当前项目筛选条件",
            "",
        ]
        if error:
            lines.extend([
                "## 接口错误",
                "",
                f"TradingView 筛选接口本次请求失败: `{_cell(error)}`",
                "",
            ])
        lines.extend(_render_filter_lines(snapshot.get("filters", []), zh=True))
        lines.extend([
            "",
            "## 最终候选",
            "",
        ])
        lines.extend(_render_records_table(final_candidates, sample_limit, zh=True))
        lines.extend([
            "",
            "## 初筛股票与过滤原因",
            "",
        ])
        lines.extend(_render_review_table(review_rows, sample_limit, zh=True))
        lines.extend([
            "",
            "## TradingView 初筛 Top 样本",
            "",
        ])
        lines.extend(_render_records_table(raw_preview, sample_limit, zh=True))
        lines.extend([
            "",
            "说明: 如果最终候选为 0，表示当前时点没有股票同时满足项目的服务端条件、本地行业/市值/动态涨幅条件和 Alpaca 历史质量过滤。本报告仅用于筛选观察，不构成投资建议。",
        ])
    else:
        lines = [
            "# BreakoutAnalysis Full Screening Report",
            "",
            f"Generated: {generated_at.isoformat(timespec='seconds')}",
            f"US/Eastern: {snapshot.get('generated_at_eastern', 'N/A')}",
            f"Active screener: {screener_type}",
            "",
            "## Pipeline",
            "",
            "| Stage | Count | Notes |",
            "| --- | ---: | --- |",
            f"| TradingView America universe estimate | {_fmt_count(stats.get('universe_total_count'))} | Approximate totalCount with no project filters |",
            f"| TradingView server-side matches | {_fmt_count(stats.get('active_screener_total_count'))} | Base project filters |",
            f"| API rows returned | {_fmt_count(stats.get('api_rows_returned'))} | Current request returns up to 150 rows |",
            f"| After local filters | {_fmt_count(stats.get('after_local_filters'))} | Local sector/cap/dynamic filters |",
            f"| After Alpaca history filter | {_fmt_count(stats.get('after_history_filter'))} | Long-term quality filter |",
            "",
            "## Filters",
            "",
        ]
        if error:
            lines.extend([
                "## API Error",
                "",
                f"TradingView screener request failed: `{_cell(error)}`",
                "",
            ])
        lines.extend(_render_filter_lines(snapshot.get("filters", []), zh=False))
        lines.extend(["", "## Final Candidates", ""])
        lines.extend(_render_records_table(final_candidates, sample_limit, zh=False))
        lines.extend(["", "## Review Rows And Reasons", ""])
        lines.extend(_render_review_table(review_rows, sample_limit, zh=False))
        lines.extend(["", "## TradingView Initial Top Sample", ""])
        lines.extend(_render_records_table(raw_preview, sample_limit, zh=False))

    return "\n".join(lines).rstrip() + "\n"


def _resolve_screener_type(screener: str, now_eastern: datetime) -> str:
    if screener in {"premarket", "market"}:
        return screener
    return "premarket" if is_premarket_hours(now_eastern) else "market"


def _build_payload(config: dict, screener_type: str) -> dict:
    if screener_type == "premarket":
        return build_premarket_payload()
    return build_market_payload(config.get("screeners", {}).get("filters", {}))


def _headers(config: dict) -> dict:
    headers = dict(config.get("screeners", {}).get("browser_headers", {"Content-Type": "application/json"}))
    headers.setdefault("Content-Type", "application/json")
    return headers


def _post_scan(payload: dict, headers: dict, retries: int = 3) -> dict:
    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.post(API_URL, headers=headers, json=payload, timeout=20)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as exc:
            last_exc = exc
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            if status_code and status_code < 500:
                break
            if attempt < retries:
                time.sleep(attempt * 1.5)
    raise last_exc


def _error_snapshot(
    now_utc: datetime,
    now_eastern: datetime,
    screener_type: str,
    payload: dict,
    universe_count: int | None,
    exc: Exception,
) -> dict:
    return {
        "generated_at_utc": now_utc.isoformat(),
        "generated_at_eastern": now_eastern.isoformat(),
        "screener_type": screener_type,
        "api_url": API_URL,
        "filters": payload.get("filter", []),
        "sort": payload.get("sort", {}),
        "range": payload.get("range", []),
        "error": str(exc),
        "stats": {
            "universe_total_count": universe_count,
            "active_screener_total_count": 0,
            "api_rows_returned": 0,
            "after_local_filters": 0,
            "after_history_filter": 0,
            "local_rejected": 0,
            "history_rejected": 0,
            "history_filter_enabled": False,
        },
        "raw_preview": [],
        "local_preview": [],
        "final_candidates": [],
        "review_rows": [],
    }


def _fetch_universe_count(headers: dict) -> int | None:
    payload = {
        "filter": [],
        "options": {"lang": "en"},
        "markets": ["america"],
        "symbols": {"query": {"types": []}, "tickers": []},
        "columns": ["name"],
        "sort": {"sortBy": "market_cap_basic", "sortOrder": "desc"},
        "range": [0, 1],
    }
    try:
        return _post_scan(payload, headers).get("totalCount")
    except Exception:
        return None


def _rows_to_dataframe(rows: list[dict], columns: list[str]) -> pd.DataFrame:
    processed = []
    for row in rows:
        values = row.get("d", [])
        if len(values) == len(columns):
            processed.append(dict(zip(columns, values)))
    return pd.DataFrame(processed)


def _apply_local_filters(raw_df: pd.DataFrame, screener_type: str, config: dict) -> tuple[pd.DataFrame, list[dict], dict]:
    if raw_df.empty:
        return raw_df, [], {"local_rejected": 0}

    accepted_indexes = []
    review_rows = []
    local_rejected = 0
    fc = config.get("screeners", {}).get("filters", {})

    for index, row in raw_df.iterrows():
        keep, reason = _local_filter_decision(row, screener_type, fc)
        if keep:
            accepted_indexes.append(index)
        else:
            local_rejected += 1
        review_rows.append(_review_row_from_raw(row, screener_type, "本地过滤通过" if keep else "本地过滤淘汰", reason))

    return raw_df.loc[accepted_indexes].copy(), review_rows, {"local_rejected": local_rejected}


def _local_filter_decision(row: pd.Series, screener_type: str, filters_config: dict) -> tuple[bool, str]:
    sector = row.get("sector")
    market_cap = _to_float(row.get("market_cap_basic"))

    if screener_type == "premarket":
        if sector in {"Electronic Technology", "Technology Services"}:
            return True, "科技相关行业通过本地行业/市值过滤"
        min_market_cap = filters_config.get("min_market_cap_non_tech", 200_000_000)
        if market_cap is not None and market_cap > min_market_cap:
            return True, f"非科技行业但市值高于 {min_market_cap:,}"
        return False, f"非科技行业且市值不高于 {min_market_cap:,}"

    if sector not in {"Electronic Technology", "Technology Services"}:
        min_market_cap = filters_config.get("min_market_cap_non_tech", 200_000_000)
        if market_cap is None or market_cap <= min_market_cap:
            return False, f"非科技行业且市值不高于 {min_market_cap:,}"

    change = _to_float(row.get("change"))
    large_cap_threshold = filters_config.get("large_cap_threshold", 10_000_000_000)
    large_cap_min_change = filters_config.get("large_cap_min_change_percent", 6)
    small_cap_min_change = filters_config.get("small_cap_min_change_percent", 10)
    if market_cap is None or change is None:
        return False, "缺少市值或涨幅，无法通过动态涨幅过滤"
    threshold = large_cap_min_change if market_cap > large_cap_threshold else small_cap_min_change
    if change > threshold:
        return True, f"涨幅 {change:.2f}% 高于动态阈值 {threshold}%"
    return False, f"涨幅 {change:.2f}% 不高于动态阈值 {threshold}%"


def _apply_history_filter(
    normalized_df: pd.DataFrame,
    review_rows: list[dict],
    include_history: bool,
) -> tuple[pd.DataFrame, list[dict], dict]:
    if normalized_df.empty or not include_history:
        return normalized_df, review_rows, {"history_rejected": 0, "history_filter_enabled": include_history}

    try:
        alpaca_client = AlpacaClient()
    except Exception as exc:
        for row in review_rows:
            if row.get("local_status") == "本地过滤通过":
                row["history_status"] = "历史过滤跳过"
                row["history_reason"] = f"Alpaca 初始化失败: {exc}"
        return normalized_df, review_rows, {"history_rejected": 0, "history_filter_enabled": False}

    keep_tickers = []
    history_rejected = 0
    review_by_ticker = {row.get("ticker"): row for row in review_rows}

    for _, row in normalized_df.iterrows():
        ticker = row.get("Ticker")
        keep, reason, metrics = _history_filter_decision(row, alpaca_client)
        review = review_by_ticker.get(ticker)
        if review:
            review["history_status"] = "历史过滤通过" if keep else "历史过滤淘汰"
            review["history_reason"] = reason
            review.update(metrics)
        if keep:
            keep_tickers.append(ticker)
        else:
            history_rejected += 1

    return normalized_df[normalized_df["Ticker"].isin(keep_tickers)].copy(), review_rows, {
        "history_rejected": history_rejected,
        "history_filter_enabled": True,
    }


def _history_filter_decision(row: pd.Series, alpaca_client: AlpacaClient) -> tuple[bool, str, dict]:
    ticker = row.get("Ticker")
    price = _to_float(row.get("Price"))
    sma200 = _to_float(row.get("SMA200"))
    if price is not None and sma200 is not None and price > sma200:
        return True, f"价格 {price:.2f} 高于 SMA200 {sma200:.2f}", {}

    hist_data = alpaca_client.get_historical_price_change(ticker)
    metrics = {
        "history_current_price": hist_data.get("current_price"),
        "history_change_1y": hist_data.get("change_1y"),
        "history_change_5y": hist_data.get("change_5y"),
    }
    if hist_data.get("error"):
        return True, f"历史数据不可用，按项目逻辑保留: {hist_data['error']}", metrics

    change_1y = hist_data.get("change_1y")
    change_5y = hist_data.get("change_5y")
    if change_1y is not None and change_1y < -70:
        return False, f"1 年跌幅 {change_1y:.2f}% 小于 -70%", metrics
    if change_5y is not None and change_5y < -80 and not (change_1y is not None and change_1y > 0):
        return False, f"5 年跌幅 {change_5y:.2f}% 小于 -80%，且 1 年涨幅未转正", metrics
    return True, "未触发长期弱势淘汰规则", metrics


def _review_row_from_raw(row: pd.Series, screener_type: str, local_status: str, local_reason: str) -> dict:
    change_field = "premarket_change" if screener_type == "premarket" else "change"
    price_field = "premarket_close" if screener_type == "premarket" else "close"
    volume_field = "premarket_volume" if screener_type == "premarket" else "volume"
    return {
        "ticker": row.get("name"),
        "exchange": row.get("exchange"),
        "company": row.get("description"),
        "price": row.get(price_field),
        "change_percent": row.get(change_field),
        "volume": row.get(volume_field),
        "market_cap": row.get("market_cap_basic"),
        "sector": row.get("sector"),
        "local_status": local_status,
        "local_reason": local_reason,
    }


def _records_from_df(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    cleaned = df.where(pd.notna(df), None)
    return cleaned.to_dict(orient="records")


def _render_filter_lines(filters: list[dict], zh: bool) -> list[str]:
    if not filters:
        return ["- 无服务端过滤条件" if zh else "- No server-side filters."]
    lines = []
    for item in filters:
        left = item.get("left", "field")
        operation = item.get("operation", "op")
        right = item.get("right", "")
        if zh:
            lines.append(f"- `{left}` {operation} `{right}`")
        else:
            lines.append(f"- `{left}` {operation} `{right}`")
    return lines


def _render_records_table(records: list[dict], limit: int, zh: bool) -> list[str]:
    if not records:
        return ["暂无最终候选。" if zh else "No final candidates."]
    headers = ["代码", "公司", "价格", "涨幅", "成交量", "市值", "行业", "相对成交量"] if zh else [
        "Ticker", "Company", "Price", "Change", "Volume", "MarketCap", "Sector", "RelVolume"
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |",
    ]
    for record in records[:limit]:
        lines.append("| " + " | ".join([
            _cell(record.get("Ticker")),
            _cell(record.get("CompanyName")),
            _cell(_fmt_number(record.get("Price"))),
            _cell(_fmt_percent(record.get("ChangePercent"))),
            _cell(_fmt_large(record.get("Volume"))),
            _cell(_fmt_large(record.get("MarketCap"))),
            _cell(record.get("Sector")),
            _cell(_fmt_number(record.get("RelVolume"))),
        ]) + " |")
    return lines


def _render_review_table(rows: list[dict], limit: int, zh: bool) -> list[str]:
    if not rows:
        return ["暂无初筛行。" if zh else "No review rows."]
    headers = ["代码", "公司", "涨幅", "市值", "本地过滤", "历史过滤", "原因"] if zh else [
        "Ticker", "Company", "Change", "MarketCap", "Local", "History", "Reason"
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| --- | --- | ---: | ---: | --- | --- | --- |",
    ]
    for row in rows[:limit]:
        reason = row.get("history_reason") or row.get("local_reason")
        lines.append("| " + " | ".join([
            _cell(row.get("ticker")),
            _cell(row.get("company")),
            _cell(_fmt_percent(row.get("change_percent"))),
            _cell(_fmt_large(row.get("market_cap"))),
            _cell(row.get("local_status")),
            _cell(row.get("history_status", "未进入历史过滤" if zh else "Not reached")),
            _cell(reason),
        ]) + " |")
    return lines


def clean_for_json(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: clean_for_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean_for_json(item) for item in value]
    if isinstance(value, float) and pd.isna(value):
        return None
    return value


def _to_float(value) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _fmt_count(value) -> str:
    return "N/A" if value is None else str(value)


def _fmt_number(value) -> str:
    numeric = _to_float(value)
    if numeric is None:
        return "N/A"
    return f"{numeric:.2f}"


def _fmt_percent(value) -> str:
    numeric = _to_float(value)
    if numeric is None:
        return "N/A"
    return f"{numeric:.2f}%"


def _fmt_large(value) -> str:
    numeric = _to_float(value)
    if numeric is None:
        return "N/A"
    if abs(numeric) >= 1_000_000_000:
        return f"{numeric / 1_000_000_000:.2f}B"
    if abs(numeric) >= 1_000_000:
        return f"{numeric / 1_000_000:.2f}M"
    if abs(numeric) >= 1_000:
        return f"{numeric / 1_000:.1f}K"
    return f"{numeric:.2f}"


def _cell(value) -> str:
    text = "N/A" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _is_chinese_language(language: str | None) -> bool:
    if not language:
        return False
    normalized = str(language).strip().lower()
    return normalized in {"zh", "zh-cn", "chinese", "simplified chinese"} or "中文" in normalized

# Refactoring

# Code improvement

# Refactoring

# Code improvement

# Code improvement

# Code improvement

# Code improvement

# Added documentation

# Small fix

# Code update

# Final update

# Final update

# 重构

# 添加验证

# 重构代码

# 改进错误处理

# 添加验证

# 添加验证

# 修复边界情况 - 67

# 修复边界情况 - 166

# 改进错误处理 - 59

# 改进错误处理 - 147

# 更新文档 - 271

# 优化性能 - 285

# 改进错误处理 - 369

# 改进错误处理 - 589

# 改进错误处理 - 596

# 补充提交 139
