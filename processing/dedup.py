from __future__ import annotations

import logging
from typing import Union

from sourcing.models import LinkedInComment, LinkedInPost

logger = logging.getLogger(__name__)


def dedup_posts(posts: list[LinkedInPost]) -> list[LinkedInPost]:
    seen: dict[str, LinkedInPost] = {}
    for post in posts:
        key = post.dedup_key
        if key in seen:
            existing = seen[key]
            existing.engagement.likes = max(existing.engagement.likes, post.engagement.likes)
            existing.engagement.comments = max(
                existing.engagement.comments, post.engagement.comments
            )
            for reason in post.match_reasons:
                if reason not in existing.match_reasons:
                    existing.match_reasons.append(reason)
            for kw in post.keyword_hits:
                if kw not in existing.keyword_hits:
                    existing.keyword_hits.append(kw)
        else:
            seen[key] = post

    deduped = list(seen.values())
    logger.info("Dedup posts: %d → %d", len(posts), len(deduped))
    return deduped


def dedup_comments(comments: list[LinkedInComment]) -> list[LinkedInComment]:
    seen: dict[str, LinkedInComment] = {}
    for comment in comments:
        key = comment.dedup_key
        if key in seen:
            existing = seen[key]
            existing.post_engagement.likes = max(
                existing.post_engagement.likes, comment.post_engagement.likes
            )
            existing.post_engagement.comments = max(
                existing.post_engagement.comments, comment.post_engagement.comments
            )
            for reason in comment.match_reasons:
                if reason not in existing.match_reasons:
                    existing.match_reasons.append(reason)
            for kw in comment.keyword_hits:
                if kw not in existing.keyword_hits:
                    existing.keyword_hits.append(kw)
        else:
            seen[key] = comment

    deduped = list(seen.values())
    logger.info("Dedup comments: %d → %d", len(comments), len(deduped))
    return deduped
