from __future__ import annotations

import json
import logging

from agents.claude_runner import load_prompt, run_claude_json
from sourcing.models import LinkedInComment, LinkedInPost, ThemeSuggestion

logger = logging.getLogger(__name__)


def generate_content_strategy(
    posts: list[LinkedInPost],
    comments: list[LinkedInComment],
    themes: list[ThemeSuggestion],
) -> dict:
    system_prompt = load_prompt("content_strategy")

    themes_data = []
    for t in themes:
        themes_data.append({
            "theme": t.theme,
            "evidence_count": t.evidence_count,
            "sample_post_urls": t.sample_posts[:3],
            "direction": t.trending_direction,
        })

    sample_posts = []
    for p in posts[:15]:
        sample_posts.append({
            "url": p.url,
            "author": p.author.name,
            "content_preview": p.content_preview[:600],
            "likes": p.engagement.likes,
            "comments": p.engagement.comments,
            "keywords": p.keyword_hits,
        })

    sample_comments = []
    for c in comments[:10]:
        sample_comments.append({
            "post_url": c.post_url,
            "post_preview": c.post_content[:400] if c.post_content else "",
            "commenter": c.commenter.name,
            "commentary": c.commentary[:300] if c.commentary else "",
            "keywords": c.keyword_hits,
        })

    user_message = json.dumps({
        "trending_themes": themes_data,
        "sample_posts": sample_posts,
        "sample_comments": sample_comments,
    }, indent=2)

    logger.info("Sending %d themes, %d posts, %d comments to content strategy agent",
                len(themes_data), len(sample_posts), len(sample_comments))

    result = run_claude_json(system_prompt, user_message)
    logger.info("Content strategy agent returned %d themes and %d post ideas",
                len(result.get("themes", [])), len(result.get("post_ideas", [])))
    return result
