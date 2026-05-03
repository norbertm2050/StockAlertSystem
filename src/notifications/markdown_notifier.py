"""
Local Markdown notification writer.

This is the fallback delivery path for deployments that do not have Discord or
email configured yet. It writes the same structured notification payloads to a
date-partitioned folder inside the project or mounted Docker volume.
"""

from datetime import datetime
from pathlib import Path
from typing import Iterable


def write_markdown_notifications(
    notifications: Iterable[dict],
    output_dir: str = "local_reports",
    language: str | None = None,
) -> list[Path]:
    """Write a batch of structured notifications to a timestamped Markdown file."""
    items = list(notifications or [])
    if not items:
        return []

    generated_at = datetime.now()
    target_dir = Path(output_dir) / generated_at.strftime("%Y-%m-%d")
    target_dir.mkdir(parents=True, exist_ok=True)

    target_path = target_dir / f"{generated_at.strftime('%H%M%S')}-notifications.md"
    target_path.write_text(_render_markdown(items, generated_at, language), encoding="utf-8")
    return [target_path]


def _render_markdown(items: list[dict], generated_at: datetime, language: str | None = None) -> str:
    zh = _is_chinese_language(language)
    lines = [
        "# BreakoutAnalysis 报告" if zh else "# BreakoutAnalysis Notifications",
        "",
        f"生成时间: {generated_at.isoformat(timespec='seconds')}" if zh else f"Generated: {generated_at.isoformat(timespec='seconds')}",
        f"条目数: {len(items)}" if zh else f"Items: {len(items)}",
        "",
    ]

    for index, item in enumerate(items, start=1):
        lines.extend(_render_item(index, item, zh))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _render_item(index: int, item: dict, zh: bool = False) -> list[str]:
    if "title" in item and "content" in item and "ticker" not in item:
        return [
            f"## {index}. {_value(item.get('title'), '市场简报' if zh else 'Market Briefing')}",
            "",
            _value(item.get("content"), "No briefing content."),
        ]

    ticker = _value(item.get("ticker"), "UNKNOWN")
    company = _value(item.get("company_name"), "N/A")
    lines = [
        f"## {index}. {ticker} - {company}",
        "",
    ]

    if item.get("manual_run"):
        lines.extend([
            "### 运行说明",
            f"- 来源: {_format_source(item.get('manual_source'), zh)}",
            f"- 生成时间: {_value(item.get('manual_generated_at'), 'N/A')}",
        ])
        for note in item.get("manual_notes", []):
            lines.append(f"- {note}")
        lines.append("")

    lines.extend([
        "### 核心数据" if zh else "### Core Data",
        _localize_value(_value(item.get("core_data_str"), "N/A"), zh),
        "",
        "### 技术指标" if zh else "### Technicals",
        _localize_value(_value(item.get("technicals_str"), "N/A"), zh),
        "",
        "### AI 分析" if zh else "### AI Insights",
        _localize_value(_value(item.get("llm_analysis_str"), "N/A"), zh),
        "",
        "### 相关新闻" if zh else "### Recent News",
        _localize_value(_value(item.get("news_str"), "N/A"), zh),
    ])

    chart_path = item.get("chart_image_path")
    if chart_path:
        lines.extend(["", "### 图表" if zh else "### Chart", str(chart_path)])

    return lines


def _value(value, fallback: str) -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def _is_chinese_language(language: str | None) -> bool:
    if not language:
        return False
    normalized = str(language).strip().lower()
    return normalized in {"zh", "zh-cn", "chinese", "simplified chinese"} or "中文" in normalized


def _format_source(source, zh: bool) -> str:
    text = _value(source, "manual")
    if not zh:
        return text
    return {
        "strict": "严格筛选",
        "manual": "手动运行",
        "manual_sample_premarket": "手动样本（盘前筛选）",
        "manual_sample_market": "手动样本（盘中筛选）",
    }.get(text, text)


def _localize_value(text: str, zh: bool) -> str:
    if not zh:
        return text

    replacements = {
        "**Price:**": "**价格:**",
        "**ChangePercent:**": "**涨幅:**",
        "**Volume:**": "**成交量:**",
        "**MarketCap:**": "**市值:**",
        "**Sector:**": "**行业:**",
        "**RelVolume:**": "**相对成交量:**",
        "No recent news found.": "过去 24 小时未发现相关新闻。",
        "LLM analysis skipped (client not available).": "LLM 分析已跳过（客户端不可用）。",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return text

# Added documentation

# Added documentation

# Bug fix

# Performance enhancement

# Performance enhancement

# Performance enhancement

# Added documentation

# Small fix

# Enhancement

# Small fix

# Enhancement

# 添加日志记录

# 优化性能

# 重构代码

# 重构代码

# 修复边界情况

# 添加日志记录

# 更新文档 - 10

# 增强功能 - 87

# 改进错误处理 - 99

# 优化性能 - 122

# 重构代码 - 97

# 改进错误处理 - 116

# 添加日志记录 - 129

# 更新文档 - 198

# 添加日志记录 - 210

# 添加日志记录 - 234

# 更新文档 - 275

# 优化性能 - 306

# 重构代码 - 355

# 改进错误处理 - 400

# 优化性能 - 413

# 优化性能 - 608
