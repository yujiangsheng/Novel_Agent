from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from novel_agent.config import load_config
from novel_agent.utils.text_metrics import estimate_text_units


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Quality gate for generated novel chapters and state consistency."
    )
    parser.add_argument("--root", default="output", help="Output root directory")
    parser.add_argument(
        "--config",
        default="configs/config.full-production.yaml",
        help="App config path used to resolve chapter length threshold",
    )
    parser.add_argument(
        "--min-chapter-units",
        type=int,
        default=None,
        help="Override minimum chapter length units (CJK chars + latin words)",
    )
    parser.add_argument(
        "--max-unresolved-foreshadow-ratio",
        type=float,
        default=0.5,
        help="Maximum allowed unresolved foreshadow ratio",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="Output JSON report path (default: <root>/reports/quality_gate_report.json)",
    )
    parser.add_argument(
        "--output-md",
        default=None,
        help="Output Markdown report path (default: <root>/reports/quality_gate_report.md)",
    )
    return parser.parse_args()


def load_state(root: Path) -> dict[str, Any]:
    state_path = root / "state" / "novel_state.json"
    if not state_path.exists():
        raise FileNotFoundError(f"Missing state file: {state_path}")
    return json.loads(state_path.read_text(encoding="utf-8"))


def normalize_name(name: str) -> str:
    normalized = name.strip()
    normalized = normalized.replace("“", "").replace("”", "")
    normalized = normalized.replace('"', "")
    normalized = re.sub(r"\s+", "", normalized)
    return normalized


def check_chapter_length(root: Path, min_units: int) -> dict[str, Any]:
    chapters_dir = root / "chapters"
    chapter_files = sorted(chapters_dir.glob("chapter_*.md"))
    details: list[dict[str, Any]] = []

    for chapter_file in chapter_files:
        text = chapter_file.read_text(encoding="utf-8")
        units = estimate_text_units(text)
        details.append(
            {
                "chapter": chapter_file.name,
                "units": units,
                "pass": units >= min_units,
            }
        )

    passed = len([item for item in details if item["pass"]])
    return {
        "min_units": min_units,
        "total": len(details),
        "passed": passed,
        "failed": len(details) - passed,
        "details": details,
        "status": "pass" if all(item["pass"] for item in details) else "fail",
    }


def build_allowed_name_variants(state: dict[str, Any]) -> dict[str, set[str]]:
    variants: dict[str, set[str]] = {}

    character_bible = state.get("character_bible", {})
    for raw_name in character_bible.keys():
        if not isinstance(raw_name, str):
            continue
        canonical = normalize_name(raw_name)
        if not canonical:
            continue
        variants.setdefault(canonical, set()).update(
            {
                raw_name,
                canonical,
                f"“{canonical}”",
                f'"{canonical}"',
            }
        )

    relationship_graph = state.get("relationship_graph", [])
    if isinstance(relationship_graph, list):
        for edge in relationship_graph:
            if not isinstance(edge, dict):
                continue
            for key in ["source", "target"]:
                name = edge.get(key)
                if not isinstance(name, str):
                    continue
                canonical = normalize_name(name)
                if not canonical:
                    continue
                variants.setdefault(canonical, set()).add(name)

    return variants


def check_name_consistency(root: Path, state: dict[str, Any]) -> dict[str, Any]:
    chapters_dir = root / "chapters"
    chapter_files = sorted(chapters_dir.glob("chapter_*.md"))

    variants = build_allowed_name_variants(state)
    canonical_names = sorted(variants.keys())

    presence_by_name: dict[str, int] = {name: 0 for name in canonical_names}
    chapter_mentions: list[dict[str, Any]] = []

    for chapter_file in chapter_files:
        text = chapter_file.read_text(encoding="utf-8")
        mentioned: list[str] = []
        for canonical in canonical_names:
            if any(variant and variant in text for variant in variants[canonical]):
                presence_by_name[canonical] += 1
                mentioned.append(canonical)
        chapter_mentions.append(
            {
                "chapter": chapter_file.name,
                "mentioned": sorted(mentioned),
            }
        )

    alias_conflicts: list[dict[str, Any]] = []
    for canonical, name_variants in variants.items():
        raw_variants = {variant for variant in name_variants if normalize_name(variant) == canonical}
        if len(raw_variants) > 2:
            alias_conflicts.append(
                {
                    "canonical": canonical,
                    "variants": sorted(raw_variants),
                }
            )

    missing_main_names = [
        name for name, chapters in presence_by_name.items() if chapters == 0
    ]

    status = "pass"
    if missing_main_names or alias_conflicts:
        status = "warn"

    return {
        "status": status,
        "tracked_names": canonical_names,
        "presence_by_name": presence_by_name,
        "missing_main_names": missing_main_names,
        "alias_conflicts": alias_conflicts,
        "chapter_mentions": chapter_mentions,
    }


def check_foreshadow_ratio(state: dict[str, Any], max_ratio: float) -> dict[str, Any]:
    ledger = state.get("foreshadow_ledger", [])
    if not isinstance(ledger, list):
        ledger = []

    total = len(ledger)
    unresolved = 0
    for item in ledger:
        if not isinstance(item, dict):
            continue
        status = item.get("status", "open")
        if status != "paid":
            unresolved += 1

    ratio = unresolved / total if total else 0.0
    return {
        "status": "pass" if ratio <= max_ratio else "fail",
        "total": total,
        "unresolved": unresolved,
        "ratio": ratio,
        "max_allowed_ratio": max_ratio,
    }


def summarize_status(length_status: str, name_status: str, foreshadow_status: str) -> str:
    if "fail" in {length_status, foreshadow_status}:
        return "fail"
    if "warn" in {length_status, name_status, foreshadow_status}:
        return "warn"
    return "pass"


def build_markdown_report(report: dict[str, Any]) -> str:
    length = report["chapter_length"]
    names = report["name_consistency"]
    foreshadow = report["foreshadow"]

    lines: list[str] = []
    lines.append("# Quality Gate Report")
    lines.append("")
    lines.append(f"- Overall: **{report['overall_status'].upper()}**")
    lines.append("")

    lines.append("## 1) Chapter Length")
    lines.append("")
    lines.append(
        f"- Threshold: {length['min_units']} units | Passed: {length['passed']}/{length['total']} | Failed: {length['failed']}"
    )
    for item in length["details"]:
        marker = "✅" if item["pass"] else "❌"
        lines.append(f"- {marker} {item['chapter']}: {item['units']}")

    lines.append("")
    lines.append("## 2) Name Consistency")
    lines.append("")
    lines.append(f"- Status: {names['status']}")
    lines.append(f"- Tracked names: {', '.join(names['tracked_names']) if names['tracked_names'] else '(none)'}")
    if names["missing_main_names"]:
        lines.append(f"- Missing names: {', '.join(names['missing_main_names'])}")
    if names["alias_conflicts"]:
        lines.append("- Alias conflicts:")
        for conflict in names["alias_conflicts"]:
            lines.append(f"  - {conflict['canonical']}: {', '.join(conflict['variants'])}")

    lines.append("")
    lines.append("## 3) Foreshadow Unresolved Ratio")
    lines.append("")
    lines.append(
        f"- Total: {foreshadow['total']} | Unresolved: {foreshadow['unresolved']} | Ratio: {foreshadow['ratio']:.2f} | Max allowed: {foreshadow['max_allowed_ratio']:.2f}"
    )
    lines.append(f"- Status: {foreshadow['status']}")

    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    root = Path(args.root)
    cfg = load_config(Path(args.config))

    min_units = (
        args.min_chapter_units
        if args.min_chapter_units is not None
        else cfg.writing.min_chapter_words
    )

    state = load_state(root)

    length_result = check_chapter_length(root, min_units)
    name_result = check_name_consistency(root, state)
    foreshadow_result = check_foreshadow_ratio(
        state,
        max_ratio=max(0.0, min(1.0, args.max_unresolved_foreshadow_ratio)),
    )

    overall_status = summarize_status(
        length_result["status"],
        name_result["status"],
        foreshadow_result["status"],
    )

    report = {
        "overall_status": overall_status,
        "chapter_length": length_result,
        "name_consistency": name_result,
        "foreshadow": foreshadow_result,
    }

    reports_dir = root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    json_path = Path(args.output_json) if args.output_json else reports_dir / "quality_gate_report.json"
    md_path = Path(args.output_md) if args.output_md else reports_dir / "quality_gate_report.md"

    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(build_markdown_report(report), encoding="utf-8")

    print(f"quality-gate: {overall_status} -> {json_path} | {md_path}")


if __name__ == "__main__":
    main()
