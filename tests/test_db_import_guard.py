import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _import_app_db_with(aiosqlite_entry):
    """Import app.db with sys.modules['aiosqlite'] set to aiosqlite_entry.

    Returns (raised_exception_or_None). Always restores app.db in sys.modules.
    """
    saved_db = sys.modules.pop("app.db", None)
    try:
        with mock.patch.dict(sys.modules, {"aiosqlite": aiosqlite_entry}):
            try:
                import app.db  # noqa: F401
            except Exception as exc:  # noqa: BLE001
                return exc
            return None
    finally:
        sys.modules.pop("app.db", None)
        if saved_db is not None:
            sys.modules["app.db"] = saved_db


class DbImportGuardTest(unittest.TestCase):
    def test_missing_aiosqlite_raises_runtime_error_naming_venv_python(self):
        saved_db = sys.modules.pop("app.db", None)
        try:
            # A None entry in sys.modules makes `import aiosqlite` raise ImportError.
            with mock.patch.dict(sys.modules, {"aiosqlite": None}):
                with self.assertRaises(RuntimeError) as ctx:
                    import app.db  # noqa: F401
            self.assertIn(".venv/bin/python", str(ctx.exception))
        finally:
            sys.modules.pop("app.db", None)
            if saved_db is not None:
                sys.modules["app.db"] = saved_db

    def test_missing_aiosqlite_message_names_the_package(self):
        exc = _import_app_db_with(None)
        self.assertIsNotNone(exc)
        self.assertIn("aiosqlite", str(exc))
        self.assertIn(".venv/bin/python", str(exc))

    def test_missing_aiosqlite_error_type_is_exactly_runtime_error(self):
        exc = _import_app_db_with(None)
        self.assertIsNotNone(exc)
        self.assertIs(type(exc), RuntimeError)

    def test_missing_aiosqlite_chains_the_original_import_error(self):
        exc = _import_app_db_with(None)
        self.assertIsNotNone(exc)
        self.assertIsInstance(exc.__cause__, ImportError)

    def test_import_is_silent_when_aiosqlite_is_present(self):
        stub = types.ModuleType("aiosqlite")
        # app/db.py references aiosqlite.Connection at module level.
        stub.Connection = type("Connection", (), {})
        exc = _import_app_db_with(stub)
        self.assertIsNone(exc)


if __name__ == "__main__":
    unittest.main()
