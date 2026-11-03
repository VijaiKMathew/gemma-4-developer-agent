from harness.grade import (
    diff_paths,
    normalize_patch_newline,
    paths_from_test_patch,
    strip_protected,
    workspace_pythonpath,
)

PATCH = """diff --git a/src/mod.py b/src/mod.py
--- a/src/mod.py
+++ b/src/mod.py
@@ -1 +1 @@
-x
+y
diff --git a/tests/test_mod.py b/tests/test_mod.py
--- a/tests/test_mod.py
+++ b/tests/test_mod.py
@@ -1 +1 @@
-x
+y
diff --git a/pyproject.toml b/pyproject.toml
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -1 +1 @@
-x
+y
"""


def test_diff_paths():
    assert diff_paths(PATCH) == ["src/mod.py", "tests/test_mod.py", "pyproject.toml"]


def test_strip_protected_keeps_only_source():
    out = strip_protected(PATCH)
    assert "src/mod.py" in out
    assert "tests/test_mod.py" not in out
    assert "pyproject.toml" not in out


def test_test_paths_extracts_test_module():
    assert paths_from_test_patch(PATCH) == ["tests/test_mod.py"]


def test_normalize_patch_newline_and_workspace_pythonpath(tmp_path):
    assert normalize_patch_newline("diff --git a/x.py b/x.py\n+a") == "diff --git a/x.py b/x.py\n+a\n"
    assert normalize_patch_newline("   ") == ""
    ws = tmp_path / "repo"
    (ws / "src").mkdir(parents=True)
    pypath = workspace_pythonpath(ws)
    assert pypath.startswith(str(ws / "src"))
