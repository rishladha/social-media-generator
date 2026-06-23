from __future__ import annotations

import logging
from collections import Counter

from config.loader import load_keywords
from sourcing.models import LinkedInComment, LinkedInPost, ThemeSuggestion

logger = logging.getLogger(__name__)


def identify_themes(
    posts: list[LinkedInPost], comments: list[LinkedInComment], max_themes: int = 5
) -> list[ThemeSuggestion]:
    keywords = load_keywords()
    all_keywords = keywords.get("general_keywords", []) + keywords.get("strong_keywords", [])

    keyword_counter: Counter = Counter()
    keyword_posts: dict[str, list[str]] = {}

    for post in posts:
        for kw in post.keyword_hits:
            kw_lower = kw.lower()
            keyword_counter[kw_lower] += 1
            keyword_posts.setdefault(kw_lower, []).append(post.url)

    for comment in comments:
        for kw in comment.keyword_hits:
            kw_lower = kw.lower()
            keyword_counter[kw_lower] += 1
            keyword_posts.setdefault(kw_lower, []).append(comment.post_url)

    themes = []
    for kw, count in keyword_counter.most_common(max_themes):
        sample_urls = list(set(keyword_posts.get(kw, [])))[:5]
        themes.append(
            ThemeSuggestion(
                theme=kw,
                evidence_count=count,
                sample_posts=sample_urls,
                trending_direction="active",
                post_ideas=[],
            )
        )

    logger.info("Identified %d themes from %d keyword occurrences", len(themes), sum(keyword_counter.values()))
    return themes
