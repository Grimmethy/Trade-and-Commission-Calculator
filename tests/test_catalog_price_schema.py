"""catalog_items gains last_verified_at, price_status, previous_price and previous_link.

Written as unittest.TestCase (the repo convention; pytest is not declared). SCHEMA and the
`migrations` list are read statically from app/db.py with ast, so the test needs only the
standard library (app.db imports aiosqlite, which may not be installed).
"""
import ast
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PY = ROOT / "app" / "db.py"
REAL_DB = ROOT / "data" / "trade-private.db"

ORIGINAL_COLUMNS = [
    "id", "ip", "faction", "item_name", "box_price",
    "website_link", "image_url", "source_file", "imported_at",
]
EXPECTED_NEW_TYPES = {
    "last_verified_at": "TEXT",
    "price_status": "TEXT",
    "previous_price": "REAL",
    "previous_link": "TEXT",
}
ALLOWED_STATUSES = ["verified", "stale", "dead", "renamed"]


def _load_from_db_py():
    tree = ast.parse(DB_PY.read_text(encoding="utf-8"))
    schema = None
    migrations = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "SCHEMA":
                    schema = ast.literal_eval(node.value)
                if isinstance(target, ast.Name) and target.id == "migrations":
                    migrations = ast.literal_eval(node.value)
    if schema is None or migrations is None:
        raise AssertionError("SCHEMA or migrations list not found in app/db.py")
    return schema, migrations


def _catalog_migrations(migrations):
    return [m for m in migrations if m[0] == "catalog_items"]


def _apply(conn, migrations):
    # Mirrors _migrate_existing_columns() in app/db.py: ADD COLUMN only when missing.
    for table, column, ddl in migrations:
        existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
    conn.commit()


class CatalogPriceSchemaTests(unittest.TestCase):
    def setUp(self):
        self.schema, self.migrations = _load_from_db_py()
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(self.schema)
        self.conn.execute(
            "INSERT INTO catalog_items (ip, faction, item_name, box_price, source_file) "
            "VALUES ('IP', 'F', 'Item', 25.0, 'seed.json')"
        )
        _apply(self.conn, _catalog_migrations(self.migrations))

    def tearDown(self):
        self.conn.close()

    def test_new_columns_exist_with_expected_types(self):
        columns = {r[1]: r[2] for r in self.conn.execute("PRAGMA table_info(catalog_items)")}
        for name, col_type in EXPECTED_NEW_TYPES.items():
            self.assertIn(name, columns)
            self.assertEqual(columns[name], col_type)

    def test_migration_is_idempotent(self):
        before = self.conn.execute("PRAGMA table_info(catalog_items)").fetchall()
        _apply(self.conn, _catalog_migrations(self.migrations))  # second run
        after = self.conn.execute("PRAGMA table_info(catalog_items)").fetchall()
        self.assertEqual(before, after)

    def test_price_status_check_rejects_unknown_value(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "UPDATE catalog_items SET price_status = 'bogus' WHERE id = 1"
            )

    def test_price_status_check_accepts_allowed_values(self):
        for status in ALLOWED_STATUSES:
            self.conn.execute(
                "UPDATE catalog_items SET price_status = ? WHERE id = 1", (status,)
            )
        self.conn.commit()

    def test_existing_row_gets_null_for_new_columns(self):
        row = self.conn.execute(
            "SELECT last_verified_at, price_status, previous_price, previous_link "
            "FROM catalog_items WHERE id = 1"
        ).fetchone()
        self.assertEqual(tuple(row), (None, None, None, None))


@unittest.skipUnless(REAL_DB.exists(), "data/trade-private.db not present")
class CopyOfRealDatabaseTests(unittest.TestCase):
    def test_original_columns_unchanged_on_copy(self):
        schema, migrations = _load_from_db_py()
        tmpdir = tempfile.mkdtemp(prefix="ff1-copy-")
        try:
            copy_path = Path(tmpdir) / "trade-private-copy.db"
            shutil.copy(REAL_DB, copy_path)
            conn = sqlite3.connect(copy_path)
            try:
                tables = {r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                if "catalog_items" not in tables:
                    self.skipTest("catalog_items absent from the copy")
                cols = ", ".join(ORIGINAL_COLUMNS)
                before = conn.execute(
                    f"SELECT {cols} FROM catalog_items ORDER BY id").fetchall()
                _apply(conn, _catalog_migrations(migrations))
                _apply(conn, _catalog_migrations(migrations))  # runs twice
                after = conn.execute(
                    f"SELECT {cols} FROM catalog_items ORDER BY id").fetchall()
                self.assertEqual([tuple(r) for r in before], [tuple(r) for r in after])
            finally:
                conn.close()
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
