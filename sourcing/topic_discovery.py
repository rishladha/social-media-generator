from __future__ import annotations

import logging
from typing import Optional

from config.loader import load_keywords, load_settings
from sourcing.apify_client import ApifyClient
from sourcing.models import Author, Engagement, LinkedInPost

logger = logging.getLogger(__name__)


def fetch_topic_posts(client: Optional[ApifyClient] = None) -> list[LinkedInPost]:
    client = client or ApifyClient()
    keywords = load_keywords()
    settings = load_settings()

    search_terms = keywords.get("strong_keywords", [])[:10]
    max_results = settings["apify"].get("max_results_per_search", 50)

    logger.info("Searching LinkedIn for %d keyword groups", len(search_terms))
    raw_items = client.search_posts_by_keywords(search_terms, max_results)
    logger.info("Topic discovery returned %d raw items", len(raw_items))

    return [_parse_search_result(item) for item in raw_items if _parse_search_result(item)]


def _parse_search_result(item: dict) -> Optional[LinkedInPost]:
    content = item.get("content") or item.get("text") or ""
    url = item.get("linkedinUrl") or item.get("url") or item.get("postUrl") or ""
    if not content or not url:
        return None

    author_data = item.get("author", {})
    engagement_data = item.get("engagement", {})

    return LinkedInPost(
        post_id=url,
        url=url,
        content=content,
        author=Author(
            name=author_data.get("name", "Unknown"),
            headline=author_data.get("info", "") or author_data.get("headline", ""),
            profile_url=author_data.get("profileUrl", ""),
        ),
        engagement=Engagement(
            likes=engagement_data.get("likes", 0) or engagement_data.get("numLikes", 0),
            comments=engagement_data.get("comments", 0) or engagement_data.get("numComments", 0),
            shares=engagement_data.get("shares", 0) or engagement_data.get("numShares", 0),
        ),
        source_type="topic_search",
    )
