"""Mutant check for _unique_code_for_slug: each single-line mutant of the helper must make at least one test in UniqueCodeForSlugTests fail, and the unmutated helper must pass all of them.

Mutants run in memory (the helper's own source segment is exec'd with one change). app/rooms.py is never written.
Written as unittest.TestCase because the review pipeline runs Python tests with `python -m unittest`."""
import ast
import importlib.util
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
ROOMS_PATH = REPO_ROOT / "app" / "rooms.py"
SUITE_PATH = TESTS_DIR / "test_unique_code_for_slug.py"

MUTANTS = [
    ("self-row exclusion inverted", "id != ?", "id = ?"),
    ("starting suffix 1 instead of 2", "suffix = 2", "suffix = 1"),
    ("suffix step 2 instead of 1", "suffix += 1", "suffix += 2"),
]


def _helper_segment():
    source = ROOMS_PATH.read_text(encoding="utf-8")
    for node in ast.parse(source).body:
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "_unique_code_for_slug":
            return ast.get_source_segment(source, node)
    raise AssertionError("_unique_code_for_slug not found in app/rooms.py")


def _load_helper(segment):
    namespace = {}
    exec(compile(segment, str(ROOMS_PATH), "exec"), namespace)
    return namespace["_unique_code_for_slug"]


def _load_suite_class():
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    spec = importlib.util.spec_from_file_location("test_unique_code_for_slug", SUITE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.UniqueCodeForSlugTests


def _run_suite_against(helper):
    suite_class = _load_suite_class()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(suite_class)
    with mock.patch("app.rooms._unique_code_for_slug", helper):
        return unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)


class UniqueCodeMutantTests(unittest.TestCase):
    def setUp(self):
        self.segment = _helper_segment()

    def test_each_mutation_target_occurs_exactly_once(self):
        for name, old, _new in MUTANTS:
            with self.subTest(mutant=name):
                self.assertEqual(self.segment.count(old), 1, f"mutation target drifted: {old!r}")

    def test_baseline_unmutated_helper_passes_every_suite_test(self):
        result = _run_suite_against(_load_helper(self.segment))
        self.assertGreater(result.testsRun, 0)
        self.assertEqual(result.failures, [])
        self.assertEqual(result.errors, [])

    def test_each_mutant_makes_the_suite_fail(self):
        for name, old, new in MUTANTS:
            with self.subTest(mutant=name):
                mutated = self.segment.replace(old, new, 1)
                self.assertNotEqual(mutated, self.segment)
                result = _run_suite_against(_load_helper(mutated))
                self.assertTrue(result.failures or result.errors, f"mutant survived: {name}")


if __name__ == "__main__":
    unittest.main()
