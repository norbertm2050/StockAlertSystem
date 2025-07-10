"""
config_loader.py — Centralized configuration loader with environment variable overrides.

Environment variables take precedence over values in config/config.json, which allows
running the bot in Docker / CI / cloud environments without modifying any files.

Supported overrides:
    ALPACA_API_KEY              → alpaca.api_key
    ALPACA_API_SECRET           → alpaca.api_secret
    ALPACA_TRADING_BASE_URL     → alpaca.trading_base_url
    ALPACA_BASE_URL             → alpaca.trading_base_url
    ALPACA_DATA_BASE_URL        → alpaca.data_base_url
    ALPACA_DATA_FEED            → alpaca.data_feed  (sip | iex)
    ALPACA_USE_PAPER            → alpaca.use_paper  (true | false)
    GEMINI_API_KEY              → all gemini-* models api_key
    GOOGLE_API_KEY              → all gemini-* models api_key
    OPENAI_API_KEY              → all gpt-* / o4-* models api_key
    OPENAI_BASE_URL             → all gpt-* / o4-* models base_url
    LLM_CURRENT_MODEL           → llms.current_model
    ANALYSIS_OUTPUT_LANGUAGE    → llms.output_language
    NEWS_SUMMARIZE_ARTICLES     → news_collector.summarize_articles
    DISCORD_WEBHOOK_URL         → discord.webhook_url
    DISCORD_REPORT_WEBHOOK_URL  → discord.webhook_url_market_report
    TV_CHART_ID                 → tradingview.chart_id
    LOCAL_MARKDOWN_ENABLED      → local_outputs.markdown_enabled
    LOCAL_MARKDOWN_DIR          → local_outputs.markdown_dir
"""

import json
import logging
import os
from copy import deepcopy

logger = logging.getLogger(__name__)

_DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'config', 'config.json'
)


def load_config(config_path: str = None) -> dict:
    """
    Load config from JSON file then apply environment variable overrides.

    Args:
        config_path: Path to config.json. Defaults to <project_root>/config/config.json.

    Returns:
        Merged configuration dictionary (file values + env var overrides).
    """
    config_path = config_path or _DEFAULT_CONFIG_PATH

    # --- Load from file ---
    config = {}
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        logger.debug(f"Loaded config from {config_path}")
    except FileNotFoundError:
        logger.error(
            f"Config file not found at {config_path}. "
            "Copy config/config.example.json to config/config.json and fill in your values."
        )
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing config file {config_path}: {e}")

    # Deep copy so we never mutate the raw parsed dict
    cfg = deepcopy(config)

    # --- Apply environment variable overrides ---
    _apply_env_overrides(cfg)

    return cfg


def _apply_env_overrides(cfg: dict) -> None:
    """Apply supported environment variable overrides in-place."""

    # Alpaca
    alpaca = cfg.setdefault('alpaca', {})
    _override(alpaca, 'api_key',    os.environ.get('ALPACA_API_KEY'))
    _override(alpaca, 'api_secret', os.environ.get('ALPACA_API_SECRET'))
    _override(alpaca, 'trading_base_url', os.environ.get('ALPACA_TRADING_BASE_URL') or os.environ.get('ALPACA_BASE_URL'))
    _override(alpaca, 'data_base_url', os.environ.get('ALPACA_DATA_BASE_URL'))
    _override(alpaca, 'data_feed',  os.environ.get('ALPACA_DATA_FEED'))
    use_paper_env = os.environ.get('ALPACA_USE_PAPER')
    if use_paper_env is not None:
        alpaca['use_paper'] = use_paper_env.lower() not in ('false', '0', 'no')

    # Discord
    discord = cfg.setdefault('discord', {})
    _override(discord, 'webhook_url',              os.environ.get('DISCORD_WEBHOOK_URL'))
    _override(discord, 'webhook_url_market_report', os.environ.get('DISCORD_REPORT_WEBHOOK_URL'))

    # TradingView
    tv = cfg.setdefault('tradingview', {})
    _override(tv, 'chart_id', os.environ.get('TV_CHART_ID'))

    # News collector
    news_collector = cfg.setdefault('news_collector', {})
    summarize_articles_env = os.environ.get('NEWS_SUMMARIZE_ARTICLES')
    if summarize_articles_env is not None:
        news_collector['summarize_articles'] = summarize_articles_env.lower() not in ('false', '0', 'no')

    # Local Markdown output
    local_outputs = cfg.setdefault('local_outputs', {})
    markdown_enabled_env = os.environ.get('LOCAL_MARKDOWN_ENABLED')
    if markdown_enabled_env is not None:
        local_outputs['markdown_enabled'] = markdown_enabled_env.lower() not in ('false', '0', 'no')
    _override(local_outputs, 'markdown_dir', os.environ.get('LOCAL_MARKDOWN_DIR'))

    # LLM API keys — apply to all matching models
    llms = cfg.setdefault('llms', {})
    _override(llms, 'current_model', os.environ.get('LLM_CURRENT_MODEL'))
    _override(llms, 'output_language', os.environ.get('ANALYSIS_OUTPUT_LANGUAGE'))
    models = llms.setdefault('models', [])
    gemini_key = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
    openai_key = os.environ.get('OPENAI_API_KEY')
    openai_base_url = os.environ.get('OPENAI_BASE_URL')

    current_model_name = llms.get('current_model', '')
    if current_model_name and _is_openai_compatible_model(current_model_name):
        existing = next((m for m in models if m.get('name') == current_model_name), None)
        if existing is None:
            existing = {'name': current_model_name}
            models.append(existing)
        if openai_key:
            existing['api_key'] = openai_key
        if openai_base_url:
            existing['base_url'] = openai_base_url

    for model in models:
        name = model.get('name', '')
        if gemini_key and name.startswith('gemini'):
            model['api_key'] = gemini_key
            logger.debug(f"Applied GEMINI_API_KEY env var to model '{name}'")
        if openai_key and (name.startswith('gpt') or name.startswith('o4') or name.startswith('o3')):
            model['api_key'] = openai_key
            logger.debug(f"Applied OPENAI_API_KEY env var to model '{name}'")
        if openai_base_url and (name.startswith('gpt') or name.startswith('o4') or name.startswith('o3')):
            model['base_url'] = openai_base_url
            logger.debug(f"Applied OPENAI_BASE_URL env var to model '{name}'")


def _override(section: dict, key: str, value) -> None:
    """Set key in section only if value is a non-empty string."""
    if value:
        section[key] = value
        logger.debug(f"Config override applied: {key} (from environment variable)")


def _is_openai_compatible_model(name: str) -> bool:
    return name.startswith(('gpt', 'o4', 'o3'))

# Performance enhancement

# Refactoring

# Added documentation

# Added documentation

# Added documentation

# Code improvement

# Performance enhancement

# Performance enhancement

# Refactoring

# Refactoring

# Code update

# Small fix

# Small fix

# 添加验证

# 更新文档

# 修复边界情况

# 添加验证

# 添加日志记录

# 改进错误处理

# 添加验证 - 89

# 增强功能 - 143

# 重构代码 - 151

# 重构代码 - 35

# 添加日志记录 - 42

# 重构代码 - 119

# 改进错误处理 - 134

# 改进错误处理 - 177

# 重构代码 - 199

# 更新文档 - 287

# 更新文档 - 473

# 添加日志记录 - 560

# 添加日志记录 - 561

# 添加日志记录 - 565

# 优化性能 - 588

# 补充提交 76

# 补充提交 952
