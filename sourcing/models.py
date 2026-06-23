from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Author:
    name: str
    headline: str = ""
    profile_url: str = ""


@dataclass
class Engagement:
    likes: int = 0
    comments: int = 0
    shares: int = 0


@dataclass
class LinkedInPost:
    post_id: str
    url: str
    content: str
    author: Author
    engagement: Engagement = field(default_factory=Engagement)
    published_at: Optional[datetime] = None
    source_type: str = "post"
    watchlist_people: list[str] = field(default_factory=list)
    score: float = 0.0
    match_reasons: list[str] = field(default_factory=list)
    keyword_hits: list[str] = field(default_factory=list)

    @property
    def dedup_key(self) -> str:
        return self.url.rstrip("/").split("?")[0]

    @property
    def content_preview(self) -> str:
        if len(self.content) <= 1000:
            return self.content
        return self.content[:500] + "\n\n[...]\n\n" + self.content[-500:]


@dataclass
class LinkedInComment:
    comment_id: str
    post_url: str
    post_content: str
    post_author: Author
    commentary: str
    commenter: Author
    post_engagement: Engagement = field(default_factory=Engagement)
    published_at: Optional[datetime] = None
    source_type: str = "comment"
    score: float = 0.0
    match_reasons: list[str] = field(default_factory=list)
    keyword_hits: list[str] = field(default_factory=list)

    @property
    def dedup_key(self) -> str:
        return self.post_url.rstrip("/").split("?")[0]


@dataclass
class EngagementRecommendation:
    url: str
    author_name: str
    source: str
    topic: str
    post_snippet: str
    why_engage: str
    talking_points: list[str]
    suggested_comment_draft: str
    priority: str
    engagement_type: str


@dataclass
class ThemeSuggestion:
    theme: str
    evidence_count: int
    sample_posts: list[str]
    trending_direction: str
    post_ideas: list[dict]


@dataclass
class PipelineResult:
    run_id: str
    timestamp: datetime
    relevant_posts: list[LinkedInPost]
    relevant_comments: list[LinkedInComment]
    excluded_count: int
    engagement_recommendations: list[EngagementRecommendation]
    themes: list[ThemeSuggestion]
    summary: str


def generate_run_id() -> str:
    now = datetime.utcnow().isoformat()
    return hashlib.sha256(now.encode()).hexdigest()[:12]
