#!/usr/bin/env python3
"""Fetch recent PubMed papers into a Markdown inbox digest.

This script uses NCBI E-utilities with only the Python standard library.
Set `ncbi_email` in config/watchlist.json if you want requests to include your
contact email, which NCBI recommends for automated tools.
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
SEEN_PATH = DATA_DIR / "seen_pubmed_ids.txt"
PAPERS_JSONL = DATA_DIR / "pubmed_papers.jsonl"

EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


@dataclass(frozen=True)
class PubMedPaper:
    pmid: str
    title: str
    authors: list[str]
    abstract: str
    journal: str
    pub_date: str
    doi: str
    pubmed_url: str
    topic: str
    tier: str
    score: int
    keywords: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch recent PubMed papers.")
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


def node_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return normalize_text("".join(node.itertext()))


def keyword_score(title: str, abstract: str, keywords: list[str], negative: list[str]) -> int:
    text = f"{title} {abstract}".lower()
    score = 0
    for keyword in keywords:
        if keyword.lower() in text:
            score += 1
    for keyword in negative:
        if keyword.lower() in text:
            score -= 1
    return score


def matches_required_keywords(title: str, abstract: str, required: list[str]) -> bool:
    if not required:
        return True
    text = f"{title} {abstract}".lower()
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
        return datetime.now(timezone.utc).astimezone(tz).date() - timedelta(days=1)
    return None


def request_xml(endpoint: str, params: dict[str, str | int]) -> ET.Element:
    url = f"{EUTILS_BASE}/{endpoint}?{urllib.parse.urlencode(params)}"
    for attempt in range(4):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "personal-paper-library/0.1"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = response.read()
            return ET.fromstring(payload)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
        except (TimeoutError, urllib.error.URLError):
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
        finally:
            time.sleep(0.5)
    raise RuntimeError("PubMed request failed after retries")


def base_params(config: dict) -> dict[str, str]:
    params = {"tool": "personal-paper-library"}
    email = config.get("ncbi_email")
    if email:
        params["email"] = email
    api_key = config.get("ncbi_api_key")
    if api_key:
        params["api_key"] = api_key
    return params


def search_pmids(
    topic: dict,
    config: dict,
    lookback_days: int,
    retmax: int,
    target_date: date | None,
) -> list[str]:
    params: dict[str, str | int] = {
        **base_params(config),
        "db": "pubmed",
        "term": topic["pubmed_query"],
        "retmax": retmax,
        "retmode": "xml",
        "datetype": "edat",
        "sort": "pub date",
    }
    if target_date is None:
        params["reldate"] = lookback_days
    else:
        date_text = target_date.strftime("%Y/%m/%d")
        params["mindate"] = date_text
        params["maxdate"] = date_text
    root = request_xml("esearch.fcgi", params)
    return [node_text(node) for node in root.findall("./IdList/Id") if node_text(node)]


def article_date(article: ET.Element) -> str:
    article_date_node = article.find("./MedlineCitation/Article/ArticleDate")
    if article_date_node is not None:
        year = node_text(article_date_node.find("Year"))
        month = node_text(article_date_node.find("Month"))
        day = node_text(article_date_node.find("Day"))
        return "-".join(part for part in [year, month, day] if part)

    pub_date = article.find("./MedlineCitation/Article/Journal/JournalIssue/PubDate")
    if pub_date is None:
        return ""
    year = node_text(pub_date.find("Year"))
    month = node_text(pub_date.find("Month"))
    day = node_text(pub_date.find("Day"))
    medline_date = node_text(pub_date.find("MedlineDate"))
    return "-".join(part for part in [year, month, day] if part) or medline_date


def article_authors(article: ET.Element) -> list[str]:
    authors: list[str] = []
    for author in article.findall("./MedlineCitation/Article/AuthorList/Author"):
        collective = node_text(author.find("CollectiveName"))
        if collective:
            authors.append(collective)
            continue
        last = node_text(author.find("LastName"))
        fore = node_text(author.find("ForeName"))
        name = " ".join(part for part in [fore, last] if part)
        if name:
            authors.append(name)
    return authors


def article_abstract(article: ET.Element) -> str:
    parts: list[str] = []
    for abstract_node in article.findall("./MedlineCitation/Article/Abstract/AbstractText"):
        text = node_text(abstract_node)
        if not text:
            continue
        label = abstract_node.attrib.get("Label")
        parts.append(f"{label}: {text}" if label else text)
    return "\n\n".join(parts)


def article_doi(article: ET.Element) -> str:
    for article_id in article.findall("./PubmedData/ArticleIdList/ArticleId"):
        if article_id.attrib.get("IdType", "").lower() == "doi":
            return node_text(article_id)
    return ""


def article_keywords(article: ET.Element) -> list[str]:
    keywords = [node_text(node) for node in article.findall("./MedlineCitation/KeywordList/Keyword")]
    mesh = [
        node_text(node)
        for node in article.findall("./MedlineCitation/MeshHeadingList/MeshHeading/DescriptorName")
    ]
    return [item for item in keywords + mesh if item]


def fetch_articles(pmids: list[str], topic: dict, config: dict, min_score: int) -> list[PubMedPaper]:
    if not pmids:
        return []
    params: dict[str, str | int] = {
        **base_params(config),
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml",
    }
    root = request_xml("efetch.fcgi", params)
    papers: list[PubMedPaper] = []
    for article in root.findall("./PubmedArticle"):
        pmid = node_text(article.find("./MedlineCitation/PMID"))
        title = node_text(article.find("./MedlineCitation/Article/ArticleTitle"))
        abstract = article_abstract(article)
        score = keyword_score(
            title,
            abstract,
            topic.get("keywords", []),
            topic.get("negative_keywords", []),
        )
        if not matches_required_keywords(title, abstract, topic.get("required_keywords", [])):
            continue
        topic_min_score = int(topic.get("min_score", min_score))
        if score < topic_min_score:
            continue

        doi = article_doi(article)
        papers.append(
            PubMedPaper(
                pmid=pmid,
                title=title,
                authors=article_authors(article),
                abstract=abstract,
                journal=node_text(article.find("./MedlineCitation/Article/Journal/Title")),
                pub_date=article_date(article),
                doi=doi,
                pubmed_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                topic=topic["name"],
                tier=topic.get("tier", ""),
                score=score,
                keywords=article_keywords(article),
            )
        )
    return papers


def dedupe(papers: list[PubMedPaper]) -> list[PubMedPaper]:
    by_id: dict[str, PubMedPaper] = {}
    for paper in papers:
        current = by_id.get(paper.pmid)
        if current is None or (tier_weight(paper.tier), paper.score) > (
            tier_weight(current.tier),
            current.score,
        ):
            by_id[paper.pmid] = paper
    return sorted(
        by_id.values(),
        key=lambda p: (tier_weight(p.tier), p.score, p.pub_date),
        reverse=True,
    )


def append_jsonl(papers: list[PubMedPaper]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with PAPERS_JSONL.open("a", encoding="utf-8") as f:
        for paper in papers:
            f.write(json.dumps(paper.__dict__, ensure_ascii=False) + "\n")


def save_seen(papers: list[PubMedPaper], existing: set[str]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    all_ids = sorted(existing | {paper.pmid for paper in papers})
    SEEN_PATH.write_text("\n".join(all_ids) + "\n", encoding="utf-8")


def markdown_digest(
    papers: list[PubMedPaper],
    generated_at: datetime,
    lookback_days: int,
    target_date: date | None,
) -> str:
    date_text = target_date.isoformat() if target_date else generated_at.strftime("%Y-%m-%d")
    lines = [
        f"# PubMed Digest - {date_text}",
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
        keywords = ", ".join(paper.keywords[:12])
        lines.extend(
            [
                f"### {index}. {paper.title}",
                "",
                f"- Score: {paper.score}",
                f"- Topic: {paper.topic}",
                f"- Tier: {paper.tier or 'unclassified'}",
                f"- Authors: {authors}",
                f"- Journal: {paper.journal}",
                f"- Publication date: {paper.pub_date}",
                f"- PMID: {paper.pmid}",
                f"- DOI: {paper.doi}",
                f"- PubMed: {paper.pubmed_url}",
                f"- DOI URL: https://doi.org/{paper.doi}" if paper.doi else "- DOI URL:",
                f"- Keywords/MeSH: {keywords}",
                "",
                "Abstract:",
                "",
                paper.abstract or "No abstract available.",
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
    lookback_days = args.lookback_days or int(config.get("lookback_days", 7))
    retmax = int(config.get("pubmed_retmax_per_topic", 80))
    min_score = int(config.get("min_score", 1))
    now_local = datetime.now(timezone.utc).astimezone(local_timezone(config))
    target_date = target_local_date(args, config)

    seen = load_seen()
    all_papers: list[PubMedPaper] = []
    for topic in config.get("pubmed_topics", []):
        if not topic.get("enabled", True):
            continue
        pmids = search_pmids(topic, config, lookback_days, retmax, target_date)
        all_papers.extend(fetch_articles(pmids, topic, config, min_score))

    papers = dedupe(all_papers)
    new_papers = [paper for paper in papers if paper.pmid not in seen]
    digest_papers = papers if args.include_seen else new_papers

    digest = markdown_digest(digest_papers, now_local, lookback_days, target_date)
    INBOX_DIR.mkdir(exist_ok=True)
    output_date = target_date.isoformat() if target_date else now_local.strftime("%Y-%m-%d")
    digest_path = INBOX_DIR / f"{output_date}-pubmed.md"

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
