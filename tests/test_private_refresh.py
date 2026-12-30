"""FF-2: private refresh API -- result POST shape, pending-diff store, public 404, worklist.

Written as unittest.TestCase (the repo convention; pytest runs these too).
"""
import asyncio
import sqlite3
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.db as db
from app import mode, pending_diffs
from app.main import app as main_app
from app.routers import private_refresh

VALID_OK = {"item": "Night Lords Kill Team", "price": 42.5, "status": "ok"}


def _router_app(lifespan=None) -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    app.include_router(private_refresh.router)
    return app


class PostResultTests(unittest.TestCase):
    def setUp(self):
        pending_diffs.store.clear()
        self.client = TestClient(_router_app())

    def tearDown(self):
        pending_diffs.store.clear()

    def test_valid_ok_result_is_stored_as_pending_diff(self):
        r = self.client.post("/private/refresh/results", json=VALID_OK)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(r.json(), {"stored": True, "id": 1})
        records = pending_diffs.store.snapshot()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["item"], "Night Lords Kill Team")
        self.assertEqual(records[0]["price"], 42.5)
        self.assertEqual(records[0]["status"], "ok")
        self.assertIn("received_at", records[0])

    def _assert_refused(self, body, field_or_message):
        r = self.client.post("/private/refresh/results", json=body)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertIn(field_or_message, r.text)
        self.assertEqual(pending_diffs.store.snapshot(), [])

    def test_bogus_status_is_refused(self):
        self._assert_refused({**VALID_OK, "status": "bogus"}, "status")

    def test_negative_price_is_refused(self):
        self._assert_refused({**VALID_OK, "price": -1}, "price")

    def test_renamed_without_new_name_or_link_is_refused(self):
        self._assert_refused({"item": "X", "price": 1, "status": "renamed"},
                             "renamed needs new_name or new_link")

    def test_body_without_item_is_refused(self):
        body = {"price": 1, "status": "ok"}
        self._assert_refused(body, "item")

    def test_second_valid_result_gets_next_id(self):
        self.client.post("/private/refresh/results", json=VALID_OK)
        r = self.client.post("/private/refresh/results", json=VALID_OK)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(r.json(), {"stored": True, "id": 2})
        self.assertEqual(len(pending_diffs.store.snapshot()), 2)

    def test_zero_price_is_accepted(self):
        r = self.client.post("/private/refresh/results", json={**VALID_OK, "price": 0})
        self.assertEqual(r.status_code, 202, r.text)
        records = pending_diffs.store.snapshot()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["price"], 0)

    def test_price_just_below_zero_is_refused(self):
        self._assert_refused({**VALID_OK, "price": -0.01}, "price")

    def test_every_allowed_status_is_accepted(self):
        for status in ["ok", "dead", "renamed", "challenge"]:
            with self.subTest(status=status):
                body = {"item": "X", "price": 1, "status": status}
                if status == "renamed":
                    body["new_name"] = "Y"
                r = self.client.post("/private/refresh/results", json=body)
                self.assertEqual(r.status_code, 202, r.text)

    def test_renamed_with_new_name_only_is_accepted(self):
        body = {"item": "X", "price": 1, "status": "renamed", "new_name": "Y"}
        r = self.client.post("/private/refresh/results", json=body)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(pending_diffs.store.snapshot()[0]["new_name"], "Y")

    def test_renamed_with_new_link_only_is_accepted(self):
        body = {"item": "X", "price": 1, "status": "renamed", "new_link": "https://example.test/x"}
        r = self.client.post("/private/refresh/results", json=body)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(pending_diffs.store.snapshot()[0]["new_link"], "https://example.test/x")


class PublicInstanceTests(unittest.TestCase):
    def setUp(self):
        if mode.MODE != "public":
            self.skipTest("public-404 check needs TRADE_MODE=public")
        pending_diffs.store.clear()
        self.client = TestClient(main_app)

    def tearDown(self):
        pending_diffs.store.clear()

    def test_public_worklist_is_404(self):
        r = self.client.get("/private/refresh/worklist")
        self.assertEqual(r.status_code, 404)

    def test_public_results_is_404_and_stores_nothing(self):
        r = self.client.post("/private/refresh/results", json=VALID_OK)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(pending_diffs.store.snapshot(), [])


class DbIsolationMixin:
    def _use_temp_db(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_path = db.DATABASE_PATH
        self._old_seed = db.CATALOG_SEED_PATH
        self.db_path = f"{self._tmp.name}/t.db"
        db.DATABASE_PATH = self.db_path
        db.CATALOG_SEED_PATH = Path(self._tmp.name) / "no_seed.json"

    def _restore_db(self):
        db.DATABASE_PATH = self._old_path
        db.CATALOG_SEED_PATH = self._old_seed
        self._tmp.cleanup()


class ResultPostLeavesCatalogAloneTests(DbIsolationMixin, unittest.TestCase):
    def setUp(self):
        self._use_temp_db()
        conn = sqlite3.connect(self.db_path)
        conn.executescript(db.SCHEMA)
        conn.execute("INSERT INTO catalog_items (ip, faction, item_name, box_price, source_file) "
                     "VALUES ('IP', 'F', 'Unit', 10, 'seed')")
        conn.commit()
        conn.close()
        pending_diffs.store.clear()

    def tearDown(self):
        pending_diffs.store.clear()
        self._restore_db()

    def _catalog_rows(self):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute("SELECT * FROM catalog_items ORDER BY id").fetchall()
        finally:
            conn.close()

    def test_valid_post_leaves_catalog_items_identical(self):
        before = self._catalog_rows()
        r = TestClient(_router_app()).post("/private/refresh/results", json=VALID_OK)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(self._catalog_rows(), before)


class PrivateWorklistTests(DbIsolationMixin, unittest.TestCase):
    def setUp(self):
        self._use_temp_db()
        conn = sqlite3.connect(self.db_path)
        conn.executescript(db.SCHEMA)
        conn.execute("INSERT INTO rooms (code) VALUES ('r1')")
        conn.execute("INSERT INTO catalog_items (ip, faction, item_name, box_price, source_file) "
                     "VALUES ('IP', 'F', 'On List', 10, 'seed')")
        conn.execute("INSERT INTO catalog_items (ip, faction, item_name, box_price, source_file) "
                     "VALUES ('IP', 'F', 'Off List', 12, 'seed')")
        conn.execute("INSERT INTO items (room_id, side, name, unit_price, source, catalog_item_id) "
                     "VALUES (1, 'A', 'On List', 10, 'catalog', 1)")
        conn.commit()
        conn.close()

    def tearDown(self):
        self._restore_db()

    def test_worklist_lists_on_list_items_and_omits_off_list(self):
        @asynccontextmanager
        async def lifespan(app):
            await db.init_db()
            yield
            await db.close_db()

        with TestClient(_router_app(lifespan)) as client:
            r = client.get("/private/refresh/worklist")
        self.assertEqual(r.status_code, 200, r.text)
        names = [row["item_name"] for row in r.json()]
        self.assertEqual(names, ["On List"])


if __name__ == "__main__":
    unittest.main()
