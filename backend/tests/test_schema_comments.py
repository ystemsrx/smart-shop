import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from database import bootstrap, config


class SchemaCommentsTest(unittest.TestCase):
    def test_initialization_updates_comments_without_deleting_business_records(self):
        expected = json.loads((BACKEND / "database/schema-comments.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            path = str(Path(temp) / "shop.db")
            with patch.object(config, "DB_PATH", path), patch.object(bootstrap, "migrate_passwords_to_hash"):
                bootstrap.init_database()
                with closing(sqlite3.connect(path)) as db:
                    db.execute("UPDATE app_schema_comments SET document='{}' WHERE id=1")
                    db.execute("CREATE TABLE local_extension (value TEXT)")
                    db.execute("INSERT INTO local_extension VALUES ('keep')")
                    db.commit()
                bootstrap.init_database()
                with closing(sqlite3.connect(path)) as db:
                    rows = db.execute("SELECT document FROM app_schema_comments").fetchall()
                    self.assertEqual([json.loads(row[0]) for row in rows], [expected])
                    self.assertEqual(db.execute("SELECT value FROM local_extension").fetchone(), ("keep",))
                    for name, in db.execute("SELECT name FROM sqlite_schema WHERE type='table'"):
                        if name not in ("sqlite_sequence", "local_extension", "app_schema_comments"):
                            self.assertIn(name, expected["tables"])
