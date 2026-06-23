from __future__ import annotations

import re
import logging
from typing import Union

from config.loader import load_keywords
from sourcing.models import LinkedInComment, LinkedInPost

logger = logging.getLogger(__name__)

SHORT_KEYWORD_THRESHOLD = 3


def _build_pattern(keyword: str) -> re.Pattern:
    escaped = re.escape(keyword)
    if len(keyword) <= SHORT_KEYWORD_THRESHOLD:
        return re.compile(rf"\b{escaped}\b", re.IGNORECASE)
    return re.compile(escaped, re.IGNORECASE)


def _count_keyword_hits(text: str, keywords: list[str]) -> tuple[int, list[str]]:
    hits = []
    for kw in keywords:
        pattern = _build_pattern(kw)
        if pattern.search(text):
            hits.append(kw)
    return len(hits), hits


def filter_post(post: LinkedInPost, keywords: dict | None = None) -> bool:
    keywords = keywords or load_keywords()
    general = keywords.get("general_keywords", [])
    strong = keywords.get("strong_keywords", [])
    author_boost = keywords.get("author_boost", [])
    all_keywords = general + strong

    gen_count, gen_hits = _count_keyword_hits(post.content, all_keywords)
    if gen_count > 0:
        post.match_reasons.append("content_match")
        post.keyword_hits.extend(gen_hits)
        return True

    _, boost_hits = _count_keyword_hits(post.author.headline, author_boost)
    if boost_hits:
        post.match_reasons.append("author_boost")
        post.keyword_hits.extend(boost_hits)
        return True

    return False


def filter_comment(comment: LinkedInComment, keywords: dict | None = None) -> bool:
    keywords = keywords or load_keywords()
    general = keywords.get("general_keywords", [])
    strong = keywords.get("strong_keywords", [])
    min_hits = keywords.get("min_keyword_hits_for_comments", 2)
    all_keywords = general + strong

    post_hits_count, post_hits = _count_keyword_hits(comment.post_content, all_keywords)

    _, strong_hits = _count_keyword_hits(comment.post_content, strong)
    if strong_hits:
        comment.match_reasons.append("strong_keyword_in_post")
        comment.keyword_hits.extend(strong_hits)
        return True

    if post_hits_count >= min_hits:
        comment.match_reasons.append("multi_keyword_in_post")
        comment.keyword_hits.extend(post_hits)
        return True

    combined_text = f"{comment.post_content} {comment.commentary}"
    combined_count, combined_hits = _count_keyword_hits(combined_text, all_keywords)
    if combined_count >= min_hits + 1:
        comment.match_reasons.append("combined_content_match")
        comment.keyword_hits.extend(combined_hits)
        return True

    return False


def filter_all(
    posts: list[LinkedInPost], comments: list[LinkedInComment]
) -> tuple[list[LinkedInPost], list[LinkedInComment], int]:
    keywords = load_keywords()
    excluded = 0

    relevant_posts = []
    for post in posts:
        if filter_post(post, keywords):
            relevant_posts.append(post)
        else:
            excluded += 1

    relevant_comments = []
    for comment in comments:
        if filter_comment(comment, keywords):
            relevant_comments.append(comment)
        else:
            excluded += 1

    logger.info(
        "Filter: %d posts, %d comments passed — %d excluded",
        len(relevant_posts),
        len(relevant_comments),
        excluded,
    )
    return relevant_posts, relevant_comments, excluded
