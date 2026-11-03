from harness.grade import diff_paths, paths_from_test_patch, strip_protected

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
