import base64
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "entertainment"))
import local_blog


def bundle():
    return {
        "category": "연예/이슈", "topic": "스타·연예인", "angle": "공식 공개 소식",
        "headings": ["공개 소식", "공연의 구성", "주요 장면", "현장 분위기", "마무리 무대"],
        "tags": [f"공개소식{index}" for index in range(12)],
        "sources": [{"title": "공식 자료", "body": "공개 소식의 확인 자료 0 1 2 3 4",
                     "url": "https://example.org/source"}],
        "photos": [
            {"section": index, "name": f"photo_{index}.jpg",
             "base64": base64.b64encode(bytes.fromhex("ffd8ff")).decode(),
             "credit": f"공식 스틸 {index}", "url": f"https://example.org/photo/{index}"}
            for index in (5, 1, 3, 2, 4)
        ],
    }


def model_output():
    titles = [f"공식 자료로 정리한 공개 소식과 공연 현장의 주요 장면 {index}" for index in range(5)]
    return {
        "titles": titles, "title": titles[0],
        "intro": "공식 채널에서 공개한 새 소식을 정리합니다.",
        "sections": [
            {"heading": heading,
             "paragraphs": [
                 "공연을 돌아보면서 프로그램에 관한 배경과 현장 분위기에 관해 여러 가지 관점에서 살펴봅니다. " * 3,
                 "공개 소식이 어떤 방식으로 소개되었는지 주요 장면과 함께 살펴볼 수 있습니다. " * 3,
             ]}
            for heading in ("공개 소식", "공연의 구성", "주요 장면", "현장 분위기", "마무리 무대")
        ],
        "closing": "공식 소식과 실제 현장 장면을 함께 살펴봤습니다.",
        "takeaway": "공식 자료를 다시 볼 수 있습니다.",
        "question": "어떤 장면이 기억에 남으셨나요?",
        "tags": [f"공연{index}" for index in range(12)],
    }


class LocalBlogTests(unittest.TestCase):
    def test_one_model_call_and_deterministic_photos_in_existing_saver(self):
        with patch.object(local_blog.run, "generate", return_value=model_output()) as model, \
                patch.object(local_blog.save_manuscript, "save_job", return_value={"status": "saved", "id": "123"}) as save:
            output = local_blog.execute([bundle()], save=True)
        self.assertEqual(model.call_count, 1)
        self.assertEqual(model.call_args.kwargs["model"], "qwen3.5:9b")
        self.assertEqual(output[0]["id"], "123")
        job = save.call_args.args[0]
        self.assertEqual([p["name"] for p in job["photos"]], [f"photo_{i}.jpg" for i in range(1, 6)])
        self.assertEqual(job["markup"].count("BLOGDRAFTPHOTOANCHOR:"), 5)
        self.assertIn("https://example.org/source", job["markup"])
        self.assertEqual(job["tags"], bundle()["tags"])

    def test_rejected_draft_is_never_retried_or_saved(self):
        with patch.object(local_blog.run, "generate", return_value={"hold": True}) as model, \
                patch.object(local_blog.save_manuscript, "save_job") as save:
            output = local_blog.execute([bundle()], save=True)
        self.assertEqual(model.call_count, 1)
        self.assertEqual(output[0]["status"], "skipped")
        save.assert_not_called()

    def test_preview_never_calls_saver(self):
        with patch.object(local_blog.run, "generate", return_value=model_output()), \
                patch.object(local_blog.save_manuscript, "save_job") as save:
            output = local_blog.execute([bundle()], save=False)
        self.assertEqual(output[0]["status"], "preview")
        self.assertNotIn("photos", output[0])
        save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
