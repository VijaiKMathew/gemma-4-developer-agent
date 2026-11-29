import csv

from harness.sync import parse_submissions, tag_from_description, update


def test_parse_and_tag():
    text = "ref,fileName,date,description,status,publicScore\n1,a.csv,2026,S1 sha=abc | baseline,SubmissionStatus.COMPLETE,0.17\n"
    subs = parse_submissions(text)
    assert len(subs) == 1
    assert tag_from_description(subs[0]["description"]) == "S1"


def test_scored_draw_stays_when_a_resubmit_is_pending(tmp_path):
    ledger = tmp_path / "runs.csv"
    ledger.write_text(
        "date,experiment_id,config_hash,public_score,status,notes\n"
        "2026-11-23,S49,82b82a42bd6b,0.18,COMPLETE,first draw\n"
        "2026-11-29,S49,82b82a42bd6b,,PENDING,second draw\n"
    )
    subs = [
        {"description": "S49 sha=82b82a42bd6b | second draw", "status": "SubmissionStatus.PENDING", "publicScore": ""},
        {"description": "S49 sha=82b82a42bd6b | first draw", "status": "SubmissionStatus.COMPLETE", "publicScore": "0.18"},
    ]
    assert update(ledger, subs) == 0
    rows = list(csv.DictReader(ledger.open()))
    assert rows[0]["public_score"] == "0.18" and rows[0]["status"] == "COMPLETE"
    assert rows[1]["status"] == "PENDING" and rows[1]["public_score"] == ""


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
