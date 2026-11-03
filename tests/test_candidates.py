"""Integrity checks for frozen candidates: MANIFEST.json must match the bundled files.

Candidates are the only artifacts that can be pushed/submitted, so their manifests
are re-derived from the tracked bundle here; drift (edited bundle, stale manifest,
budget exceeding the proven envelope, or inconsistent constants between
configs/budgets.json and harness.build_submission) fails the suite.
"""

import json
import re

import pytest

import harness.build_submission as bs
from harness.build_submission import ALLOWED_MODELS, EVAL_KEYS, ROOT, validate_bundle

CANDIDATES_DIR = ROOT / "candidates"
TAGS = sorted(p.name for p in CANDIDATES_DIR.iterdir() if p.is_dir()) if CANDIDATES_DIR.is_dir() else []
BUDGETS = json.loads((ROOT / "configs" / "budgets.json").read_text(encoding="utf-8"))


def manifest(tag: str) -> dict:
    return json.loads((CANDIDATES_DIR / tag / "MANIFEST.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def validated() -> dict:
    return {tag: validate_bundle(CANDIDATES_DIR / tag / "bundle") for tag in TAGS}


def test_candidates_exist():
    assert TAGS, "no candidate directories found"


@pytest.mark.parametrize("tag", TAGS)
def test_manifest_matches_bundled_files(tag, validated):
    m = manifest(tag)
    info = validated[tag]
    for key in ("files", "bytes", "eval", "models", "agents", "worst_case_hours"):
        assert info[key] == m[key], f"{tag}: MANIFEST.{key}={m[key]!r} but bundle validates as {info[key]!r}"


@pytest.mark.parametrize("tag", TAGS)
def test_manifest_schema_complete(tag):
    m = manifest(tag)
    for key in ("tag", "files", "bytes", "agents", "models", "eval", "worst_case_hours", "zip_sha256", "zip_bytes"):
        assert key in m, f"{tag}: MANIFEST.json missing {key}"
    assert m["tag"] == tag
    bundle = CANDIDATES_DIR / tag / "bundle"
    files = [p for p in bundle.rglob("*") if p.is_file() or p.is_symlink()]
    assert len(files) == m["files"], f"{tag}: bundle file count drifted from MANIFEST.files"
    assert sum(p.stat().st_size for p in files if not p.is_symlink()) == m["bytes"]


@pytest.mark.parametrize("tag", TAGS)
def test_manifest_eval_keys_and_proven_envelope(tag):
    m = manifest(tag)
    ev = m["eval"]
    assert set(ev) <= EVAL_KEYS, f"{tag}: eval_config keys outside the official schema"
    for key, proven_limit in BUDGETS["proven"].items():
        assert float(ev.get(key, proven_limit)) <= float(proven_limit), (
            f"{tag}: {key}={ev[key]} exceeds the proven budget ({proven_limit}); "
            "AGENTS.md forbids exceeding it without a measured 4xL4 panel"
        )


@pytest.mark.parametrize("tag", TAGS)
def test_worst_case_hours_formula_matches_budgets_json(tag):
    m = manifest(tag)
    cap = float(m["eval"]["max_time_minutes"])
    hours = (120 * (cap + BUDGETS["setup_minutes_per_task"]) + BUDGETS["fixed_setup_minutes"]) / 60
    assert m["worst_case_hours"] == round(hours, 2)


def test_budgets_json_agrees_with_build_submission_constants():
    assert BUDGETS["proven"] == bs.PROVEN
    assert BUDGETS["setup_minutes_per_task"] == bs.SETUP_MIN
    assert BUDGETS["fixed_setup_minutes"] == bs.FIXED_SETUP_MIN
    assert bs.HIDDEN_TASKS == 120
    assert bs.LIMIT_H - BUDGETS["margin_hours"] == 11.5


@pytest.mark.parametrize("tag", TAGS)
def test_manifest_model_is_single_and_allowed(tag):
    m = manifest(tag)
    assert len(m["models"]) == 1 and m["models"][0] in ALLOWED_MODELS


def test_manifest_zip_hashes_are_unique_hex64():
    shas = [manifest(tag)["zip_sha256"] for tag in TAGS]
    assert all(re.fullmatch(r"[0-9a-f]{64}", s) for s in shas)
    assert len(set(shas)) == len(shas), "two candidates freeze the same zip sha"
