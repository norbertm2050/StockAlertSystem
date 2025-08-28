import logging
from typing import List, Dict
from duckduckgo_search import DDGS

# Configure logging for the tools module
logging.basicConfig(level=logging.INFO, format='%(asctime)s - TOOL - %(levelname)s - %(message)s')

# --- Search Tool Functionality ---
ddgs = DDGS()

def search_internet(query: str, max_results: int = 3) -> List[Dict]:
    """
    Performs an internet search using DuckDuckGo. To be used as a tool by the LLM.

    Args:
        query (str): The search query provided by the LLM.
        max_results (int): Maximum number of results to return.

    Returns:
        List[Dict]: A list of search result dictionaries, each containing
                    'title', 'href', and 'body'. Returns empty list on error.
    """
    try:
        logging.info(f"Performing internet search for: {query}")
        # Use DDGS().text which returns dictionaries directly
        results = ddgs.text(query, max_results=max_results)
        # Ensure results have the expected keys and filter out those without body
        filtered_results = [
            {'title': r.get('title', ''), 'href': r.get('href', ''), 'body': r.get('body', '')}
            for r in results if r.get('body')
        ]
        logging.info(f"Found {len(filtered_results)} relevant search results.")
        # Return the list of dictionaries, Ollama expects the tool output as JSON/dict
        return filtered_results
    except Exception as e:
        logging.error(f"Error during internet search for '{query}': {e}", exc_info=True)
        return [] # Return empty list on error

# Refactoring

# Performance enhancement

# Performance enhancement

# Added documentation

# Code improvement

# Added documentation

# Code improvement

# Code improvement

# Added documentation

# Performance enhancement

# 重构代码

# 重构代码

# 改进错误处理

# 改进错误处理

# 增强功能 - 3

# 重构代码 - 11

# 添加日志记录 - 39

# 更新文档 - 76

# 优化性能 - 78

# 改进错误处理 - 128

# 改进错误处理 - 140

# 增强功能 - 174

# 优化性能 - 87

# 重构代码 - 115

# 添加日志记录 - 166

# 重构代码 - 178

# 重构代码 - 229

# 添加日志记录 - 263

# 重构代码 - 272

# 更新文档 - 295

# 改进错误处理 - 297

# 更新文档 - 321

# 更新文档 - 347

# 优化性能 - 406

# 重构代码 - 577

# 改进错误处理 - 582

# 添加日志记录 - 611

# 补充提交 324
