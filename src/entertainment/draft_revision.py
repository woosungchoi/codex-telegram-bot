"""Update exact blocks in an existing Naver draft through the common worker."""
import copy
import hashlib
import json
import re
from contextlib import ExitStack
from urllib.parse import parse_qs, urlencode, urlsplit

import save_manuscript as writer
from run import BLOG_ID, BODY, PROFILE, Halt


def http_url(value):
    parsed = urlsplit(value)
    return parsed.scheme in ("http", "https") and bool(parsed.hostname)


def prepare_revision(job):
    if not re.fullmatch(r"[0-9]+", str(job["draft_id"])):
        raise Halt("기존 네이버 임시저장 번호를 입력해 주세요.")
    if set(job) - {"draft_id", "title", "edits", "photo_requirements", "preview"}:
        raise Halt("기존 임시글에는 대상 번호·제목과 변경할 항목만 보내 주세요.")
    edits = job.get("edits")
    if not isinstance(edits, dict) or not edits or set(edits) - {"paragraphs", "credits", "photos"}:
        raise Halt("수정할 본문·출처·사진을 지정해 주세요.")
    paragraphs, credits, photos = (edits.get(key, []) for key in ("paragraphs", "credits", "photos"))
    for group, required, optional in (
        (paragraphs, ("before", "after"), ()),
        (credits, ("url", "before", "after"), ("replace_url",)),
        (photos, ("before", "photo"), ()),
    ):
        if not isinstance(group, list) or any(
            not isinstance(row, dict) or not set(required) <= row.keys()
            or row.keys() - set(required) - set(optional)
            or any(not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value
                   for key, value in row.items() if key != "photo")
            for row in group
        ):
            raise Halt("수정할 기존 값과 바꿀 값을 한 항목씩 정확히 지정해 주세요.")
    if not (paragraphs or credits or photos):
        raise Halt("수정할 항목이 없어요.")
    if any(not http_url(row["url"]) or not http_url(row.get("replace_url", row["url"])) for row in credits):
        raise Halt("출처에는 확인한 HTTP(S) 주소를 입력해 주세요.")
    if (len({writer.normalized(x["before"]) for x in paragraphs}) != len(paragraphs)
            or len({(x["url"], x["before"]) for x in credits}) != len(credits)
            or len({x["before"] for x in photos}) != len(photos)):
        raise Halt("같은 대상을 한 번만 지정해 주세요.")
    if any(not isinstance(row["photo"], dict) for row in photos):
        raise Halt("교체할 사진 파일과 확인 기록을 입력해 주세요.")
    attachments = writer.read_attachments({
        "photos": [row["photo"] for row in photos],
        "photo_requirements": job.get("photo_requirements", {}),
    })
    return paragraphs, credits, list(zip(photos, attachments))


def text_groups(components):
    source = False
    for component in components:
        if component.get("@ctype") != "text":
            continue
        for paragraph in component.get("value", []):
            nodes = [node for node in paragraph.get("nodes", []) if isinstance(node.get("value"), str)]
            text = writer.normalized("".join(node["value"] for node in nodes))
            if re.match(r"^(출처|자료 출처|사진 크레딧)(?:\s|$)", text):
                source = True
            yield source, text, nodes


def only(matches, message):
    if len(matches) != 1:
        raise Halt(message)
    return matches[0]


def image_components(model):
    return [c for c in model["document"]["components"] if c.get("@ctype") == "image"]


def plan_update(baseline, edits, uploaded=None):
    updated = copy.deepcopy(baseline)
    components = updated["document"]["components"]
    paragraphs, credits, photos = edits
    groups = list(text_groups(components))
    original_images = image_components(updated)
    picture_names = {picture.get("fileName") for picture in original_images}
    for row in paragraphs:
        nodes = only([nodes for source, text, nodes in groups
                      if not source and text == writer.normalized(row["before"])],
                     "교체할 본문 문단을 하나로 찾지 못했어요.")
        if (any(node.get("link") for node in nodes)
                or len({json.dumps(node.get("style"), sort_keys=True) for node in nodes if node["value"]}) != 1):
            raise Halt("여러 서식이나 링크가 섞인 문단은 부분 교체할 수 없어요.")
        active = [node for node in nodes if node["value"]]
        active[0]["value"] = row["after"].strip()
        for node in active[1:]:
            node["value"] = ""
    for row in credits:
        node = only([node for source, _, nodes in groups if source for node in nodes
                     if (node.get("link") or {}).get("url") == row["url"] and node["value"].strip() == row["before"]],
                    "교체할 출처 링크를 하나로 찾지 못했어요.")
        node["value"] = row["after"].strip()
        node["link"]["url"] = row.get("replace_url", row["url"])
    for row, asset in photos:
        index = only([i for i, component in enumerate(components)
                      if component.get("@ctype") == "image" and component.get("fileName") == row["before"]],
                     "교체할 기존 사진 파일명을 하나로 확인하지 못했어요.")
        if asset["name"] in picture_names:
            raise Halt("새 사진에는 기존 사진과 다른 파일명을 사용해 주세요.")
        if uploaded is not None:
            picture = copy.deepcopy(uploaded[asset["name"]])
            if urlsplit(picture.get("src", "")).scheme != "https":
                raise Halt("네이버 이미지 업로드 결과를 확인하지 못했어요.")
            for key in ("align", "caption"):
                if key in components[index]:
                    picture[key] = components[index][key]
            components[index] = picture
    return updated


def signature(model, metadata=None):
    """Ignore editor-generated IDs and empty style defaults."""
    def stable(value):
        if isinstance(value, list):
            return [stable(item) for item in value]
        if isinstance(value, dict):
            return {key: stable(item) for key, item in value.items() if key != "id"
                    and not (key == "style" and (not item or item == {"@ctype": "paragraphStyle"}))}
        return value

    components = model["document"]["components"]
    return hashlib.sha256(json.dumps([stable(components), metadata], sort_keys=True).encode()).hexdigest()


def read_model(remote, draft_id):
    metadata = remote["tempPostFormView"]["postFormMeta"]
    if str(metadata["logNo"]) != draft_id:
        raise Halt("수정 대상 임시저장 번호가 달라요.")
    return json.loads(remote["documentModel"]), {k: metadata.get(k) for k in ("categoryId", "directorySeq", "tags")}


def remote_read(context, read_url, draft_id):
    response = context.request.get(read_url, timeout=12000, headers={"Cache-Control": "no-cache"})
    if not response.ok:
        raise Halt("네이버에서 임시저장본을 다시 읽지 못했어요.")
    payload = response.json()
    if not payload.get("isSuccess"):
        raise Halt("네이버에서 임시저장본을 다시 읽지 못했어요.")
    return read_model(payload["result"], draft_id)


def text_signature(model):
    return [text for text, _ in writer.model_paragraphs(model["document"]["components"]) if text]


def upload_replacements(page, baseline, photos):
    if not photos:
        return
    ui = writer.EditorInput(page)
    expected = text_signature(baseline)
    initial = len(image_components(baseline))
    used = set()
    for offset, (_, asset) in enumerate(photos, 1):
        target = next((text for text in page.locator(BODY).evaluate_all("""xs=>xs.filter(x=>
          x.innerText.trim() && x.previousElementSibling?.matches('p') &&
          !x.previousElementSibling.innerText.trim()).map(x=>x.innerText.trim().replace(/\\s+/g,' '))""")
                       if text not in used and expected.count(text) == 1), None)
        if not target:
            raise Halt("기존 내용을 보존할 수 있는 사진 입력 위치를 찾지 못했어요.")
        used.add(target)
        ui.before(target)
        with page.expect_file_chooser(timeout=9000) as chooser:
            page.locator('button[data-name="image"][data-group="documentToolbar"]').click(force=True, timeout=4500)
        chooser.value.set_files({"name": asset["name"], "mimeType": asset["mime"], "buffer": asset["bytes"]})
        page.wait_for_function("n=>document.querySelectorAll('.se-component.se-image').length===n",
                               arg=initial+offset, polling=125, timeout=18000)
        if writer.editor_text(page, BODY) != expected:
            raise Halt("사진을 입력한 뒤 기존 문단이 달라져 저장을 멈췄어요.")
    for index in range(initial+len(photos)):
        writer.wait_for_photo(page, index)


def revise(job, edits, db, request_hash):
    draft_id = str(job["draft_id"])
    db.execute("create table if not exists revisions(request_hash text primary key, target text, expected text, status text)")
    prior = db.execute("select expected,status from revisions where request_hash=? and target=?",
                       (request_hash, f"{BLOG_ID}:{draft_id}")).fetchone()
    try:
        port = int((PROFILE / "DevToolsActivePort").read_text().splitlines()[0])
    except (OSError, ValueError, IndexError):
        raise Halt("로그인된 네이버 브라우저 연결 정보를 찾지 못했어요.") from None
    with writer.sync_playwright() as playwright:
        context = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=8500).contexts[0]
        with ExitStack() as tabs:
            for _ in range(2):
                work = tabs.enter_context(writer.NaverWorkTab(context))
                if not writer.open_editor(work):
                    break
            else:
                raise Halt("복구 원고를 보존했지만 편집할 탭을 열지 못했어요.")
            page = work.page
            remote, url = writer.read_saved_draft(page, draft_id, job["title"])
            baseline, metadata = read_model(remote, draft_id)
            baseline_signature = signature(baseline, metadata)
            if prior:
                if prior[0] == baseline_signature:
                    db.execute("update revisions set status='verified' where request_hash=?", (request_hash,))
                    db.commit()
                    return {"status": "saved", "id": draft_id}
                raise Halt(f"임시저장 {draft_id}의 이전 수정 결과가 달라 재전송하지 않았어요.")
            plan_update(baseline, edits)
            if job.get("preview"):
                return {"status": "preview", "id": draft_id, "changes": sum(map(len, edits))}
            work.preserve()
            page.bring_to_front()
            upload_replacements(page, baseline, edits[2])
            current, current_metadata = remote_read(context, url, draft_id)
            if signature(current, current_metadata) != baseline_signature or current_metadata != metadata:
                raise Halt("다른 곳에서 수정된 임시글을 보존했어요.")

            sent = {"expected": None, "error": None}

            def patch_update(route):
                try:
                    if sent["expected"]:
                        raise Halt("같은 수정 요청을 이미 전송했어요.")
                    form = parse_qs(route.request.post_data, keep_blank_values=True)
                    incoming = json.loads(form["documentModel"][0])
                    if text_signature(incoming) != text_signature(baseline):
                        raise Halt("편집기의 기존 본문이 원격 원고와 달라요.")
                    upload_names = {asset["name"] for _, asset in edits[2]}
                    uploaded = {pic["fileName"]: pic for pic in image_components(incoming)
                                if pic.get("fileName") in upload_names}
                    if set(uploaded) != upload_names:
                        raise Halt("교체할 사진이 모두 업로드되지 않았어요.")
                    patched = plan_update(baseline, edits, uploaded)
                    expected = signature(patched, metadata)
                    form["documentModel"] = [json.dumps(patched, ensure_ascii=False, separators=(",", ":"))]
                    db.execute("insert into revisions values (?, ?, ?, 'uncertain')",
                               (request_hash, f"{BLOG_ID}:{draft_id}", expected))
                    db.commit()
                    sent["expected"] = expected
                    route.continue_(post_data=urlencode(form, doseq=True))
                except (Halt, KeyError, TypeError, ValueError) as error:
                    sent["error"] = str(error)
                    route.abort()

            update = "**/RabbitTempPostUpdate.naver*"
            page.route("**/RabbitTempPostWrite.naver*", lambda route: route.abort())
            page.route(update, patch_update)
            try:
                with page.expect_response(lambda r: urlsplit(r.url).path == "/RabbitTempPostUpdate.naver",
                                          timeout=16000) as saving:
                    page.locator('button[data-click-area="tpb.save"]').click(force=True, timeout=5000)
                response = saving.value
                data = response.json()
                outcome = data.get("result") or {}
                if not response.ok or not data.get("isSuccess") or str(outcome.get("logNo")) != draft_id:
                    raise Halt(f"기존 임시글 {draft_id} 수정이 거부됐어요. {outcome.get('errorCode', '')}".strip())
            except writer.PlaywrightTimeout as error:
                if not sent["expected"]:
                    raise Halt(sent["error"] or "기존 임시글 수정 요청이 전송되지 않았어요.") from error
            verified, verified_metadata = remote_read(context, url, draft_id)
            if signature(verified, verified_metadata) != sent["expected"] or verified_metadata != metadata:
                raise Halt(f"임시저장 {draft_id} 수정 후 대조가 끝나지 않아 다시 저장하지 않았어요.")
            db.execute("update revisions set status='verified' where request_hash=?", (request_hash,))
            db.commit()
            work.saved()
            return {"status": "saved", "id": draft_id, "changes": sum(map(len, edits))}
