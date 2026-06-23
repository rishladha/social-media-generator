from __future__ import annotations

import json
import logging

from agents.claude_runner import load_prompt, run_claude_json
from sourcing.models import EngagementRecommendation, LinkedInComment, LinkedInPost

logger = logging.getLogger(__name__)


def generate_engagement_recommendations(
    posts: list[LinkedInPost],
    comments: list[LinkedInComment],
    max_recommendations: int = 20,
) -> tuple[list[EngagementRecommendation], str]:
    system_prompt = load_prompt("engagement")

    posts_data = []
    for p in posts[:30]:
        posts_data.append({
            "url": p.url,
            "author_name": p.author.name,
            "author_info": p.author.headline,
            "content": p.content_preview,
            "likes": p.engagement.likes,
            "comments": p.engagement.comments,
            "score": p.score,
            "match_reasons": p.match_reasons,
            "keyword_hits": p.keyword_hits,
        })

    comments_data = []
    for c in comments[:20]:
        comments_data.append({
            "post_url": c.post_url,
            "post_content": c.post_content[:800] if c.post_content else "",
            "post_author": c.post_author.name,
            "commenter_name": c.commenter.name,
            "commenter_info": c.commenter.headline,
            "commentary": c.commentary,
            "post_likes": c.post_engagement.likes,
            "post_comments": c.post_engagement.comments,
            "score": c.score,
            "match_reasons": c.match_reasons,
            "keyword_hits": c.keyword_hits,
        })

    user_message = json.dumps({
        "posts": posts_data,
        "comments": comments_data,
        "max_recommendations": max_recommendations,
    }, indent=2)

    logger.info("Sending %d posts and %d comments to engagement agent", len(posts_data), len(comments_data))
    result = run_claude_json(system_prompt, user_message)

    recommendations = []
    for r in result.get("recommendations", []):
        recommendations.append(EngagementRecommendation(
            url=r.get("url", ""),
            author_name=r.get("author_name", ""),
            source=r.get("source", "post"),
            topic=r.get("topic", ""),
            post_snippet=r.get("post_snippet", ""),
            why_engage=r.get("why_engage", ""),
            talking_points=r.get("talking_points", []),
            suggested_comment_draft=r.get("suggested_comment_draft", ""),
            priority=r.get("priority", "medium"),
            engagement_type=r.get("engagement_type", "thought_leadership_reply"),
        ))

    summary = result.get("summary", "")
    logger.info("Engagement agent returned %d recommendations", len(recommendations))
    return recommendations, summary
