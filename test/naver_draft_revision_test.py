"""Targeted edits and photo checks exercise the worker without writing to Naver."""
import base64
import copy
import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/entertainment"))
from draft_revision import plan_update, prepare_revision, signature, text_signature
from save_manuscript import Halt, read_attachments


def text(value, url=None):
    node = {"value": value, "style": {"bold": False}}
    if url:
        node["link"] = {"url": url}
    return {"nodes": [node]}


def attachment(kind):
    raw = bytes.fromhex("ffd8ff")
    return {
        "name": "replacement.jpg", "base64": base64.b64encode(raw).decode(), "kind": kind,
        "source_url": "https://example.com/report", "evidence": "보도 시각 00:06에 확인",
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


class DraftRevisionTests(unittest.TestCase):
    def setUp(self):
        self.model = {"document": {"components": [
            {"@ctype": "documentTitle", "title": [{"nodes": [{"value": "제목"}]}]},
            {"@ctype": "text", "value": [text("첫 문단"), text("바꿀 문장")]},
            {"@ctype": "image", "fileName": "old.jpg", "src": "https://example.com/old.jpg",
             "caption": [{"nodes": [{"value": "기존 캡션"}]}]},
            {"@ctype": "sticker", "seq": "3"},
            {"@ctype": "text", "value": [text("출처 및 사진 크레딧"), text("자료명", "https://example.com/old")]},
        ]}}

    def test_headline_does_not_count_as_anchor_with_footage(self):
        photo = attachment("headline")
        with self.assertRaisesRegex(Halt, "anchor_and_scene"):
            read_attachments({"photos": [photo], "photo_requirements": {"anchor_and_scene": 1}})
        photo["expected_kind"] = "anchor_and_scene"
        with self.assertRaisesRegex(Halt, "종류"):
            read_attachments({"photos": [photo]})

    def test_photo_review_applies_to_exact_bytes(self):
        photo = attachment("anchor_and_scene")
        self.assertEqual(read_attachments({"photos": [photo]})[0]["kind"], "anchor_and_scene")
        photo["sha256"] = "0" * 64
        with self.assertRaisesRegex(Halt, "SHA-256"):
            read_attachments({"photos": [photo]})

    def test_partial_edit_preserves_unrelated_components_and_photo_caption(self):
        edits = prepare_revision({"draft_id": "12345", "edits": {
            "paragraphs": [{"before": "바꿀 문장", "after": "새 문장"}],
            "credits": [{"url": "https://example.com/old", "before": "자료명", "after": "새 자료명",
                         "replace_url": "https://example.com/new"}],
            "photos": [{"before": "old.jpg", "photo": attachment("rally")}],
        }, "photo_requirements": {"rally": 1}})
        before = copy.deepcopy(self.model)
        result = plan_update(self.model, edits, {"replacement.jpg": {
            "@ctype": "image", "fileName": "replacement.jpg", "src": "https://example.com/new.jpg",
        }})
        self.assertEqual(self.model, before)
        old, new = self.model["document"]["components"], result["document"]["components"]
        self.assertEqual([old[0], old[3]], [new[0], new[3]])
        self.assertEqual(new[2]["caption"], old[2]["caption"])
        self.assertEqual(new[2]["fileName"], "replacement.jpg")
        self.assertEqual(text_signature(result), ["첫 문단", "새 문장", "출처 및 사진 크레딧", "새 자료명"])
        self.assertNotEqual(signature(result), signature(before))

    def test_missing_old_value_blocks_revision(self):
        with self.assertRaisesRegex(Halt, "하나로"):
            plan_update(self.model, ([{"before": "다른 문장", "after": "새 문장"}], [], []))
