from pathlib import Path

import pytest

from harness.official import base_python, site_packages

pytestmark = pytest.mark.skipif(not Path("third_party/venv").exists(), reason="official environment not installed")


def test_official_environment_exists():
    assert base_python().exists()
    assert site_packages().is_dir()
    assert (site_packages() / "swegemma").is_dir()
    assert (site_packages() / "adk_submission").is_dir()
