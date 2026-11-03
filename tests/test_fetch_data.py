from harness.fetch_data import WHEEL_NAMES, COMPETITION_FILES, REFERENCE_FILES


def test_wheel_names_are_pinned():
    assert "swegemma-0.2.11-py3-none-any.whl" in WHEEL_NAMES
    assert "adk_submission-0.2.13-py3-none-any.whl" in WHEEL_NAMES
    assert "adk_eval_core-0.1.0-py3-none-any.whl" in WHEEL_NAMES
    assert "google_adk-1.36.1-py3-none-any.whl" in WHEEL_NAMES


def test_required_files_are_listed():
    assert "tasks.jsonl" in COMPETITION_FILES
    assert "task_soundness.csv" in REFERENCE_FILES
    assert "task_discrimination.csv" in REFERENCE_FILES
