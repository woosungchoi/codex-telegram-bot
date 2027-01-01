"""Regressions for Naver source spacing, link identity and detailed manuscripts."""
import base64
import copy
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/entertainment"))
import save_manuscript as writer


class ManuscriptLayoutTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            self.row("본문"),
            self.row("소제목", heading=True),
            self.row("둘째 문단"),
            self.row("출처 및 사진 크레딧", source=True, heading=True, source_heading=True),
            self.row("iMBC 연예 · 12회 작별 장면", source=True, links=[["iMBC 연예 · 12회", "https://example.com/episode"]]),
            self.row("영상 01:50", source=True, links=[["영상 01:50", "https://www.youtube.com/watch?v=example&t=110s"]]),
        ]
        self.prepared = {"rows": self.rows, "links": [x for row in self.rows for x in row["links"]]}

    @staticmethod
    def row(text, source=False, heading=False, source_heading=False, links=None, marker=None):
        return {"text": text, "html": f"<p>{text}</p>", "source": source, "isHeading": heading,
                "sourceHeading": source_heading, "links": links or [], "marker": marker}

    def document(self):
        values = []
        for row in self.rows:
            if row["links"]:
                label, url = row["links"][0]
                extra = row["text"][len(label):]
                nodes = [{"value": label, "link": {"url": url}}]
                if extra:
                    nodes.append({"value": extra})
            else:
                nodes = [{"value": row["text"]}]
            values.append({"nodes": nodes})
        return {"document": {"components": [{"@ctype": "text", "value": values}]}}

    def test_blank_paragraphs_only_before_source_section(self):
        body = writer.render_markup(self.rows)
        self.assertIn("<p>둘째 문단</p><p>&nbsp;</p><p>출처 및 사진 크레딧</p>", body)
        self.assertNotIn("&nbsp;", body.split("출처 및 사진 크레딧", 1)[1])

    def test_readback_rejects_blank_lines_and_wrong_timestamp(self):
        document = self.document()
        writer.verify_document(document, self.prepared, [])
        bad = copy.deepcopy(document)
        bad["document"]["components"][0]["value"].insert(5, {"nodes": [{"value": " "}]})
        with self.assertRaises(writer.Halt):
            writer.verify_document(bad, self.prepared, [])
        bad = copy.deepcopy(document)
        bad["document"]["components"][0]["value"][5]["nodes"][0]["link"]["url"] += "1"
        with self.assertRaises(writer.Halt):
            writer.verify_document(bad, self.prepared, [])

    def test_detailed_count_excludes_headings_and_source_links(self):
        self.rows[0] = self.row("가"*1394)
        with self.assertRaisesRegex(writer.Halt, "1,399자"):
            writer.validate_manuscript(self.rows, detailed=True)
        self.rows[0] = self.row("가"*1395)
        writer.validate_manuscript(self.rows, detailed=True)
        writer.validate_manuscript(self.rows[1:], detailed=False)

    def test_saved_classification_requires_both_fields_to_match(self):
        expected = {"categoryId": 14, "directorySeq": 12}
        writer.verify_classification({"categoryId": "14", "directorySeq": 12}, expected)
        with self.assertRaises(writer.Halt):
            writer.verify_classification({"categoryId": 14, "directorySeq": 23}, expected)
        with self.assertRaises(writer.Halt):
            writer.verify_classification({"categoryId": 14}, expected)

    def test_uncaptioned_photos_use_the_next_paragraph(self):
        attachments = [{"hide_caption": True}]
        self.rows.insert(0, self.row("표지", marker=1))
        self.assertEqual(writer.photo_positions(self.rows, attachments), [(attachments[0], "본문")])
        self.assertNotIn("표지", writer.render_markup(writer.visible_rows(self.prepared, attachments), leading_photo=True))

    def test_acknowledged_draft_resumes_by_id_without_writing(self):
        rows = [{"logNo": 123, "title": "주제"}]
        job = {"title": "주제", "attachments": [], "category": "연예/이슈"}
        with sqlite3.connect(":memory:") as db:
            db.execute("create table saves(digest,status,id)")
            db.execute("insert into saves values('key','uncertain','123')")
            with patch.object(writer, "prepare_markup", return_value=self.prepared), \
                    patch.object(writer, "verify_remote_draft") as verify:
                outcome = writer.resume_verification(None, rows, db, "key", "hash",
                    ("uncertain", "123", "hash", '{"categoryId": 14}'), job)
                self.assertEqual(outcome, {"status": "saved", "id": "123"})
                verify.assert_called_once_with(None, "123", "주제", self.prepared, [], None, None, {"categoryId": 14})
            self.assertEqual(db.execute("select status,id from saves").fetchone(), ("saved", "123"))
            with self.assertRaises(writer.Halt):
                writer.resume_verification(None, [{"logNo": 124, "title": "주제"}], db, "key", "hash",
                    ("uncertain", "123", "hash", "{}"), job)

    def test_common_worker_accepts_sixteen_photos_in_order(self):
        jpeg = base64.b64encode(bytes.fromhex("ffd8ff")).decode()
        photos = [{"name": f"photo_{i}.jpg", "base64": jpeg, "hide_caption": True} for i in range(16)]
        decoded = writer.read_attachments({"photos": photos})
        self.assertEqual([asset["name"] for asset in decoded], [asset["name"] for asset in photos])
        self.assertEqual(decoded[-1]["caption"], "NAVERPHOTO16")


if __name__ == "__main__":
    unittest.main()
