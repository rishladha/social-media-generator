from __future__ import annotations

import logging
from typing import Optional

from config.loader import load_settings, load_watchlist
from sourcing.apify_client import ApifyClient
from sourcing.models import Author, Engagement, LinkedInComment, LinkedInPost

logger = logging.getLogger(__name__)


def fetch_watchlist_posts(client: Optional[ApifyClient] = None) -> list[LinkedInPost]:
    client = client or ApifyClient()
    watchlist = load_watchlist()
    settings = load_settings()

    profile_urls = [p["url"] for p in watchlist["profiles"]]
    max_results = settings["apify"].get("max_results_per_profile", 20)

    logger.info("Fetching posts for %d watchlist profiles", len(profile_urls))

    batch_size = 10
    all_posts = []
    for i in range(0, len(profile_urls), batch_size):
        batch = profile_urls[i : i + batch_size]
        raw_items = client.fetch_profile_posts(batch, max_results)
        logger.info("Batch %d returned %d posts", i // batch_size + 1, len(raw_items))
        for item in raw_items:
            post = _parse_post(item)
            if post:
                all_posts.append(post)

    return all_posts


def fetch_watchlist_comments(client: Optional[ApifyClient] = None) -> list[LinkedInComment]:
    client = client or ApifyClient()
    watchlist = load_watchlist()
    settings = load_settings()

    profile_urls = [p["url"] for p in watchlist["profiles"]]
    max_results = settings["apify"].get("max_results_per_profile", 20)

    logger.info("Fetching comments for %d watchlist profiles", len(profile_urls))

    batch_size = 10
    all_comments = []
    for i in range(0, len(profile_urls), batch_size):
        batch = profile_urls[i : i + batch_size]
        raw_items = client.fetch_profile_comments(batch, max_results)
        logger.info("Batch %d returned %d comments", i // batch_size + 1, len(raw_items))
        for item in raw_items:
            comment = _parse_comment(item)
            if comment:
                all_comments.append(comment)

    return all_comments


def _parse_post(item: dict) -> Optional[LinkedInPost]:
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
        source_type="watchlist_post",
    )


def _parse_comment(item: dict) -> Optional[LinkedInComment]:
    post_data = item.get("post", {})
    actor_data = item.get("actor", {})

    post_content = post_data.get("content") or post_data.get("text") or ""
    post_url = post_data.get("linkedinUrl") or post_data.get("url") or ""
    commentary = item.get("commentary") or item.get("comment") or item.get("text") or ""

    if not post_url:
        return None

    post_author = post_data.get("author", {})
    post_engagement = post_data.get("engagement", {})

    return LinkedInComment(
        comment_id=f"{post_url}#comment-{actor_data.get('name', 'unknown')}",
        post_url=post_url,
        post_content=post_content,
        post_author=Author(
            name=post_author.get("name", "Unknown"),
            headline=post_author.get("info", "") or post_author.get("headline", ""),
            profile_url=post_author.get("profileUrl", ""),
        ),
        commentary=commentary,
        commenter=Author(
            name=actor_data.get("name", "Unknown"),
            headline=actor_data.get("position", "") or actor_data.get("headline", ""),
            profile_url=actor_data.get("profileUrl", ""),
        ),
        post_engagement=Engagement(
            likes=post_engagement.get("likes", 0) or post_engagement.get("numLikes", 0),
            comments=post_engagement.get("comments", 0) or post_engagement.get("numComments", 0),
        ),
        source_type="watchlist_comment",
    )
