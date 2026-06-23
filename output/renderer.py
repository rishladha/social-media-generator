from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from sourcing.models import (
    EngagementRecommendation,
    LinkedInComment,
    LinkedInPost,
    PipelineResult,
    ThemeSuggestion,
)

logger = logging.getLogger(__name__)

HISTORY_DIR = Path("output/history")


def render_daily_feed(result: PipelineResult, content_strategy: dict) -> str:
    html = _build_html(result, content_strategy)

    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    date_str = result.timestamp.strftime("%Y-%m-%d")
    output_path = HISTORY_DIR / f"feed_{date_str}_{result.run_id}.html"
    output_path.write_text(html)

    json_path = HISTORY_DIR / f"feed_{date_str}_{result.run_id}.json"
    json_path.write_text(_serialize_result(result, content_strategy))

    logger.info("Rendered daily feed to %s", output_path)
    return str(output_path)


def _serialize_result(result: PipelineResult, content_strategy: dict) -> str:
    data = {
        "run_id": result.run_id,
        "timestamp": result.timestamp.isoformat(),
        "summary": result.summary,
        "relevant_posts_count": len(result.relevant_posts),
        "relevant_comments_count": len(result.relevant_comments),
        "excluded_count": result.excluded_count,
        "recommendations_count": len(result.engagement_recommendations),
        "themes_count": len(result.themes),
        "content_strategy": content_strategy,
    }
    return json.dumps(data, indent=2, default=str)


def _build_html(result: PipelineResult, content_strategy: dict) -> str:
    date_str = result.timestamp.strftime("%B %d, %Y")
    priority_colors = {"high": "#dc2626", "medium": "#f59e0b", "low": "#6b7280"}

    sections = []

    sections.append(f"""
    <div class="summary-card">
        <h2>Daily Summary</h2>
        <p>{_esc(result.summary)}</p>
        <div class="stats">
            <span class="stat">{len(result.relevant_posts)} posts</span>
            <span class="stat">{len(result.relevant_comments)} comments</span>
            <span class="stat">{result.excluded_count} excluded</span>
            <span class="stat">{len(result.engagement_recommendations)} recommendations</span>
        </div>
    </div>
    """)

    if result.engagement_recommendations:
        rec_html = ""
        for rec in result.engagement_recommendations:
            color = priority_colors.get(rec.priority, "#6b7280")
            talking_pts = "".join(f"<li>{_esc(tp)}</li>" for tp in rec.talking_points)
            rec_html += f"""
            <div class="card">
                <div class="card-header">
                    <span class="badge" style="background:{color}">{rec.priority.upper()}</span>
                    <span class="badge source-badge">{rec.source}</span>
                    <span class="badge type-badge">{rec.engagement_type.replace('_', ' ')}</span>
                </div>
                <h3><a href="{_esc(rec.url)}" target="_blank">{_esc(rec.author_name)}</a> — {_esc(rec.topic)}</h3>
                <div class="snippet">{_esc(rec.post_snippet)}</div>
                <div class="why"><strong>Why engage:</strong> {_esc(rec.why_engage)}</div>
                <div class="talking-points">
                    <strong>Talking points:</strong>
                    <ul>{talking_pts}</ul>
                </div>
                <div class="draft">
                    <strong>Draft comment:</strong>
                    <blockquote>{_esc(rec.suggested_comment_draft)}</blockquote>
                </div>
                <a href="{_esc(rec.url)}" target="_blank" class="engage-btn">Open on LinkedIn →</a>
            </div>
            """
        sections.append(f'<h2 class="section-title">Engagement Opportunities</h2>{rec_html}')

    themes_data = content_strategy.get("themes", [])
    post_ideas = content_strategy.get("post_ideas", [])
    if themes_data:
        theme_html = ""
        for t in themes_data:
            opp_score = t.get("opportunity_score", "?")
            theme_html += f"""
            <div class="card theme-card">
                <div class="card-header">
                    <span class="badge" style="background:#2563eb">THEME</span>
                    <span class="badge">Score: {opp_score}/10</span>
                    <span class="badge">Saturation: {t.get('saturation', '?')}</span>
                </div>
                <h3>{_esc(t.get('theme', ''))}</h3>
                <p><strong>Why trending:</strong> {_esc(t.get('why_trending', ''))}</p>
                <p><strong>Missing angle:</strong> {_esc(t.get('missing_angle', ''))}</p>
            </div>
            """
        sections.append(f'<h2 class="section-title">Trending Themes</h2>{theme_html}')

    if post_ideas:
        ideas_html = ""
        for idea in post_ideas:
            key_points = "".join(f"<li>{_esc(kp)}</li>" for kp in idea.get("key_points", []))
            ideas_html += f"""
            <div class="card idea-card">
                <div class="card-header">
                    <span class="badge" style="background:#059669">POST IDEA</span>
                    <span class="badge">{idea.get('format', 'text_post')}</span>
                    <span class="badge">{idea.get('estimated_engagement', '?')} engagement</span>
                </div>
                <h3>{_esc(idea.get('theme', ''))}</h3>
                <div class="hook"><strong>Hook:</strong> {_esc(idea.get('hook', ''))}</div>
                <ul>{key_points}</ul>
                <div class="cta"><strong>CTA:</strong> {_esc(idea.get('cta', ''))}</div>
                <p><em>Why now: {_esc(idea.get('why_now', ''))}</em></p>
                <p><strong>Differentiation:</strong> {_esc(idea.get('differentiation', ''))}</p>
            </div>
            """
        sections.append(f'<h2 class="section-title">Post Ideas</h2>{ideas_html}')

    cal = content_strategy.get("content_calendar", {})
    if cal:
        cal_html = f"""
        <div class="card">
            <h3>Content Calendar</h3>
            <p><strong>Today:</strong> {_esc(cal.get('today', 'No suggestion'))}</p>
            <p><strong>This week:</strong> {', '.join(_esc(t) for t in cal.get('this_week', []))}</p>
        </div>
        """
        sections.append(f'<h2 class="section-title">Content Calendar</h2>{cal_html}')

    if result.relevant_posts:
        posts_html = ""
        for p in result.relevant_posts[:20]:
            kw_chips = " ".join(f'<span class="chip">{_esc(k)}</span>' for k in p.keyword_hits[:5])
            reason_chips = " ".join(f'<span class="chip reason">{_esc(r)}</span>' for r in p.match_reasons)
            posts_html += f"""
            <div class="card compact">
                <div class="card-header">
                    <span class="badge source-badge">{p.source_type}</span>
                    <span class="score">Score: {p.score}</span>
                </div>
                <h4><a href="{_esc(p.url)}" target="_blank">{_esc(p.author.name)}</a>
                    <small>{_esc(p.author.headline[:80])}</small></h4>
                <div class="snippet">{_esc(p.content_preview[:300])}</div>
                <div class="meta">
                    👍 {p.engagement.likes} · 💬 {p.engagement.comments}
                    {reason_chips} {kw_chips}
                </div>
            </div>
            """
        sections.append(f"""
            <details>
                <summary><h2 class="section-title inline">All Matched Posts ({len(result.relevant_posts)})</h2></summary>
                {posts_html}
            </details>
        """)

    body = "\n".join(sections)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LinkedIn Engagement Feed — {date_str}</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
           background: #f8fafc; color: #1e293b; max-width: 900px; margin: 0 auto; padding: 20px; }}
    h1 {{ font-size: 1.5rem; margin-bottom: 4px; }}
    .date {{ color: #64748b; margin-bottom: 24px; }}
    .section-title {{ font-size: 1.2rem; margin: 28px 0 12px; color: #0f172a; }}
    .section-title.inline {{ display: inline; }}
    .summary-card {{ background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
    .stats {{ display: flex; gap: 16px; margin-top: 12px; flex-wrap: wrap; }}
    .stat {{ background: white; padding: 4px 12px; border-radius: 20px; font-size: 0.85rem; font-weight: 600; }}
    .card {{ background: white; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px; margin-bottom: 12px; }}
    .card.compact {{ padding: 12px; }}
    .card-header {{ display: flex; gap: 8px; margin-bottom: 8px; align-items: center; flex-wrap: wrap; }}
    .badge {{ font-size: 0.7rem; font-weight: 700; color: white; padding: 2px 8px;
              border-radius: 10px; text-transform: uppercase; }}
    .source-badge {{ background: #7c3aed; }}
    .type-badge {{ background: #0891b2; }}
    .score {{ font-size: 0.8rem; color: #64748b; margin-left: auto; }}
    h3 {{ font-size: 1rem; margin-bottom: 8px; }}
    h3 a {{ color: #2563eb; text-decoration: none; }}
    h3 a:hover {{ text-decoration: underline; }}
    h4 {{ font-size: 0.9rem; margin-bottom: 6px; }}
    h4 small {{ color: #94a3b8; font-weight: normal; display: block; font-size: 0.8rem; }}
    .snippet {{ background: #f8fafc; padding: 10px; border-radius: 8px; font-size: 0.85rem;
                line-height: 1.5; color: #475569; margin-bottom: 8px; white-space: pre-wrap; }}
    .why, .talking-points, .draft, .hook, .cta {{ margin-bottom: 8px; font-size: 0.9rem; }}
    .talking-points ul {{ margin-left: 20px; margin-top: 4px; }}
    .talking-points li {{ margin-bottom: 4px; }}
    blockquote {{ background: #fefce8; border-left: 3px solid #eab308; padding: 10px; margin-top: 6px;
                  border-radius: 0 8px 8px 0; font-style: italic; font-size: 0.9rem; }}
    .engage-btn {{ display: inline-block; background: #2563eb; color: white; padding: 6px 16px;
                   border-radius: 8px; text-decoration: none; font-size: 0.85rem; font-weight: 600; margin-top: 8px; }}
    .engage-btn:hover {{ background: #1d4ed8; }}
    .meta {{ font-size: 0.8rem; color: #64748b; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
    .chip {{ background: #e0f2fe; color: #0369a1; padding: 1px 8px; border-radius: 10px; font-size: 0.75rem; }}
    .chip.reason {{ background: #fef3c7; color: #92400e; }}
    details {{ margin-top: 12px; }}
    summary {{ cursor: pointer; }}
    summary::-webkit-details-marker {{ display: none; }}
</style>
</head>
<body>
<h1>LinkedIn Engagement Feed</h1>
<p class="date">{date_str} — Run {_esc(result.run_id)}</p>
{body}
</body>
</html>"""


def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
