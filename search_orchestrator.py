#!/usr/bin/env python3
"""小h搜索编排器 — 蒸馏自AnySearch设计模式
不依赖AnySearch API，用已有工具实现：意图路由+并行多源+内容清洗+来源标注

用法:
  python3 search_orchestrator.py "MiniMax H3 video generation optimization"
  python3 search_orchestrator.py "LoRA fine-tuning best practices" --sources code,academic
"""
import sys, os, json, asyncio, subprocess, re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from urllib.parse import quote

# 意图分类规则
INTENT_RULES = {
    "code": ["github", "代码", "实现", "python", "javascript", "golang", "rust", "API", "SDK", "框架", "仓库", "bug", "error", "stack"],
    "academic": ["论文", "paper", "arxiv", "研究", "算法", "模型", "训练", "loss", "benchmark", "论文", "DOI", "会议"],
    "finance": ["股票", "融资", "估值", "营收", "财报", "定价", "市场", "竞品分析", "商业模式", "收入"],
    "social": ["小红书", "微博", "推特", "twitter", "reddit", "抖音", "知乎", "评论", "口碑"],
    "general": [],  # 默认
}

def classify_intent(query: str) -> list:
    """分类查询意图，返回需要路由的数据源列表"""
    q = query.lower()
    sources = ["general"]  # 总是包含通用搜索
    for intent, keywords in INTENT_RULES.items():
        if intent == "general":
            continue
        if any(kw.lower() in q for kw in keywords):
            sources.append(intent)
    return list(set(sources))

def search_general(query: str, limit: int = 3) -> list:
    """通用搜索 — 用web_search"""
    try:
        from hermes_tools import web_search
        result = web_search(query, limit=limit)
        results = []
        for item in result.get("data", {}).get("web", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("description", "")[:300],
                "source_type": "general",
                "source_level": "G1",
            })
        return results
    except Exception as e:
        return [{"error": str(e), "source_type": "general"}]

def search_code(query: str, limit: int = 3) -> list:
    """代码搜索 — GitHub trending + web_search"""
    try:
        from hermes_tools import web_search
        result = web_search(f"site:github.com {query}", limit=limit)
        results = []
        for item in result.get("data", {}).get("web", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("description", "")[:300],
                "source_type": "code",
                "source_level": "G0" if "github.com" in item.get("url", "") else "G1",
            })
        return results
    except Exception as e:
        return [{"error": str(e), "source_type": "code"}]

def search_academic(query: str, limit: int = 3) -> list:
    """学术搜索 — arxiv + semantic scholar"""
    try:
        from hermes_tools import web_search
        result = web_search(f"site:arxiv.org {query}", limit=limit)
        results = []
        for item in result.get("data", {}).get("web", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("description", "")[:300],
                "source_type": "academic",
                "source_level": "G0" if "arxiv.org" in item.get("url", "") else "G1",
            })
        return results
    except Exception as e:
        return [{"error": str(e), "source_type": "academic"}]

def search_finance(query: str, limit: int = 3) -> list:
    """金融搜索"""
    try:
        from hermes_tools import web_search
        result = web_search(f"{query} 融资 营收 估值", limit=limit)
        results = []
        for item in result.get("data", {}).get("web", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("description", "")[:300],
                "source_type": "finance",
                "source_level": "G1",
            })
        return results
    except Exception as e:
        return [{"error": str(e), "source_type": "finance"}]

def extract_content(urls: list) -> dict:
    """内容预清洗 — 用web_extract提取干净正文"""
    try:
        from hermes_tools import web_extract
        result = web_extract(urls, char_limit=5000)
        cleaned = {}
        for r in result.get("results", []):
            if r.get("content"):
                cleaned[r["url"]] = {
                    "title": r.get("title", ""),
                    "content": r["content"][:3000],
                    "source_level": "G0" if any(d in r["url"] for d in ["github.com", "arxiv.org", "官方"]) else "G1",
                }
        return cleaned
    except Exception as e:
        return {"error": str(e)}

def deduplicate(results: list) -> list:
    """去重 — 按URL去重"""
    seen = set()
    deduped = []
    for r in results:
        url = r.get("url", "")
        if url and url not in seen:
            seen.add(url)
            deduped.append(r)
    return deduped

def rank_results(results: list) -> list:
    """排序 — G0 > G1 > G2"""
    level_order = {"G0": 0, "G1": 1, "G2": 2}
    return sorted(results, key=lambda x: level_order.get(x.get("source_level", "G2"), 2))

def orchestrate(query: str, max_sources: int = 3) -> dict:
    """主编排函数 — 意图分类→并行搜索→去重→排序→提取"""
    # 1. 意图分类
    sources = classify_intent(query)
    
    # 2. 并行搜索
    search_funcs = {
        "general": search_general,
        "code": search_code,
        "academic": search_academic,
        "finance": search_finance,
        "social": search_general,  # social暂用通用
    }
    
    all_results = []
    with ThreadPoolExecutor(max_workers=max_sources) as executor:
        futures = {}
        for src in sources[:max_sources]:
            func = search_funcs.get(src, search_general)
            futures[executor.submit(func, query)] = src
        
        for future in as_completed(futures):
            src = futures[future]
            try:
                results = future.result()
                all_results.extend(results)
            except Exception as e:
                all_results.append({"error": str(e), "source_type": src})
    
    # 3. 去重
    deduped = deduplicate([r for r in all_results if "error" not in r])
    
    # 4. 排序
    ranked = rank_results(deduped)
    
    # 5. 提取top3正文
    top_urls = [r["url"] for r in ranked[:3] if r.get("url")]
    extracted = extract_content(top_urls) if top_urls else {}
    
    return {
        "query": query,
        "intent_sources": sources,
        "total_found": len(deduped),
        "results": ranked[:10],
        "extracted_content": extracted,
        "timestamp": datetime.now().isoformat(),
    }

def format_markdown(result: dict) -> str:
    """格式化为Markdown输出"""
    lines = [f"# 搜索结果: {result['query']}\n"]
    lines.append(f"**意图路由**: {', '.join(result['intent_sources'])}")
    lines.append(f"**找到**: {result['total_found']}条结果\n")
    lines.append("---\n")
    
    for i, r in enumerate(result["results"][:10], 1):
        level = r.get("source_level", "G1")
        emoji = "🔵" if level == "G0" else "🟡" if level == "G1" else "⚪"
        lines.append(f"## {i}. {emoji} [{level}] {r.get('title', 'Untitled')}")
        lines.append(f"**URL**: {r.get('url', '')}")
        lines.append(f"**摘要**: {r.get('snippet', '')}\n")
    
    if result.get("extracted_content"):
        lines.append("---\n## 提取的正文内容\n")
        for url, content in result["extracted_content"].items():
            if "error" not in content:
                lines.append(f"### {content.get('title', '')}\n")
                lines.append(f"**来源**: {url} ({content.get('source_level', 'G1')})\n")
                lines.append(f"```\n{content.get('content', '')[:2000]}\n```\n")
    
    return "\n".join(lines)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 search_orchestrator.py '搜索查询' [--sources code,academic]")
        sys.exit(1)
    
    query = sys.argv[1]
    result = orchestrate(query)
    
    # 保存到知识库
    output_dir = os.path.expanduser("~/Desktop/hermes/knowledge-index/company/learned")
    os.makedirs(output_dir, exist_ok=True)
    filename = query.replace(" ", "_")[:50] + f"_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    output_path = os.path.join(output_dir, filename)
    
    markdown = format_markdown(result)
    with open(output_path, "w") as f:
        f.write(markdown)
    
    print(markdown)
    print(f"\n✅ 已保存到: {output_path}")
