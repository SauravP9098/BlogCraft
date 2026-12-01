from __future__ import annotations

import os
from typing import List


def _tavily_search(query: str, max_results: int = 5) -> List[dict]:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return []

    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key.strip('"\' '))
        res = client.search(query=query, max_results=max_results)
        results = res.get("results", []) if isinstance(res, dict) else []

        out: List[dict] = []
        for r in results or []:
            out.append(
                {
                    "title": r.get("title") or "",
                    "url": r.get("url") or "",
                    "snippet": r.get("content") or r.get("snippet") or "",
                    "published_at": r.get("published_date") or r.get("published_at"),
                    "source": r.get("source"),
                }
            )
        return out
    except Exception:
        # Fallback to langchain_community if direct client fails
        try:
            from langchain_community.tools.tavily_search import TavilySearchResults  # type: ignore

            tool = TavilySearchResults(max_results=max_results)
            results = tool.invoke({"query": query})
            out: List[dict] = []
            for r in results or []:
                out.append(
                    {
                        "title": r.get("title") or "",
                        "url": r.get("url") or "",
                        "snippet": r.get("content") or r.get("snippet") or "",
                        "published_at": r.get("published_date") or r.get("published_at"),
                        "source": r.get("source"),
                    }
                )
            return out
        except Exception:
            return []
