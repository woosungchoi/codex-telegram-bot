"""Write and optionally save prepared Naver blog jobs with one local model call each."""

import html
import json
import re
import sys
from urllib.parse import urlsplit

import run
import save_manuscript

MODEL = "qwen3.5:9b"
MAX_BATCH_INPUT = 45_000_000


class InvalidJob(ValueError):
    """An incomplete or rejected manuscript must not reach the editor."""


def label(value, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise InvalidJob("필수 제작 정보 또는 원문 요약을 확인해 주세요.")
    return value.strip()


def source_url(value):
    address = urlsplit(label(value, 1800))
    if address.scheme != "https" or not address.hostname or address.username or address.password:
        raise InvalidJob("출처에는 원문 HTTPS 주소가 필요합니다.")
    return value


def prepare(item):
    if not isinstance(item, dict):
        raise InvalidJob("글 입력은 JSON 객체여야 합니다.")
    category, topic = (label(item.get(key), 80) for key in ("category", "topic"))
    if item.get("requires_review"):
        raise InvalidJob("초기 검토에서 사람이 확인해야 할 주장으로 표시된 글입니다.")
    sources = item.get("sources")
    photos = item.get("photos")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 5:
        raise InvalidJob("확인된 자료 1~5건이 필요합니다.")
    if not isinstance(photos, list) or not 5 <= len(photos) <= 10:
        raise InvalidJob("확인한 본문 사진 5~10장이 필요합니다.")
    if not all(isinstance(row, dict) for row in sources + photos):
        raise InvalidJob("자료와 사진에는 원문 또는 제작자 정보가 필요합니다.")
    sources = [
        dict(title=label(row.get("title"), 160), body=label(row.get("body"), 1800),
             url=source_url(row.get("url"))) for row in sources
    ]
    tags = item.get("tags")
    if (not isinstance(tags, list) or not 10 <= len(tags) <= 15
            or not all(isinstance(tag, str) and re.fullmatch(r"[가-힣A-Za-z0-9_]{1,20}", tag) for tag in tags)
            or len(set(tags)) != len(tags)):
        raise InvalidJob("10~15개의 서로 다른 태그가 필요합니다.")
    positions = {}
    for photo in photos:
        section = photo.get("section")
        if type(section) is not int or not 1 <= section <= 5:
            raise InvalidJob("사진 위치는 소제목 번호 1~5로 지정해 주세요.")
        before = photo.get("before", 1 if (section, 1) not in positions else 2)
        if type(before) is not int or before not in (1, 2) or (section, before) in positions:
            raise InvalidJob("사진마다 서로 다른 소제목·문단 위치를 지정해 주세요.")
        label(photo.get("credit"), 250)
        source_url(photo.get("url"))
        positions[section, before] = photo

    ordered = [positions[key] for key in sorted(positions)]
    attachments = [
        dict(name=photo.get("name"), base64=photo.get("base64"), hide_caption=True,
             **{key: photo[key] for key in ("kind", "expected_kind", "source_url", "evidence", "sha256") if key in photo})
        for photo in ordered
    ]
    if not all(isinstance(photo["name"], str) and isinstance(photo["base64"], str) for photo in attachments):
        raise InvalidJob("실제 사진의 파일 이름과 바이트가 필요합니다.")
    save_manuscript.read_attachments({"photos": attachments, "photo_requirements": item.get("photo_requirements", {})})
    return category, topic, sources, tags, positions, attachments


def source_row(title, url):
    return f'<p><a href="{html.escape(url, quote=True)}">{html.escape(title)}</a></p>'


def object_schema(properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def manuscript_schema():
    def text(minimum, maximum):
        return {"type": "string", "minLength": minimum, "maxLength": maximum}

    section = object_schema(dict(heading=text(4, 24), first=text(116, 125), second=text(116, 125)))
    return object_schema(dict(
        hold={"type": "boolean"},
        titles={"type": "array", "items": text(25, 45), "minItems": 5, "maxItems": 5},
        title_index={"type": "integer", "enum": [0, 1, 2, 3, 4]},
        intro=text(125, 145), **{f"section{i}": section for i in range(1, 6)},
        closing=text(115, 135), takeaway=text(8, 50), question=text(8, 50),
    ))


def draft(item):
    category, topic, sources, tags, positions, attachments = prepare(item)
    questions = item.get("questions", [])
    if not isinstance(questions, list) or len(questions) > 5:
        raise InvalidJob("독자 질문은 최대 다섯 개까지 전달해 주세요.")
    questions = [label(question, 140) for question in questions]
    assignment = label(item.get("angle"), 250)
    headings = item.get("headings")
    if not isinstance(headings, list) or len(headings) != 5:
        raise InvalidJob("사진 위치에 대응하는 소제목 다섯 개가 필요합니다.")
    headings = [label(heading, 80) for heading in headings]
    if len(set(headings)) != 5:
        raise InvalidJob("서로 다른 소제목을 지정해 주세요.")
    post = run.generate(
        sources, questions,
        "검증된 자료만 사용한다. 소제목별 두 문단에 구체적 배경과 사례를 풀고 "
        "도입, 본문, 마무리를 합해 공백 포함 1,400~1,500자를 작성한다. 태그는 코드가 추가한다. "
        "자료에 없는 직책·반응·파급력·동기는 단정하지 않는다.",
        model=MODEL, context={"angle": assignment, "headings_in_order": headings}, output_schema=manuscript_schema(),
    )
    if isinstance(post, dict):
        post["tags"] = tags
        sections = post.get("sections")
        if isinstance(sections, list) and len(sections) == 5:
            for heading, section in zip(headings, sections):
                if isinstance(section, dict):
                    section["heading"] = heading
    issue = run.validation_issue(post, sources, strict_body=True)
    if issue:
        raise InvalidJob(f"로컬 원고가 검수를 통과하지 못했습니다. {issue}")
    parts = [f'<p>{html.escape(post["intro"])}</p>']
    photo_index = 0
    for index, section in enumerate(post["sections"], 1):
        parts.append(f'<h2>{html.escape(section["heading"])}</h2>')
        for before, paragraph in enumerate(section["paragraphs"], 1):
            if (index, before) in positions:
                photo_index += 1
                parts.append(f"<p>BLOGDRAFTPHOTOANCHOR:{photo_index}</p>")
            parts.append(f"<p>{html.escape(paragraph)}</p>")
    parts.extend(f"<p>{html.escape(text)}</p>" for text in
                 (post["closing"], "한줄평 · " + post["takeaway"], "댓글 질문 · " + post["question"]))
    parts.append("<h2>출처 및 사진 크레딧</h2>")
    parts.extend(source_row(source["title"], source["url"]) for source in sources)
    parts.extend(source_row(positions[key]["credit"], positions[key]["url"]) for key in sorted(positions))
    return dict(title=post["title"], titles=post["titles"], markup="".join(parts),
                photos=attachments, tags=tags, category=category, topic=topic, detailed=True,
                sticker="ogq_5e3bd7cbf8b23-23",
                **({"photo_requirements": item["photo_requirements"]} if "photo_requirements" in item else {}))


def execute(batch, save):
    if not isinstance(batch, list) or not 1 <= len(batch) <= 30:
        raise InvalidJob("실행 단위에 검증한 글 1~30건이 필요합니다.")
    results = []
    for index, item in enumerate(batch, 1):
        try:
            job = draft(item)
        except (InvalidJob, run.Halt) as error:
            results.append(dict(index=index, status="skipped", message=str(error)))
            continue
        except (OSError, ValueError, KeyError, TypeError) as error:
            results.append(dict(index=index, status="stopped", message=f"로컬 집필 응답을 검증하지 못했습니다. ({type(error).__name__})"))
            break
        if not save:
            preview = {key: value for key, value in job.items() if key != "photos"}
            results.append(dict(index=index, status="preview",
                                photo_count=len(job["photos"]), **preview))
            continue
        try:
            outcome = save_manuscript.save_job(job)
        except run.Halt as error:
            results.append(dict(index=index, status="stopped", message=str(error)))
            break
        except Exception as error:
            results.append(dict(index=index, status="unverified", message=f"원격 저장 결과를 확인하지 못했습니다. ({type(error).__name__})"))
            break
        results.append(dict(index=index, title=job["title"], photo_count=len(job["photos"]), **outcome))
    return results


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preview", "save"))
    mode = parser.parse_args().mode
    raw = sys.stdin.buffer.read(MAX_BATCH_INPUT + 1)
    if len(raw) > MAX_BATCH_INPUT:
        raise InvalidJob("회차의 자료와 사진 합계가 입력 한도를 초과했습니다.")
    return execute(json.loads(raw), save=(mode == "save"))


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (InvalidJob, ValueError) as error:
        print(json.dumps({"status": "blocked", "message": str(error)}, ensure_ascii=False))
        sys.exit(1)
