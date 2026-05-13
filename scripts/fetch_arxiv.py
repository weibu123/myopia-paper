#!/usr/bin/env python3
"""Fetch recent arXiv papers into a Markdown inbox digest.

The script intentionally uses only the Python standard library so the library can
run on a fresh machine without package installation.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "watchlist.json"
DATA_DIR = ROOT / "data"
INBOX_DIR = ROOT / "inbox"
SEEN_PATH = DATA_DIR / "seen_arxiv_ids.txt"
PAPERS_JSONL = DATA_DIR / "arxiv_papers.jsonl"

ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"
API_URL = "https://export.arxiv.org/api/query"


@dataclass(frozen=True)
class Paper:
    arxiv_id: str
    title: str
    authors: list[str]
    summary: str
    published: str
    updated: str
    categories: list[str]
    primary_category: str
    abs_url: str
    pdf_url: str
    topic: str
    tier: str
    score: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch recent arXiv papers.")
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--lookback-days", type=int, default=None)
    parser.add_argument("--date", help="Fetch papers for one local date, formatted as YYYY-MM-DD.")
    parser.add_argument("--yesterday", action="store_true", help="Fetch papers for yesterday in the configured timezone.")
    parser.add_argument("--include-seen", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_seen() -> set[str]:
    if not SEEN_PATH.exists():
        return set()
    return {
        line.strip()
        for line in SEEN_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def canonical_arxiv_id(entry_id: str) -> str:
    raw_id = entry_id.rstrip("/").split("/")[-1]
    return re.sub(r"v\d+$", "", raw_id)


def parse_datetime(value: str) -> datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return datetime.fromisoformat(value)


def keyword_score(title: str, summary: str, keywords: list[str], negative: list[str]) -> int:
    text = f"{title} {summary}".lower()
    score = 0
    for keyword in keywords:
        if keyword.lower() in text:
            score += 1
    for keyword in negative:
        if keyword.lower() in text:
            score -= 1
    return score


def matches_required_keywords(title: str, summary: str, required: list[str]) -> bool:
    if not required:
        return True
    text = f"{title} {summary}".lower()
    return any(keyword.lower() in text for keyword in required)


def tier_weight(tier: str) -> int:
    return {"A": 4, "B": 3, "C": 2, "D": 1}.get(tier.upper(), 0)


def local_timezone(config: dict):
    try:
        return ZoneInfo(config.get("timezone", "UTC"))
    except Exception:
        return timezone.utc


def target_local_date(args: argparse.Namespace, config: dict) -> date | None:
    tz = local_timezone(config)
    if args.date:
        return date.fromisoformat(args.date)
    if args.yesterday:
        return (datetime.now(timezone.utc).astimezone(tz).date() - timedelta(days=1))
    return None


def arxiv_date_filter(search_query: str, target_date: date | None, tz) -> str:
    if target_date is None:
        return search_query
    start_local = datetime.combine(target_date, datetime.min.time(), tzinfo=tz)
    end_local = start_local + timedelta(days=1) - timedelta(minutes=1)
    start_utc = start_local.astimezone(timezone.utc).strftime("%Y%m%d%H%M")
    end_utc = end_local.astimezone(timezone.utc).strftime("%Y%m%d%H%M")
    return f"({search_query}) AND submittedDate:[{start_utc} TO {end_utc}]"


def build_query_url(search_query: str, max_results: int) -> str:
    params = {
        "search_query": search_query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    return f"{API_URL}?{urllib.parse.urlencode(params)}"


def request_arxiv(url: str) -> bytes:
    for attempt in range(3):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "personal-paper-library/0.1"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))
        except (TimeoutError, urllib.error.URLError):
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))
        finally:
            time.sleep(3.2)
    raise RuntimeError("arXiv request failed after retries")


def text_of(parent: ET.Element, name: str, default: str = "") -> str:
    child = parent.find(f"{ATOM_NS}{name}")
    return normalize_text(child.text or "") if child is not None else default


def fetch_topic(
    topic: dict,
    max_results: int,
    min_score: int,
    cutoff: datetime | None,
    target_date: date | None,
    tz,
) -> list[Paper]:
    query = arxiv_date_filter(topic["arxiv_query"], target_date, tz)
    url = build_query_url(query, max_results)
    payload = request_arxiv(url)

    root = ET.fromstring(payload)
    papers: list[Paper] = []
    for entry in root.findall(f"{ATOM_NS}entry"):
        title = text_of(entry, "title")
        summary = text_of(entry, "summary")
        entry_id = text_of(entry, "id")
        published = text_of(entry, "published")
        updated = text_of(entry, "updated")
        published_dt = parse_datetime(published)
        updated_dt = parse_datetime(updated)
        event_dt = max(published_dt, updated_dt)
        if target_date is not None and event_dt.astimezone(tz).date() != target_date:
            continue
        if cutoff is not None and event_dt < cutoff:
            continue

        authors = [
            text_of(author, "name")
            for author in entry.findall(f"{ATOM_NS}author")
        ]
        categories = [
            category.attrib.get("term", "")
            for category in entry.findall(f"{ATOM_NS}category")
            if category.attrib.get("term")
        ]
        primary_node = entry.find(f"{ARXIV_NS}primary_category")
        primary_category = primary_node.attrib.get("term", "") if primary_node is not None else ""
        links = entry.findall(f"{ATOM_NS}link")
        pdf_url = ""
        for link in links:
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href", "")
                break

        score = keyword_score(
            title,
            summary,
            topic.get("keywords", []),
            topic.get("negative_keywords", []),
        )
        if not matches_required_keywords(title, summary, topic.get("required_keywords", [])):
            continue
        topic_min_score = int(topic.get("min_score", min_score))
        if score < topic_min_score:
            continue

        papers.append(
            Paper(
                arxiv_id=canonical_arxiv_id(entry_id),
                title=title,
                authors=authors,
                summary=summary,
                published=published,
                updated=updated,
                categories=categories,
                primary_category=primary_category,
                abs_url=entry_id,
                pdf_url=pdf_url,
                topic=topic["name"],
                tier=topic.get("tier", ""),
                score=score,
            )
        )
    return papers


def dedupe(papers: list[Paper]) -> list[Paper]:
    by_id: dict[str, Paper] = {}
    for paper in papers:
        current = by_id.get(paper.arxiv_id)
        if current is None or (tier_weight(paper.tier), paper.score) > (
            tier_weight(current.tier),
            current.score,
        ):
            by_id[paper.arxiv_id] = paper
    return sorted(
        by_id.values(),
        key=lambda p: (tier_weight(p.tier), p.score, p.updated),
        reverse=True,
    )


def append_jsonl(papers: list[Paper]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with PAPERS_JSONL.open("a", encoding="utf-8") as f:
        for paper in papers:
            f.write(json.dumps(paper.__dict__, ensure_ascii=False) + "\n")


def save_seen(papers: list[Paper], existing: set[str]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    all_ids = sorted(existing | {paper.arxiv_id for paper in papers})
    SEEN_PATH.write_text("\n".join(all_ids) + "\n", encoding="utf-8")


def markdown_digest(
    papers: list[Paper],
    generated_at: datetime,
    lookback_days: int,
    target_date: date | None,
) -> str:
    date_text = target_date.isoformat() if target_date else generated_at.strftime("%Y-%m-%d")
    lines = [
        f"# arXiv Digest - {date_text}",
        "",
        f"- Generated at: {generated_at.isoformat()}",
        f"- Target date: {target_date.isoformat() if target_date else 'rolling lookback'}",
        f"- Lookback days: {lookback_days if target_date is None else 'n/a'}",
        f"- New/high-match papers: {len(papers)}",
        "",
        "## Triage",
        "",
        "- Must read:",
        "- Maybe:",
        "- Ignore:",
        "",
        "## Papers",
        "",
    ]
    if not papers:
        lines.extend(["No matching new papers found.", ""])
        return "\n".join(lines)

    for index, paper in enumerate(papers, 1):
        authors = ", ".join(paper.authors[:6])
        if len(paper.authors) > 6:
            authors += ", et al."
        categories = ", ".join(paper.categories)
        lines.extend(
            [
                f"### {index}. {paper.title}",
                "",
                f"- Score: {paper.score}",
                f"- Topic: {paper.topic}",
                f"- Tier: {paper.tier or 'unclassified'}",
                f"- Authors: {authors}",
                f"- Published: {paper.published}",
                f"- Updated: {paper.updated}",
                f"- Categories: {categories}",
                f"- Abstract: {paper.abs_url}",
                f"- PDF: {paper.pdf_url}",
                "",
                "Abstract:",
                "",
                paper.summary,
                "",
                "Triage notes:",
                "",
                "- Relevance:",
                "- Novelty:",
                "- Decision: candidate",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = parse_args()
    config = load_config(args.config)
    lookback_days = args.lookback_days or int(config.get("lookback_days", 2))
    max_results = int(config.get("max_results_per_topic", 50))
    min_score = int(config.get("min_score", 1))
    now_utc = datetime.now(timezone.utc)
    tz = local_timezone(config)
    now_local = now_utc.astimezone(tz)
    target_date = target_local_date(args, config)
    cutoff = None if target_date else now_utc - timedelta(days=lookback_days)

    seen = load_seen()
    all_papers: list[Paper] = []
    topics = config.get("arxiv_topics") or config.get("topics", [])
    for topic in topics:
        if not topic.get("enabled", True):
            continue
        try:
            all_papers.extend(fetch_topic(topic, max_results, min_score, cutoff, target_date, tz))
        except Exception as exc:
            print(f"Warning: failed to fetch arXiv topic {topic['name']}: {exc}", file=sys.stderr)

    papers = dedupe(all_papers)
    new_papers = [paper for paper in papers if paper.arxiv_id not in seen]
    digest_papers = papers if args.include_seen else new_papers

    digest = markdown_digest(digest_papers, now_local, lookback_days, target_date)
    INBOX_DIR.mkdir(exist_ok=True)
    output_date = target_date.isoformat() if target_date else now_local.strftime("%Y-%m-%d")
    digest_path = INBOX_DIR / f"{output_date}-arxiv.md"

    if args.dry_run:
        print(digest)
        return 0

    digest_path.write_text(digest, encoding="utf-8")
    append_jsonl(new_papers)
    save_seen(new_papers, seen)
    print(f"Wrote {digest_path}")
    print(f"New papers: {len(new_papers)}")
    print(f"Papers in digest: {len(digest_papers)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        sys.exit(130)
