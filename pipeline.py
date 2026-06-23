#!/usr/bin/env python3
"""
LinkedIn Engagement Tracker — Daily Pipeline

Orchestrates: sourcing → filtering → scoring → AI agents → HTML output.

Usage:
    python pipeline.py                    # Full pipeline (requires Apify token)
    python pipeline.py --mock             # Run with mock data (no Apify needed)
    python pipeline.py --source-only      # Only fetch + filter, skip AI agents
    python pipeline.py --agents-only FILE # Run agents on a previously saved JSON file
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from config.loader import load_all
from sourcing.models import (
    LinkedInComment,
    LinkedInPost,
    PipelineResult,
    generate_run_id,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("pipeline")


def run_sourcing(mock: bool = False):
    if mock:
        return _mock_data()

    from sourcing.apify_client import ApifyClient
    from sourcing.people_tracker import fetch_watchlist_comments, fetch_watchlist_posts
    from sourcing.topic_discovery import fetch_topic_posts

    client = ApifyClient()

    logger.info("=== SOURCING: Topic Discovery ===")
    topic_posts = fetch_topic_posts(client)

    logger.info("=== SOURCING: Watchlist Posts ===")
    watchlist_posts = fetch_watchlist_posts(client)

    logger.info("=== SOURCING: Watchlist Comments ===")
    watchlist_comments = fetch_watchlist_comments(client)

    all_posts = topic_posts + watchlist_posts
    logger.info("Total sourced: %d posts, %d comments", len(all_posts), len(watchlist_comments))
    return all_posts, watchlist_comments


def run_processing(posts, comments):
    from processing.dedup import dedup_comments, dedup_posts
    from processing.relevance_filter import filter_all
    from processing.scorer import score_all
    from processing.theme_engine import identify_themes

    logger.info("=== PROCESSING: Relevance Filter ===")
    relevant_posts, relevant_comments, excluded_count = filter_all(posts, comments)

    logger.info("=== PROCESSING: Deduplication ===")
    relevant_posts = dedup_posts(relevant_posts)
    relevant_comments = dedup_comments(relevant_comments)

    logger.info("=== PROCESSING: Scoring ===")
    relevant_posts, relevant_comments = score_all(relevant_posts, relevant_comments)

    logger.info("=== PROCESSING: Theme Identification ===")
    themes = identify_themes(relevant_posts, relevant_comments)

    return relevant_posts, relevant_comments, excluded_count, themes


def run_agents(relevant_posts, relevant_comments, themes):
    from agents.content_strategy_agent import generate_content_strategy
    from agents.engagement_agent import generate_engagement_recommendations

    logger.info("=== AGENTS: Engagement Recommendations ===")
    recommendations, summary = generate_engagement_recommendations(
        relevant_posts, relevant_comments
    )

    logger.info("=== AGENTS: Content Strategy ===")
    content_strategy = generate_content_strategy(
        relevant_posts, relevant_comments, themes
    )

    return recommendations, summary, content_strategy


def run_output(result: PipelineResult, content_strategy: dict) -> str:
    from output.renderer import render_daily_feed

    logger.info("=== OUTPUT: Rendering Daily Feed ===")
    output_path = render_daily_feed(result, content_strategy)
    return output_path


def run_full_pipeline(mock: bool = False, skip_agents: bool = False):
    run_id = generate_run_id()
    logger.info("Pipeline run %s started", run_id)

    config = load_all()
    logger.info(
        "Config loaded: %d keywords, %d watchlist profiles",
        len(config["keywords"].get("general_keywords", [])) + len(config["keywords"].get("strong_keywords", [])),
        len(config["watchlist"].get("profiles", [])),
    )

    posts, comments = run_sourcing(mock=mock)
    relevant_posts, relevant_comments, excluded_count, themes = run_processing(posts, comments)

    if skip_agents:
        logger.info("Skipping AI agents (--source-only mode)")
        recommendations, summary, content_strategy = [], "Source-only run", {}
    else:
        recommendations, summary, content_strategy = run_agents(
            relevant_posts, relevant_comments, themes
        )

    result = PipelineResult(
        run_id=run_id,
        timestamp=datetime.utcnow(),
        relevant_posts=relevant_posts,
        relevant_comments=relevant_comments,
        excluded_count=excluded_count,
        engagement_recommendations=recommendations,
        themes=themes,
        summary=summary,
    )

    output_path = run_output(result, content_strategy)

    logger.info("=" * 60)
    logger.info("Pipeline complete!")
    logger.info("  Posts matched: %d", len(relevant_posts))
    logger.info("  Comments matched: %d", len(relevant_comments))
    logger.info("  Excluded: %d", excluded_count)
    logger.info("  Recommendations: %d", len(recommendations))
    logger.info("  Themes: %d", len(themes))
    logger.info("  Output: %s", output_path)
    logger.info("=" * 60)

    return output_path


def _mock_data():
    from sourcing.models import Author, Engagement

    posts = [
        LinkedInPost(
            post_id="mock-1",
            url="https://www.linkedin.com/posts/mock-1",
            content="The AI SDR revolution is here. We're seeing 3x pipeline generation with AI-powered outbound. "
                    "The key insight: AI doesn't replace the SDR — it gives them superpowers. Cold outreach becomes "
                    "warm outreach when your AI has done the research. Sales training needs to evolve to include "
                    "AI-augmented workflows. MEDDIC still matters, but the discovery call prep is now automated. "
                    "What sales methodology frameworks are you updating for the AI era?",
            author=Author(name="Sarah Chen", headline="VP Sales @ TechCorp | AI Sales Evangelist", profile_url=""),
            engagement=Engagement(likes=234, comments=47),
            source_type="topic_search",
        ),
        LinkedInPost(
            post_id="mock-2",
            url="https://www.linkedin.com/posts/mock-2",
            content="Hot take: Most GTM strategies fail because they're built on assumptions, not data. "
                    "I've seen 50+ B2B SaaS companies this year. The ones winning have three things in common: "
                    "1) Intent data driving their outbound targeting 2) Sales and marketing truly aligned on ICP "
                    "3) Revenue operations as a strategic function, not just Salesforce admin. "
                    "The GTM motion of 2025 is fundamentally different from 2023.",
            author=Author(name="Mark Thompson", headline="Partner @ First Round Capital | GTM Advisor", profile_url=""),
            engagement=Engagement(likes=567, comments=89),
            source_type="watchlist_post",
        ),
        LinkedInPost(
            post_id="mock-3",
            url="https://www.linkedin.com/posts/mock-3",
            content="We just closed our biggest quarter ever. Here's what changed in our sales process: "
                    "We stopped doing generic demos. Instead, every demo is hyper-personalized using AI research. "
                    "Our sales enablement team built custom battlecards that update weekly with competitive intel. "
                    "Pipeline generation is now 60% inbound (content-led) and 40% outbound (AI-assisted). "
                    "The future of B2B sales is a blend of thought leadership and precision outbound.",
            author=Author(name="Priya Sharma", headline="CRO @ ScaleUp.io | Revenue Leader", profile_url=""),
            engagement=Engagement(likes=189, comments=34),
            source_type="watchlist_post",
        ),
        LinkedInPost(
            post_id="mock-4",
            url="https://www.linkedin.com/posts/mock-4",
            content="Unpopular opinion: Sales training programs are broken. Most teach tactics from 2015. "
                    "The modern buyer does their research before the first call. They don't need your pitch — "
                    "they need your expertise. Train your reps to be consultants, not presenters.",
            author=Author(name="James Wilson", headline="Sales Trainer | Founder @ SalesEdge", profile_url=""),
            engagement=Engagement(likes=412, comments=78),
            source_type="topic_search",
        ),
        LinkedInPost(
            post_id="mock-5",
            url="https://www.linkedin.com/posts/mock-5",
            content="Experimenting with using AI agents in our outbound workflow. Early results: "
                    "Agent handles research + personalization. Human handles strategy + relationship. "
                    "The combo is 4x more effective than either alone. Sales automation isn't about replacing humans.",
            author=Author(name="Raj Patel", headline="Head of Growth @ AI Startup | ex-Salesforce", profile_url=""),
            engagement=Engagement(likes=156, comments=29),
            source_type="topic_search",
        ),
    ]

    comments = [
        LinkedInComment(
            comment_id="mock-c1",
            post_url="https://www.linkedin.com/posts/mock-c1-post",
            post_content="The biggest shift in B2B sales this decade: buyers trust peer content over vendor content. "
                         "Revenue teams that build genuine community and thought leadership will outperform those "
                         "that just run outbound sequences. Social selling is evolving into social teaching. "
                         "The best GTM strategy in 2025 is giving away your expertise for free.",
            post_author=Author(name="Alex Rivera", headline="CEO @ ContentLed", profile_url=""),
            commentary="This is exactly what we're seeing. Our sales team started sharing insights on LinkedIn "
                       "and inbound increased 40%. The GTM playbook has fundamentally shifted.",
            commenter=Author(name="Lisa Park", headline="VP Sales @ GrowthCo | GTM Strategist", profile_url=""),
            post_engagement=Engagement(likes=345, comments=67),
            source_type="watchlist_comment",
        ),
        LinkedInComment(
            comment_id="mock-c2",
            post_url="https://www.linkedin.com/posts/mock-c2-post",
            post_content="AI sales tools market map 2025: Conversation intelligence is now table stakes. "
                         "The real innovation is in AI SDR platforms that can do genuine research-backed outreach. "
                         "Revenue intelligence platforms are merging with sales engagement. "
                         "The sales tech stack is consolidating fast.",
            post_author=Author(name="David Kim", headline="Analyst @ TechInsights", profile_url=""),
            commentary="Agree on consolidation. We're advising portfolio companies to pick platforms, not point solutions. "
                       "The AI sales copilot category is the one to watch.",
            commenter=Author(name="Maria Santos", headline="Partner @ Venture Capital Firm | SaaS Investor", profile_url=""),
            post_engagement=Engagement(likes=278, comments=45),
            source_type="watchlist_comment",
        ),
    ]

    logger.info("Loaded %d mock posts and %d mock comments", len(posts), len(comments))
    return posts, comments


def main():
    parser = argparse.ArgumentParser(description="LinkedIn Engagement Tracker Pipeline")
    parser.add_argument("--mock", action="store_true", help="Use mock data instead of Apify")
    parser.add_argument("--source-only", action="store_true", help="Only source + filter, skip AI agents")
    args = parser.parse_args()

    try:
        output_path = run_full_pipeline(mock=args.mock, skip_agents=args.source_only)
        print(f"\nOutput saved to: {output_path}")
    except Exception:
        logger.exception("Pipeline failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
