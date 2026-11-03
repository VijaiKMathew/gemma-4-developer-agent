import csv

from harness.sync import parse_submissions, tag_from_description, update


def test_parse_and_tag():
    text = "ref,fileName,date,description,status,publicScore\n1,a.csv,2026,S1 sha=abc | baseline,SubmissionStatus.COMPLETE,0.17\n"
    subs = parse_submissions(text)
    assert len(subs) == 1
    assert tag_from_description(subs[0]["description"]) == "S1"


def test_update_ledger(tmp_path):
    ledger = tmp_path / "runs.csv"
    ledger.write_text(
        "date,experiment_id,config_hash,public_score,status,notes\n"
        "2026-11-03,S1,abc,,PENDING,x\n"
    )
    subs = [{"description": "S1 sha=abc | baseline", "status": "SubmissionStatus.COMPLETE", "publicScore": "0.17"}]
    assert update(ledger, subs) == 1
    row = next(csv.DictReader(ledger.open()))
    assert row["status"] == "COMPLETE"
    assert row["public_score"] == "0.17"
