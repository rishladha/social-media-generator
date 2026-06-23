from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import requests

from config.loader import load_settings

logger = logging.getLogger(__name__)

CONSUMED_RUNS_PATH = Path("output/history/consumed_runs.json")


class ApifyClient:
    BASE_URL = "https://api.apify.com/v2"

    def __init__(self, api_token: Optional[str] = None):
        settings = load_settings()
        self.token = api_token or settings["apify"]["api_token"]
        if not self.token:
            raise ValueError(
                "APIFY_API_TOKEN not set. Export it or add to config/settings.yaml"
            )
        self.session = requests.Session()
        self.session.params = {"token": self.token}

    def _get(self, path: str, params: dict | None = None) -> Any:
        url = f"{self.BASE_URL}{path}"
        resp = self.session.get(url, params=params or {}, timeout=60)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, payload: dict | None = None) -> Any:
        url = f"{self.BASE_URL}{path}"
        resp = self.session.post(url, json=payload or {}, timeout=60)
        resp.raise_for_status()
        return resp.json()

    def get_last_succeeded_run(self, actor_id: str) -> Optional[dict]:
        path = f"/acts/{actor_id}/runs"
        data = self._get(path, {"status": "SUCCEEDED", "limit": 1, "desc": True})
        items = data.get("data", {}).get("items", [])
        return items[0] if items else None

    def get_run_dataset_items(self, run_id: str) -> list[dict]:
        dataset_id = self._get_run_default_dataset(run_id)
        if not dataset_id:
            return []
        path = f"/datasets/{dataset_id}/items"
        data = self._get(path)
        return data if isinstance(data, list) else []

    def _get_run_default_dataset(self, run_id: str) -> Optional[str]:
        path = f"/actor-runs/{run_id}"
        data = self._get(path)
        return data.get("data", {}).get("defaultDatasetId")

    def run_actor_and_wait(
        self, actor_id: str, input_data: dict, timeout_secs: int = 300
    ) -> list[dict]:
        path = f"/acts/{actor_id}/runs"
        run = self._post(path, input_data)
        run_id = run.get("data", {}).get("id")
        if not run_id:
            logger.error("Failed to start actor run: %s", run)
            return []

        logger.info("Started actor run %s for %s", run_id, actor_id)
        return self._poll_run(run_id, timeout_secs)

    def _poll_run(self, run_id: str, timeout_secs: int) -> list[dict]:
        deadline = time.time() + timeout_secs
        while time.time() < deadline:
            path = f"/actor-runs/{run_id}"
            data = self._get(path).get("data", {})
            status = data.get("status")
            if status == "SUCCEEDED":
                return self.get_run_dataset_items(run_id)
            if status in ("FAILED", "ABORTED", "TIMED-OUT"):
                logger.error("Actor run %s ended with status: %s", run_id, status)
                return []
            time.sleep(10)
        logger.error("Actor run %s timed out after %ds", run_id, timeout_secs)
        return []

    def fetch_profile_posts(self, profile_urls: list[str], max_results: int = 20) -> list[dict]:
        settings = load_settings()
        actor_id = settings["apify"]["posts_actor"]
        input_data = {
            "profileUrls": profile_urls,
            "maxResults": max_results,
        }
        return self.run_actor_and_wait(actor_id, input_data)

    def fetch_profile_comments(self, profile_urls: list[str], max_results: int = 20) -> list[dict]:
        settings = load_settings()
        actor_id = settings["apify"]["comments_actor"]
        input_data = {
            "profileUrls": profile_urls,
            "maxResults": max_results,
        }
        return self.run_actor_and_wait(actor_id, input_data)

    def search_posts_by_keywords(self, keywords: list[str], max_results: int = 50) -> list[dict]:
        settings = load_settings()
        actor_id = settings["apify"]["search_actor"]
        input_data = {
            "searchTerms": keywords,
            "maxResults": max_results,
        }
        return self.run_actor_and_wait(actor_id, input_data)

    def is_run_consumed(self, run_id: str) -> bool:
        consumed = self._load_consumed_runs()
        return run_id in consumed

    def mark_run_consumed(self, run_id: str) -> None:
        consumed = self._load_consumed_runs()
        consumed[run_id] = datetime.utcnow().isoformat()
        self._save_consumed_runs(consumed)

    def _load_consumed_runs(self) -> dict:
        if CONSUMED_RUNS_PATH.exists():
            return json.loads(CONSUMED_RUNS_PATH.read_text())
        return {}

    def _save_consumed_runs(self, data: dict) -> None:
        CONSUMED_RUNS_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONSUMED_RUNS_PATH.write_text(json.dumps(data, indent=2))
