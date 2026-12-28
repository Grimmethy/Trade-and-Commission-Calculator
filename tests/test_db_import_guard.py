import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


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


if __name__ == "__main__":
    unittest.main()
