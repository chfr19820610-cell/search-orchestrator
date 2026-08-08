# Search Orchestrator — Agent-First Search Infrastructure

Distilled from AnySearch's design philosophy. Local, free, self-hostable search orchestration for AI agents.

## Features

- **Intent Routing** — Auto-classify query → route to code/academic/finance/social/general sources
- **Parallel Multi-Source Search** — Query multiple sources simultaneously
- **Content Pre-Cleaning** — Extract clean Markdown from web pages
- **Source Level Tagging** — G0 (primary), G1 (authoritative), G2 (secondary)
- **Deduplication + Ranking** — Remove duplicates, rank by source credibility

## Quick Start

```python
from search_orchestrator import orchestrate, format_markdown

# Search with automatic intent routing
result = orchestrate("LoRA fine-tuning best practices github")
print(f"Intent: {result['intent_sources']}")
print(f"Found: {result['total_found']} results")

# Get formatted markdown
markdown = format_markdown(result)
print(markdown)
```

## Intent Routing Rules

| Query Type | Signal Keywords | Routes To |
|-----------|----------------|-----------|
| Code | github, 代码, 实现, python, API | GitHub search |
| Academic | paper, arxiv, 论文, 算法 | arxiv search |
| Finance | 股票, 融资, 估值, 营收 | Finance search |
| Social | 小红书, twitter, reddit | Social search |
| General | (default) | Web search |

## Source Level Tagging

- **G0** — Primary source (official docs, GitHub repos, arxiv papers)
- **G1** — Authoritative retelling (media reports, official blogs)
- **G2** — Secondary compilation (forums, knowledge bases)

## Comparison with AnySearch

| Feature | AnySearch | Search Orchestrator |
|---------|-----------|---------------------|
| Intent routing | ✅ 20+ vertical sources | ✅ 5 categories |
| Content cleaning | ✅ HTML/SEO removal | ✅ web_extract |
| Source tagging | ❌ | ✅ G0/G1/G2 |
| Open source | ❌ Closed SaaS | ✅ MIT license |
| Free tier | 1000/day | ✅ Unlimited |
| Self-evolving | ❌ | ✅ v2 in development |

## License

MIT
