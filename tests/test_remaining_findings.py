import json
import zipfile

import pytest

from harness import submit
from harness.fetch_data import _safe_extract_zip
from harness.submit import budget_gate, pending


def test_safe_extract_zip_extracts_normal_files(tmp_path):
    zip_path = tmp_path / "good.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("a/file.txt", "ok")
    dest = tmp_path / "out"
    _safe_extract_zip(zip_path, dest)
    assert (dest / "a" / "file.txt").read_text() == "ok"


@pytest.mark.parametrize("bad_name", ["../evil.txt", "/etc/passwd", "a/../../evil.txt"])
def test_safe_extract_zip_rejects_traversal(tmp_path, bad_name):
    zip_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr(bad_name, "boom")
    with pytest.raises(RuntimeError, match="unsafe zip"):
        _safe_extract_zip(zip_path, tmp_path / "out")


def test_budget_gate_requires_matching_tag_and_sha(tmp_path):
    s = tmp_path / "summary.json"
    s.write_text(json.dumps({"agent_phase_s_mean": 100.0, "tag": "S1", "sha256": "abc"}))
    info = {"worst_case_hours": 17.25}
    ok, why = budget_gate(info, s, expected_tag="S2", expected_sha="abc")
    assert not ok and "tag" in why
    ok, why = budget_gate(info, s, expected_tag="S1", expected_sha="xyz")
    assert not ok and "sha256" in why
    ok, why = budget_gate(info, s, expected_tag="S1", expected_sha="abc")
    assert ok and "projected" in why


def test_pending_requests_large_submission_page(monkeypatch):
    calls = []

    def fake_kaggle(*args, timeout=600):
        calls.append(args)
        return "ref,fileName,date,description,status,publicScore,privateScore\n1,a,2026,old,SubmissionStatus.COMPLETE,\n"

    monkeypatch.setattr(submit, "kaggle", fake_kaggle)
    assert pending() == []
    assert "--page-size" in calls[0]
    assert "200" in calls[0]
