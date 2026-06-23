"""
LinkedIn Engagement Tracker — Streamlit Dashboard

Provides a UI to:
- View the latest daily engagement feed
- Browse engagement recommendations and post ideas
- Edit keywords and watchlist configuration
- Trigger pipeline runs manually
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st
import yaml

st.set_page_config(
    page_title="LinkedIn Engagement Tracker",
    page_icon="🎯",
    layout="wide",
)

CONFIG_DIR = Path("config")
HISTORY_DIR = Path("output/history")


def load_config_file(filename: str) -> str:
    path = CONFIG_DIR / filename
    if path.exists():
        return path.read_text()
    return ""


def save_config_file(filename: str, content: str) -> None:
    path = CONFIG_DIR / filename
    path.write_text(content)


def get_latest_feed() -> tuple[Path | None, dict | None]:
    if not HISTORY_DIR.exists():
        return None, None
    html_files = sorted(HISTORY_DIR.glob("feed_*.html"), reverse=True)
    json_files = sorted(HISTORY_DIR.glob("feed_*.json"), reverse=True)
    html_path = html_files[0] if html_files else None
    json_data = None
    if json_files:
        json_data = json.loads(json_files[0].read_text())
    return html_path, json_data


def get_all_feeds() -> list[Path]:
    if not HISTORY_DIR.exists():
        return []
    return sorted(HISTORY_DIR.glob("feed_*.html"), reverse=True)


def main():
    st.title("LinkedIn Engagement Tracker")

    tab_feed, tab_config, tab_run, tab_history = st.tabs(
        ["Daily Feed", "Configuration", "Run Pipeline", "History"]
    )

    with tab_feed:
        st.header("Latest Engagement Feed")
        html_path, json_data = get_latest_feed()

        if html_path:
            html_content = html_path.read_text()
            st.components.v1.html(html_content, height=800, scrolling=True)

            if json_data:
                with st.expander("Feed Metadata"):
                    st.json(json_data)
        else:
            st.info(
                "No feed generated yet. Go to 'Run Pipeline' to generate your first feed, "
                "or run `python pipeline.py --mock` from the terminal."
            )

    with tab_config:
        st.header("Configuration")

        config_tab1, config_tab2, config_tab3 = st.tabs(
            ["Keywords", "Watchlist", "Settings"]
        )

        with config_tab1:
            st.subheader("Keyword Configuration")
            st.caption("Edit keyword tiers to tune what gets surfaced.")
            keywords_text = st.text_area(
                "keywords.yaml",
                value=load_config_file("keywords.yaml"),
                height=500,
                key="keywords_editor",
            )
            if st.button("Save Keywords", key="save_kw"):
                try:
                    yaml.safe_load(keywords_text)
                    save_config_file("keywords.yaml", keywords_text)
                    st.success("Keywords saved!")
                except yaml.YAMLError as e:
                    st.error(f"Invalid YAML: {e}")

        with config_tab2:
            st.subheader("Watchlist")
            st.caption("LinkedIn profiles to track daily.")
            watchlist_text = st.text_area(
                "watchlist.yaml",
                value=load_config_file("watchlist.yaml"),
                height=500,
                key="watchlist_editor",
            )
            if st.button("Save Watchlist", key="save_wl"):
                try:
                    yaml.safe_load(watchlist_text)
                    save_config_file("watchlist.yaml", watchlist_text)
                    st.success("Watchlist saved!")
                except yaml.YAMLError as e:
                    st.error(f"Invalid YAML: {e}")

        with config_tab3:
            st.subheader("Pipeline Settings")
            settings_text = st.text_area(
                "settings.yaml",
                value=load_config_file("settings.yaml"),
                height=400,
                key="settings_editor",
            )
            if st.button("Save Settings", key="save_settings"):
                try:
                    yaml.safe_load(settings_text)
                    save_config_file("settings.yaml", settings_text)
                    st.success("Settings saved!")
                except yaml.YAMLError as e:
                    st.error(f"Invalid YAML: {e}")

    with tab_run:
        st.header("Run Pipeline")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Mock Run (No Apify)")
            st.caption("Uses built-in sample data. Good for testing the pipeline.")
            if st.button("Run Mock Pipeline", type="primary"):
                with st.spinner("Running pipeline with mock data..."):
                    result = subprocess.run(
                        [sys.executable, "pipeline.py", "--mock"],
                        capture_output=True,
                        text=True,
                        timeout=300,
                    )
                    if result.returncode == 0:
                        st.success("Pipeline completed!")
                        st.code(result.stdout[-500:] if len(result.stdout) > 500 else result.stdout)
                        st.rerun()
                    else:
                        st.error("Pipeline failed!")
                        st.code(result.stderr)

        with col2:
            st.subheader("Full Run (Apify)")
            st.caption("Fetches live data from LinkedIn via Apify. Requires APIFY_API_TOKEN.")
            source_only = st.checkbox("Source + Filter only (skip AI agents)")
            if st.button("Run Full Pipeline"):
                cmd = [sys.executable, "pipeline.py"]
                if source_only:
                    cmd.append("--source-only")
                with st.spinner("Running full pipeline..."):
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=600,
                    )
                    if result.returncode == 0:
                        st.success("Pipeline completed!")
                        st.code(result.stdout[-500:] if len(result.stdout) > 500 else result.stdout)
                        st.rerun()
                    else:
                        st.error("Pipeline failed!")
                        st.code(result.stderr)

    with tab_history:
        st.header("Past Feeds")
        feeds = get_all_feeds()
        if feeds:
            selected = st.selectbox(
                "Select a feed",
                feeds,
                format_func=lambda p: p.stem,
            )
            if selected:
                html_content = selected.read_text()
                st.components.v1.html(html_content, height=800, scrolling=True)
        else:
            st.info("No feed history yet.")


if __name__ == "__main__":
    main()
