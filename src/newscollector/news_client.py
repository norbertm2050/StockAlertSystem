"""
Client for fetching news from TradingView news-mediator API.
"""
import json
import logging
import requests
import sys
import os
from datetime import datetime, timedelta
from urllib.parse import urlencode
from requests import HTTPError

# --- Add project root to sys.path for direct script execution & consistent imports ---
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
# --- End of path addition ---

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Import necessary components using absolute path from src
# Note: This still relies on AlpacaClient existing at src.utils.alpaca_client
from src.utils.alpaca_client import AlpacaClient

class NewsClient:
    """Client for fetching news from TradingView news-mediator API"""

    def __init__(self, alpaca_client: AlpacaClient): # Added type hint
        """
        Initialize the NewsClient with an AlpacaClient instance.

        Args:
            alpaca_client: An instance of AlpacaClient for resolving exchange symbols
        """
        self.alpaca_client = alpaca_client
        self.base_url = "https://news-mediator.tradingview.com/news-flow/v2/news"

    def _build_exchange_symbol(self, symbol, exchange=None):
        """Build a TradingView exchange:symbol identifier from screener data."""
        ticker = str(symbol).strip().upper()
        if not exchange:
            return None

        exchange_text = str(exchange).strip().upper()
        if not exchange_text or exchange_text == "N/A":
            return None

        if ":" in exchange_text:
            prefix, maybe_symbol = exchange_text.split(":", 1)
            return f"{prefix}:{maybe_symbol or ticker}"

        return f"{exchange_text}:{ticker}"

    def _build_news_url(self, exchange_symbol):
        params = {
            'filter': [
                'lang:en',
                'market:stock',
                'market_country:US',
                f'symbol:{exchange_symbol}'
            ],
            'client': 'screener',
            'streaming': 'false'
        }
        return f"{self.base_url}?{urlencode(params, doseq=True)}"

    def _parse_news_response(self, news_data, symbol, back_hours):
        current_time = datetime.now()
        time_threshold = current_time - timedelta(hours=back_hours)
        time_threshold_unix = int(time_threshold.timestamp())

        filtered_news = []
        if 'items' in news_data:
            for item in news_data['items']:
                published_time = item.get('published', 0)
                if published_time >= time_threshold_unix:
                    story_path = item.get('storyPath', '')
                    if story_path:
                        item['full_url'] = f"https://www.tradingview.com{story_path}"

                    filtered_news.append(item)

            if filtered_news:
                filtered_news.sort(key=lambda x: x.get('published', 0), reverse=True)
                latest_news = filtered_news[:3]
                logging.info(
                    f"Found {len(filtered_news)} news items for {symbol}, "
                    f"returning latest {len(latest_news)} from the last {back_hours} hours"
                )
            else:
                latest_news = []
                logging.info(f"Found 0 news items for {symbol} in the last {back_hours} hours")
        else:
            logging.warning(f"No news items found in response for {symbol}")
            latest_news = []

        return latest_news

    def get_news_for_symbol(self, symbol, back_hours=24, exchange=None):
        """
        Get news for a specific symbol within the specified time window
        
        Args:
            symbol (str): Stock symbol without exchange prefix
            back_hours (int): Number of hours to look back for news
            exchange (str): Optional TradingView exchange prefix, such as NYSE
            
        Returns:
            list: List of news articles matching criteria
        """
        try:
            candidates = []
            exchange_symbol = self._build_exchange_symbol(symbol, exchange)
            if exchange_symbol:
                candidates.append(exchange_symbol)

            # Use Alpaca as a legacy fallback only. Paper endpoints can return
            # unhelpful exchange metadata, while TradingView screener rows already
            # contain the exchange that its news API expects.
            if not exchange_symbol:
                alpaca_exchange_symbol = self.alpaca_client.get_exchange_symbol(symbol)
                if alpaca_exchange_symbol and alpaca_exchange_symbol not in candidates:
                    candidates.append(alpaca_exchange_symbol)

            for fallback_exchange in ("NASDAQ", "NYSE", "AMEX", "ARCA"):
                fallback_symbol = f"{fallback_exchange}:{str(symbol).strip().upper()}"
                if fallback_symbol not in candidates:
                    candidates.append(fallback_symbol)

            for candidate in candidates:
                url = self._build_news_url(candidate)
                logging.info(f"Requesting news from: {url}")

                try:
                    response = requests.get(url, timeout=10)
                    response.raise_for_status()
                except HTTPError as http_error:
                    status_code = http_error.response.status_code if http_error.response is not None else None
                    if status_code == 422:
                        logging.warning(f"TradingView rejected news symbol {candidate}; trying next exchange if available.")
                        continue
                    raise

                logging.info(f"Resolved {symbol} news query to {candidate}")
                return self._parse_news_response(response.json(), symbol, back_hours)

            logging.warning(f"TradingView rejected all exchange candidates for {symbol}; returning no news.")
            return []

        except Exception as e:
            logging.error(f"Error fetching news for {symbol}: {e}")
            return []
            
    def get_general_us_news(self, back_hours=1):
        """
        Get general US stock market news within the specified time window
        
        Args:
            back_hours (int): Number of hours to look back for news
            
        Returns:
            list: List of news articles matching criteria
        """
        try:
            # Calculate time threshold
            current_time = datetime.now()
            time_threshold = current_time - timedelta(hours=back_hours)
            time_threshold_unix = int(time_threshold.timestamp())
            
            # Use the general US news URL
            url = "https://news-mediator.tradingview.com/news-flow/v2/news?filter=lang:en&filter=market:stock&filter=market_country:US&client=screener&streaming=false"
            logging.info(f"Requesting general US news from: {url}")
            
            # Make request to TradingView API
            response = requests.get(url)
            response.raise_for_status()  # Raise exception for HTTP errors
            
            # Parse response
            news_data = response.json()
            
            # Filter by time
            filtered_news = []
            if 'items' in news_data:
                for item in news_data['items']:
                    published_time = item.get('published', 0)
                    if published_time >= time_threshold_unix:
                        # Add full article URL
                        story_path = item.get('storyPath', '')
                        if story_path:
                            item['full_url'] = f"https://www.tradingview.com{story_path}"
                        
                        filtered_news.append(item)
                
                # Limit to top 5 news items
                top_5_news = filtered_news[:5]
                logging.info(f"Found {len(filtered_news)} general US news items, returning top {len(top_5_news)} from the last {back_hours} hours")
            else:
                logging.warning("No general news items found in response")
                top_5_news = [] # Ensure we return an empty list if no items found
            
            return top_5_news
            
        except Exception as e:
            logging.error(f"Error fetching general US news: {e}")
            return []

# Bug fix

# Bug fix

# Added documentation

# Code improvement

# Bug fix

# Enhancement

# Improvement

# Code update

# Final update

# 改进错误处理

# 增强功能

# 优化性能 - 6

# 修复边界情况 - 42

# 修复边界情况 - 45

# 添加验证 - 69

# 优化性能 - 85

# 重构代码 - 92

# 重构代码 - 138

# 添加验证 - 201

# 修复边界情况 - 212

# 添加日志记录 - 28

# 更新文档 - 66

# 添加日志记录 - 122

# 改进错误处理 - 151

# 重构代码 - 249

# 重构代码 - 327

# 重构代码 - 349

# 优化性能 - 357

# 重构代码 - 393

# 更新文档 - 486

# 优化性能 - 556

# 改进错误处理 - 584

# 补充提交 402
