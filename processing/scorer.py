from __future__ import annotations

import logging
from datetime import datetime, timedelta

from config.loader import load_keywords, load_settings
from sourcing.models import LinkedInComment, LinkedInPost

logger = logging.getLogger(__name__)


def score_post(post: LinkedInPost, settings: dict | None = None, keywords: dict | None = None) -> float:
    settings = settings or load_settings()
    keywords = keywords or load_keywords()
    scoring = settings.get("scoring", {})
    strong = set(keywords.get("strong_keywords", []))

    score = 0.0

    for kw in post.keyword_hits:
        if kw in strong:
            score += scoring.get("strong_keyword_weight", 5)
        else:
            score += scoring.get("keyword_hit_weight", 2)

    score += post.engagement.likes * scoring.get("engagement_likes_weight", 0.01)
    score += post.engagement.comments * scoring.get("engagement_comments_weight", 0.05)

    if post.source_type == "watchlist_post":
        score += scoring.get("watchlist_person_bonus", 10)

    if "author_boost" in post.match_reasons:
        score += 3

    post.score = round(score, 2)
    return post.score


def score_comment(comment: LinkedInComment, settings: dict | None = None, keywords: dict | None = None) -> float:
    settings = settings or load_settings()
    keywords = keywords or load_keywords()
    scoring = settings.get("scoring", {})
    strong = set(keywords.get("strong_keywords", []))

    score = 0.0

    for kw in comment.keyword_hits:
        if kw in strong:
            score += scoring.get("strong_keyword_weight", 5)
        else:
            score += scoring.get("keyword_hit_weight", 2)

    score += comment.post_engagement.likes * scoring.get("engagement_likes_weight", 0.01)
    score += comment.post_engagement.comments * scoring.get("engagement_comments_weight", 0.05)

    score += scoring.get("watchlist_person_bonus", 10)

    if "strong_keyword_in_post" in comment.match_reasons:
        score += 3

    comment.score = round(score, 2)
    return comment.score


def score_all(
    posts: list[LinkedInPost], comments: list[LinkedInComment]
) -> tuple[list[LinkedInPost], list[LinkedInComment]]:
    settings = load_settings()
    keywords = load_keywords()

    for post in posts:
        score_post(post, settings, keywords)
    for comment in comments:
        score_comment(comment, settings, keywords)

    posts.sort(key=lambda p: p.score, reverse=True)
    comments.sort(key=lambda c: c.score, reverse=True)

    logger.info(
        "Scored %d posts (top: %.1f) and %d comments (top: %.1f)",
        len(posts),
        posts[0].score if posts else 0,
        len(comments),
        comments[0].score if comments else 0,
    )
    return posts, comments
