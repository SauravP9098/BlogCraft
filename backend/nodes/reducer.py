from __future__ import annotations

import logging
import re
from urllib.parse import urlparse

from backend.config import S3_BUCKET_NAME
from backend.schemas import State
from backend.tools.s3_storage import upload_file_to_s3
from backend.utils.files import _safe_slug, save_markdown, strip_markdown_fences

logger = logging.getLogger(__name__)

_GENERIC_SOURCE_LINK_RE = re.compile(r"\[(?:Source|source|Link|link)\]\((https?://[^)\s]+)\)")


def _domain_from_url(url: str) -> str:
    """Extract a clean root domain label (without www.) from a URL."""
    host = (urlparse(url).netloc or "").lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host or "source"


def _normalize_domain_citations(markdown: str) -> str:
    """Replace any remaining generic [Source](url) links with [domain.tld](url)."""
    return _GENERIC_SOURCE_LINK_RE.sub(
        lambda m: f"[{_domain_from_url(m.group(1))}]({m.group(1)})",
        markdown,
    )


def merge_content(state: State) -> dict:
    """Merge ordered worker sections into the final markdown blog and persist it."""
    plan = state["plan"]
    if plan is None:
        raise ValueError("merge_content called without plan.")

    ordered_sections = [
        strip_markdown_fences(md) for _, md in sorted(state["sections"], key=lambda x: x[0])
    ]
    body = "\n\n".join(ordered_sections).strip()
    merged_md = _normalize_domain_citations(f"# {plan.blog_title}\n\n{body}\n")

    local_path = save_markdown(plan.blog_title, merged_md)
    if S3_BUCKET_NAME:
        upload_file_to_s3(local_path, f"blogs/{_safe_slug(plan.blog_title)}.md")

    return {"merged_md": merged_md, "final": merged_md}
