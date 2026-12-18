import tempfile
import unittest
from pathlib import Path

import db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tempdir.name) / "test.db"
        db.init_db(self.path)

    def tearDown(self):
        self.tempdir.cleanup()

    def test_profile_document_chunks_and_history(self):
        profile_id = db.insert_profile({
            "name": "Test Student",
            "education": "CSE",
            "skills": "Python",
            "goals": "AI engineer",
        }, self.path)
        self.assertTrue(db.update_profile(profile_id, {"skills": "Python, SQL"}, self.path))
        self.assertEqual(db.get_profile(self.path)["skills"], "Python, SQL")

        document_id = db.store_document("sample.txt", "txt", self.path)
        db.store_document_chunks(document_id, ["Python sample text.", "SQL sample text."], self.path)
        self.assertEqual(len(db.list_chunks(self.path)), 2)

        chat_id = db.save_chat_history("session-1", "Question?", "Answer.", "[]", self.path)
        self.assertTrue(chat_id)
        self.assertEqual(db.get_chat_history("session-1", self.path)[0]["question"], "Question?")
        db.delete_chat_history("session-1", self.path)
        self.assertEqual(db.get_chat_history("session-1", self.path), [])


if __name__ == "__main__":
    unittest.main()
