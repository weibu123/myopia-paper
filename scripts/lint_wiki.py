#!/usr/bin/env python3
"""Lint the Markdown paper wiki.

The checks are intentionally lightweight and dependency-free. They focus on
structural issues that make the wiki harder for an LLM or human to maintain.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "library"
PAPERS = LIBRARY / "papers"
SOURCES = LIBRARY / "sources"
CONCEPTS = LIBRARY / "concepts"
QUESTIONS = LIBRARY / "questions"
SYNTHESIS = LIBRARY / "synthesis"
INDEX = LIBRARY / "index.md"

WIKI_LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")


@dataclass(frozen=True)
class Finding:
    level: str
    path: Path
    message: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lint the paper wiki.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero on warnings as well as errors.",
    )
    return parser.parse_args()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def markdown_files(path: Path) -> list[Path]:
    if not path.exists():
        return []
    return sorted(p for p in path.rglob("*.md") if p.is_file())


def all_library_files() -> list[Path]:
    return markdown_files(LIBRARY)


def title(path: Path) -> str:
    text = read(path)
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


def wiki_targets(text: str) -> set[str]:
    return {match.group(1).strip() for match in WIKI_LINK_RE.finditer(text)}


def possible_targets(path: Path) -> set[str]:
    library_rel = path.relative_to(LIBRARY).with_suffix("").as_posix()
    return {library_rel, path.stem}


def target_exists(target: str, valid_targets: set[str]) -> bool:
    return target in valid_targets


def has_line_prefix(text: str, prefix: str) -> bool:
    return any(line.startswith(prefix) and line[len(prefix):].strip() for line in text.splitlines())


def field_value(text: str, prefix: str) -> str:
    for line in text.splitlines():
        if line.startswith(prefix):
            return line[len(prefix):].strip()
    return ""


def check_required_dirs(findings: list[Finding]) -> None:
    for path in [PAPERS, SOURCES, CONCEPTS, QUESTIONS, SYNTHESIS, ROOT / "raw"]:
        if not path.exists():
            findings.append(Finding("ERROR", path, "Required directory is missing."))


def check_broken_links(findings: list[Finding]) -> None:
    valid_targets: set[str] = set()
    for path in all_library_files():
        valid_targets.update(possible_targets(path))

    for path in all_library_files():
        text = read(path)
        for target in sorted(wiki_targets(text)):
            if target.startswith("../"):
                continue
            if not target_exists(target, valid_targets):
                findings.append(Finding("ERROR", path, f"Broken wiki link: [[{target}]]"))


def check_index_coverage(findings: list[Finding]) -> None:
    index_text = read(INDEX) if INDEX.exists() else ""
    if not INDEX.exists():
        findings.append(Finding("ERROR", INDEX, "library/index.md is missing."))
        return

    tracked_dirs = [PAPERS, SOURCES, CONCEPTS, QUESTIONS, SYNTHESIS]
    for directory in tracked_dirs:
        for path in markdown_files(directory):
            target = path.relative_to(LIBRARY).with_suffix("").as_posix()
            if f"[[{target}]]" not in index_text:
                findings.append(Finding("WARN", path, "Page is not listed in library/index.md."))


def check_papers(findings: list[Finding]) -> None:
    for path in markdown_files(PAPERS):
        text = read(path)
        required_fields = [
            "- Status:",
            "- Tier:",
            "- Source:",
            "- Source page:",
            "- Date added:",
            "- Tags:",
            "- Data modalities:",
            "- Raw artifacts:",
        ]
        for prefix in required_fields:
            if not has_line_prefix(text, prefix):
                findings.append(Finding("ERROR", path, f"Missing or empty metadata field: {prefix}"))

        if "## Limitations" not in text:
            findings.append(Finding("ERROR", path, "Missing ## Limitations section."))
        if "## Transfer Value for Myopia Detection" not in text:
            findings.append(Finding("WARN", path, "Missing transfer-value section."))

        source_page = field_value(text, "- Source page:")
        if "[[sources/" not in source_page:
            findings.append(Finding("ERROR", path, "Source page must link to library/sources/."))


def check_sources(findings: list[Finding]) -> None:
    source_files = markdown_files(SOURCES)
    paper_texts = {path: read(path) for path in markdown_files(PAPERS)}

    for path in source_files:
        text = read(path)
        required_fields = [
            "- Source type:",
            "- Source ID:",
            "- Title:",
            "- URL:",
            "- Date added:",
            "- PDF:",
            "- Full text capture:",
            "- Metadata captured:",
            "- Abstract captured:",
            "- Full text read:",
            "- PDF archived locally:",
            "- Long-term note created:",
        ]
        for prefix in required_fields:
            if not has_line_prefix(text, prefix):
                findings.append(Finding("ERROR", path, f"Missing or empty source field: {prefix}"))

        linked_papers = [target for target in wiki_targets(text) if target.startswith("papers/")]
        if not linked_papers:
            findings.append(Finding("ERROR", path, "Source page does not link to any paper note."))

        for paper_target in linked_papers:
            paper_path = LIBRARY / f"{paper_target}.md"
            source_target = path.relative_to(LIBRARY).with_suffix("").as_posix()
            if paper_path.exists() and f"[[{source_target}]]" not in paper_texts.get(paper_path, ""):
                findings.append(Finding("ERROR", path, f"Linked paper does not link back to [[{source_target}]]."))

        pdf_status = field_value(text, "- PDF:")
        fulltext_status = field_value(text, "- Full text capture:")
        if "not downloaded yet" in pdf_status.lower() and "not captured yet" in fulltext_status.lower():
            findings.append(Finding("WARN", path, "No local raw PDF or full-text capture has been archived yet."))


def check_concepts(findings: list[Finding]) -> None:
    non_concept_text = "\n".join(
        read(path)
        for path in all_library_files()
        if not path.is_relative_to(CONCEPTS)
    )
    for path in markdown_files(CONCEPTS):
        target = path.relative_to(LIBRARY).with_suffix("").as_posix()
        if f"[[{target}]]" not in non_concept_text:
            findings.append(Finding("WARN", path, "Concept page appears orphaned."))


def check_questions(findings: list[Finding]) -> None:
    for path in markdown_files(QUESTIONS):
        text = read(path)
        required_fields = [
            "- State:",
            "- Priority:",
            "- Date opened:",
            "- Last updated:",
        ]
        for prefix in required_fields:
            if not has_line_prefix(text, prefix):
                findings.append(Finding("ERROR", path, f"Missing or empty question field: {prefix}"))

        required_sections = [
            "## Short Answer",
            "## Why It Matters",
            "## Current Evidence",
            "## Gaps",
            "## Next Reading Targets",
        ]
        for section in required_sections:
            if section not in text:
                findings.append(Finding("ERROR", path, f"Missing question section: {section}"))

        if not wiki_targets(text):
            findings.append(Finding("WARN", path, "Question page has no wiki links to evidence or concepts."))


def check_synthesis(findings: list[Finding]) -> None:
    for path in markdown_files(SYNTHESIS):
        text = read(path)
        if "## Scope" not in text:
            findings.append(Finding("WARN", path, "Synthesis page is missing ## Scope."))
        if "## Linked Papers" not in text:
            findings.append(Finding("WARN", path, "Synthesis page is missing ## Linked Papers."))


def run_checks() -> list[Finding]:
    findings: list[Finding] = []
    check_required_dirs(findings)
    check_broken_links(findings)
    check_index_coverage(findings)
    check_papers(findings)
    check_sources(findings)
    check_concepts(findings)
    check_questions(findings)
    check_synthesis(findings)
    return findings


def print_findings(findings: list[Finding]) -> None:
    if not findings:
        print("OK: wiki lint found no issues.")
        return

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    for finding in sorted(findings, key=lambda f: (order.get(f.level, 99), rel(f.path), f.message)):
        print(f"{finding.level}: {rel(finding.path)}: {finding.message}")

    counts = {}
    for finding in findings:
        counts[finding.level] = counts.get(finding.level, 0) + 1
    summary = ", ".join(f"{level}={counts[level]}" for level in ["ERROR", "WARN", "INFO"] if level in counts)
    print(f"\nSummary: {summary}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = parse_args()
    findings = run_checks()
    print_findings(findings)
    has_errors = any(f.level == "ERROR" for f in findings)
    has_warnings = any(f.level == "WARN" for f in findings)
    if has_errors or (args.strict and has_warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
