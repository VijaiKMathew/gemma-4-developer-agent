import hashlib

from harness import ledger
from harness.submit import notebook, pending


def test_notebook_embeds_zip_and_sha():
    data = b"hello"
    nb = notebook(data, hashlib.sha256(data).hexdigest(), "S1")
    src = "".join(nb["cells"][0]["source"])
    assert "submission.zip" in src
    assert hashlib.sha256(data).hexdigest() in src
    assert "agent.yaml" in src


def test_pending_parses_status(monkeypatch):
    table = "ref,fileName,date,status\n1,a.csv,2026-11-03,SubmissionStatus.PENDING\n"
    monkeypatch.setattr("harness.submit.kaggle", lambda *a, **k: table)
    assert len(pending()) == 1


def test_pending_ignores_complete(monkeypatch):
    table = "ref,fileName,date,status\n1,a.csv,2026-11-03,SubmissionStatus.COMPLETE\n"
    monkeypatch.setattr("harness.submit.kaggle", lambda *a, **k: table)
    assert pending() == []


def test_ledger_appends_header_once(tmp_path, monkeypatch):
    runs = tmp_path / "runs.csv"
    monkeypatch.setattr(ledger, "RUNS", runs)
    ledger.append("S1", "a" * 64, "PENDING", "first")
    ledger.append("S2", "b" * 64, "PENDING", "second")
    lines = runs.read_text().splitlines()
    assert lines[0].startswith("date,experiment_id")
    assert len(lines) == 3
    assert ledger.tags() == {"S1", "S2"}
    assert ledger.pending_tags() == {"S1", "S2"}
    ledger.append("S3", "c" * 64, "COMPLETE", "scored")
    assert "S3" in ledger.tags()
    assert "S3" not in ledger.pending_tags()
