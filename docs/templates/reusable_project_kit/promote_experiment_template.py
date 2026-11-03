#!/usr/bin/env python3
"""Render a promotion card (playbook section 4 format) and append it to the promotion journal.

Stdlib only. Usage:
    render_promotion_card(card: dict, journal=Path("docs/research/experiments/PROMOTION_JOURNAL.md"))
Run this file directly for a temp-dir demo; the real journal is never touched by the demo.
"""
from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

REQUIRED = ("old_tag", "new_tag", "delta", "ci", "old_mean_s", "new_mean_s", "runs", "levers")


def render_promotion_card(card: dict) -> str:
    missing = [k for k in REQUIRED if k not in card]
    if missing:
        raise ValueError(f"promotion card missing fields: {missing}")
    lines = [
        f"# PROMOTION — {card['old_tag']} -> {card['new_tag']}",
        (
            f"Effect: {card['delta']} (CI: {card['ci']}), "
            f"wall-clock delta not worse ({card['old_mean_s']} -> {card['new_mean_s']} s)"
        ),
        f"Runs: {card['runs']}; Panel: {card.get('panel', 'configs/panel_solvable.json')}",
        f"Arm content: {card['levers']}",
        (f"CHAMPION.json update: tag={card['new_tag']}, sha256={card.get('sha256')}, "
         f"status={card.get('status', 'pending')}, submission_ref={card.get('submission_ref')}"),
        f"Side-effects checked: {card.get('side_effects', 'budget gate green? compile clean?')}",
        (f"Denied-alternatives: {card['denied_alternatives']}"
         if card.get("denied_alternatives") else "Denied-alternatives: (none recorded)"),
    ]
    return "\n".join(lines) + "\n"


def append_to_journal(card_markdown: str, journal: Path, create_header: bool = True) -> Path:
    journal.parent.mkdir(parents=True, exist_ok=True)
    if create_header and not journal.exists():
        journal.write_text(
            "# Promotion Journal (append-only)\n\n"
            "| Date | Card |\n| :--- | :--- |\n", encoding="utf-8")
    with journal.open("a", encoding="utf-8") as fh:
        fh.write(f"\n---\n_rendered {date.today()}_\n\n{card_markdown}")
    return journal


if __name__ == "__main__":
    demo_card = {
        "old_tag": "{{CHAMPION_TAG}}",
        "new_tag": "{{NEW_TAG}}",
        "delta": "+1/21 over {{CHAMPION_TAG}}",
        "ci": "{{CI_STATEMENT_CI_EXCLUDES_ZERO}}",
        "old_mean_s": 263.2,
        "new_mean_s": "{{NEW_MEAN_S}}",
        "runs": "{{RUN_REFS}}",
        "levers": "{{LEVERS}}",
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = append_to_journal(render_promotion_card(demo_card), Path(tmp) / "PROMOTION_JOURNAL.md")
        print("[DEMO] appended demo card to", path)
        print(path.read_text(encoding="utf-8"))
