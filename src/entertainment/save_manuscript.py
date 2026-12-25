"""Save a finished manuscript through the existing logged-in Naver browser."""
import base64
import fcntl
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import ExitStack, closing
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright

from run import BLOG, BLOG_ID, BODY, PROFILE, TITLE, Halt

WORKSPACE = Path.home() / ".local/share/naver-manuscript"
from naver_work_tab import NaverWorkTab

MAX_INPUT = 40_000_000
MAX_PHOTOS = 20
PHOTO_KINDS = {
    "rally", "anchor_and_scene", "field_report", "headline", "portrait",
    "program_still", "official_artwork", "other",
}


def normalized(text):
    return re.sub(r"\s+", " ", text).strip()


def open_draft_list(page):
    with page.expect_response(lambda r: urlsplit(r.url).path == "/TempPostList.naver", timeout=9500) as response:
        page.locator('button[data-click-area="tpb*s.count"]').dispatch_event("click")
    data = response.value.json()
    if not response.value.ok or not data.get("isSuccess"):
        raise Halt("네이버 임시저장 목록을 확인하지 못했어요.")
    rows = data["result"]["tempPostList"]
    page.locator('button[data-click-area="tpb*s.close"]').dispatch_event("click")
    if data["result"]["totalCount"] != len(rows):
        raise Halt("임시저장 목록 전체를 확인하지 못해 중복 검사를 완료하지 못했어요.")
    return rows


def prepare_markup(page, job):
    return page.evaluate(r"""({markup,caption,attachments})=>{
        const doc=new DOMParser().parseFromString(markup,'text/html');
        const rows=[];
        let source=false, photos=0;
        function add(e, prefix='') {
            const sourceHeading=e.matches('h2,h3,h4,h5,h6') && /^(?:출처(?:\s|$)|자료 출처(?:\s|$)|사진 크레딧(?:\s|$))/.test(e.textContent.trim());
            if(sourceHeading) source=true;
            const anchor=/^BLOGDRAFTPHOTOANCHOR(?::([1-9]\d*))?$/.exec(e.textContent.trim());
            const marker=anchor ? Number(anchor[1]||1) : null;
            if(marker) {
                if(marker!==++photos || !attachments[marker-1]) throw Error('invalid photo order');
                e.textContent=attachments[marker-1].caption || caption || '사진 '+marker;
            }
            const value=(prefix+e.textContent).replace(/\s+/g,' ').trim();
            if(!value)return;
            const isHeading=e.matches('h1,h2,h3,h4,h5,h6');
            const size=source||marker?13:isHeading?19:16;
            const text=doc.createElement('span');
            text.style.fontSize=size+'px';
            text.style.color='#000';
            text.innerHTML=(isHeading?'<b>'+e.innerHTML+'</b>':e.innerHTML);
            if(prefix)text.prepend(prefix);
            const links=[...e.querySelectorAll('a')].map(a=>[a.textContent.trim(),a.getAttribute('href')]);
            const highlights=[...e.querySelectorAll('span')]
                .filter(n=>n.style.backgroundColor==='rgb(255, 242, 168)')
                .map(n=>n.textContent.replace(/\s+/g,' ').trim());
            rows.push({text:value, html:'<p style="text-align:left;line-height:'+(source?'1.5':'1.8')+'">'+text.outerHTML+'</p>',
                marker, source, sourceHeading, isHeading, links, highlights});
        }
        for(const e of doc.body.children) {
            if(e.matches('ol,ul')) [...e.children].forEach((item,i)=>add(item,e.matches('ol')?(i+1)+'. ':'• '));
            else if(e.matches('blockquote')) [...e.children].forEach(p=>add(p,'❝ '));
            else add(e);
        }
        return {rows,photos,links:rows.flatMap(row=>row.links)};
    }""", {"markup": job["markup"], "caption": job.get("caption", ""),
             "attachments": [{"caption": x.get("caption", "")} for x in job.get("attachments", [])]})


class EditorInput:
    def __init__(self, page):
        self.page = page
        self.buffer = next(frame for frame in page.frames if frame.name.startswith("input_buffer"))

    def click(self, loc, narrow=False):
        loc.evaluate("x=>x.scrollIntoView({block:'center'})")
        x, y = loc.evaluate("""(x,n)=>{const r=n?x.getClientRects()[0]:x.getBoundingClientRect();
            return [r.x+Math.min(n?3:14,r.width/2),r.y+r.height/2]}""", narrow)
        for event in ("mousedown", "mouseup", "click"):
            loc.dispatch_event(event, dict(clientX=x, clientY=y, button=0, bubbles=True,
                                           cancelable=True, buttons=int(event == "mousedown")))
        self.page.wait_for_timeout(120)

    def key(self, key, code, meta=False):
        self.buffer.evaluate("""([k,n,m])=>{for(const t of ['keydown','keyup'])
            document.body.dispatchEvent(new KeyboardEvent(t,{key:k,code:k,keyCode:n,which:n,
            metaKey:m,bubbles:true,cancelable:true}))}""", [key, code, meta])
        self.page.wait_for_timeout(120)

    def paste(self, value, mime="text/plain"):
        self.buffer.evaluate("""([v,m])=>{const d=new DataTransfer();d.setData(m,v);
            document.body.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))}""",
                             [value, mime])
        self.page.wait_for_timeout(400)

    def before(self, text):
        target = self.page.locator(BODY).filter(has_text=re.compile("^"+re.escape(text)+"$"))
        pid = target.evaluate("""x=>x.previousElementSibling?.matches('p') &&
            !x.previousElementSibling.innerText.trim()?x.previousElementSibling.id:null""")
        if not pid:
            raise Halt("사진이나 스티커를 넣을 문단을 정확히 찾지 못했어요.")
        self.click(self.page.locator("#"+pid))


def editor_text(page, selector):
    return [normalized(text) for text in page.locator(selector).all_inner_texts() if normalized(text)]


def render_markup(rows, leading_photo=False):
    chunks = []
    for index, row in enumerate(rows):
        if not index:
            blank = leading_photo or row["marker"]
        else:
            blank = not row["source"] or not rows[index-1]["source"]
        if blank:
            chunks.append("<p>&nbsp;</p>")
        chunks.append(row["html"])
    return "".join(chunks)


def photo_positions(rows, attachments):
    positions = []
    for index, row in enumerate(rows):
        if not row["marker"]:
            continue
        asset = attachments[row["marker"]-1]
        anchor = row
        if asset["hide_caption"]:
            anchor = rows[index+1] if index+1 < len(rows) else None
            if not anchor or anchor["marker"] or anchor["source"]:
                raise Halt("무캡션 사진 표시는 사진 다음의 본문 문단과 짝지어 주세요.")
        if row["source"]:
            raise Halt("출처 영역의 앞쪽 본문에 사진을 배치해 주세요.")
        positions.append((asset, anchor["text"]))
    return positions


def validate_manuscript(rows, detailed):
    for row in rows:
        for label, url in row["links"]:
            parsed = urlsplit(url or "")
            if not label or parsed.scheme not in ("http", "https") or not parsed.hostname:
                raise Halt("표시 문구와 원문 주소가 있는 HTTP(S) 링크를 넣어 주세요.")
            if row["source"] and (re.match(r"https?://", label, re.I) or re.match(r"^\[[^]]+\]", label)):
                raise Halt("출처 링크는 짧은 자료명에만 걸어 주세요. 번호와 부가 설명은 링크 밖에 둬 주세요.")
    if not detailed:
        return
    body = [row["text"] for row in rows if not (row["source"] or row["marker"] or row["isHeading"])
            and not row["text"].startswith(("#", "한줄평", "한 줄 평", "댓글 질문"))]
    body_length = sum(len(re.sub(r"\[\d+\]", "", text)) for text in body)
    if body_length < 1400:
        raise Halt(f"자세한 글의 본문이 {body_length:,}자입니다. 장면의 전후 맥락을 보강해 1,400자 이상으로 작성해 주세요.")


def verify_source_paragraphs(actual, rows):
    source_index = next((i for i, row in enumerate(rows) if row["sourceHeading"]), None)
    if source_index is None:
        return
    actual_index = next((i for i, row in enumerate(actual) if row[0] == rows[source_index]["text"]), None)
    end = len(actual)
    while end and not actual[end-1][0] and not actual[end-1][1]:
        end -= 1
    expected = [[row["text"], row["links"]] for row in rows[source_index:]]
    if actual_index is None or actual[actual_index:end] != expected:
        raise Halt("출처에 빈 문단·카드가 있거나 링크 문구·연결 주소·순서가 원고와 달라요.")


def editor_source_paragraphs(page):
    return page.locator(".se-component.se-text, .se-component.se-oglink").evaluate_all(
        r"""components=>components.flatMap(c=>c.classList.contains('se-oglink')?[['[링크 카드]',[]]]:
            [...c.querySelectorAll('.se-text-paragraph')].map(p=>[
                p.innerText.replace(/\s+/g,' ').trim(),
                [...p.querySelectorAll('span.se-link[data-href], a[href]')]
                    .map(x=>[x.textContent.trim(),x.dataset.href||x.getAttribute('href')])
            ]))""")


def model_paragraphs(components):
    paragraphs = []
    for component in components:
        if component.get("@ctype") == "oglink":
            paragraphs.append(["[링크 카드]", []])
        if component.get("@ctype") != "text":
            continue
        for line in component["value"]:
            text, links, previous_url = [], [], None
            for node in line["nodes"]:
                value = node.get("value")
                if not isinstance(value, str):
                    continue
                text.append(value)
                url = (node.get("link") or {}).get("url")
                if url:
                    if url == previous_url:
                        links[-1][0] += value
                    else:
                        links.append([value, url])
                previous_url = url
            paragraphs.append([normalized("".join(text)), [[label.strip(), url] for label, url in links]])
    return paragraphs


def visible_rows(prepared, attachments):
    return [row for row in prepared["rows"]
            if not row["marker"] or not attachments[row["marker"]-1]["hide_caption"]]


def verify_document(model, prepared, attachments):
    components = model["document"]["components"]
    paragraphs = model_paragraphs(components)
    texts = [text for text, _ in paragraphs if text and text != "[링크 카드]"]
    images = [x for x in components if x.get("@ctype") == "image"]
    if texts != [row["text"] for row in visible_rows(prepared, attachments)] or len(images) != len(attachments):
        raise Halt("저장 문서의 본문이나 사진이 원고와 달라요.")
    if [x.get("fileName") for x in images] != [x["name"] for x in attachments] or any(
            not x.get("src", "").startswith("https://") for x in images):
        raise Halt("저장 문서의 사진 순서나 주소가 원고와 달라요.")
    if [link for _, links in paragraphs for link in links] != prepared["links"]:
        raise Halt("저장 문서의 링크 문구 또는 연결 주소가 원고와 달라요.")
    verify_source_paragraphs(paragraphs, prepared["rows"])
    intended = [row.get("highlights", []) for row in visible_rows(prepared, attachments)]
    if any(intended):
        actual = []
        for component in components:
            if component.get("@ctype") != "text":
                continue
            for line in component["value"]:
                nodes = [n for n in line["nodes"] if isinstance(n.get("value"), str) and n["value"]]
                if not normalized("".join(n["value"] for n in nodes)):
                    continue
                actual.append(highlighted_runs(nodes))
        if actual != intended:
            raise Halt("저장 문서의 형광펜 위치나 문구가 원고와 달라요.")
    expected_anchors = [anchor for _, anchor in photo_positions(prepared["rows"], attachments)]
    found_anchors = []
    for index, component in enumerate(components):
        if component.get("@ctype") == "image":
            following = model_paragraphs(components[index+1:])
            found_anchors.append(next((label for label, _ in following if label), None))
    if found_anchors != expected_anchors:
        raise Halt("저장 문서의 사진 위치가 원고와 달라요.")


def highlighted_runs(nodes):
    runs, active = [], ""
    for node in nodes:
        if (node.get("style") or {}).get("backgroundColor", "").lower() == "#fff2a8":
            active += node["value"]
        elif active:
            runs.append(normalized(active))
            active = ""
    if active:
        runs.append(normalized(active))
    return runs


def select_metadata_option(scope, name, id_pattern):
    options = scope.locator("label[for]").evaluate_all(
        r"""xs=>xs.map(label=>[
            label.textContent.trim().replace(/^하위 카테고리\s*/, ''),
            label.getAttribute('for')
        ])""")
    ids = [key for label, key in options if label == name and re.fullmatch(id_pattern, key)]
    if len(ids) != 1:
        raise Halt(f"네이버 편집기에서 설정 항목 ‘{name}’을 하나로 확인하지 못했어요.")
    scope.locator(f'label[for={json.dumps(ids[0], ensure_ascii=False)}]').dispatch_event("click")
    return int(re.fullmatch(id_pattern, ids[0])[1])


def configure_metadata(page, ui, job, anchor):
    tags, category, topic = (job.get(key) for key in ("tags", "category", "topic"))
    fields = {}
    if not (tags or category or topic):
        return fields
    panel = page.locator('div[class*="layer_publish"]')
    if not panel.count():
        page.locator('button[data-click-area="tpb.publish"]').dispatch_event("click")
        panel.wait_for(state="attached", timeout=6000)
    # Chromium can leave this finite entrance animation at its hidden first frame.
    panel.evaluate("x=>x.getAnimations().forEach(a=>a.finish())")
    panel.wait_for(state="visible", timeout=6000)
    if category:
        control = panel.locator('[data-click-area="tpb*i.category"]')
        control.dispatch_event("click")
        fields["categoryId"] = select_metadata_option(panel, category, r"(\d+)_.+")
        if normalized(control.text_content()).removeprefix("하위 카테고리").strip() != category:
            raise Halt("편집기의 카테고리 선택을 확인하지 못했어요.")
    if topic:
        control = panel.locator('[data-click-area="tpb*i.subject"]')
        control.dispatch_event("click")
        fields["directorySeq"] = select_metadata_option(page, topic, r".+_(\d+)")
        page.locator('[data-click-area="tpb*i.subjectok"]').dispatch_event("click")
        if normalized(control.text_content()).rstrip(" >") != topic:
            raise Halt("편집기의 주제 선택을 확인하지 못했어요.")
    if tags:
        field = panel.locator("#tag-input")
        panel.evaluate("x=>x.getAnimations({subtree:true}).forEach(a=>{if(Number.isFinite(a.effect.getComputedTiming().endTime))a.finish()})")
        field.wait_for(state="visible", timeout=6000)
        read_chips = """x=>[...x.parentElement.parentElement.querySelectorAll('span[aria-label]')]
                              .map(n=>n.getAttribute('aria-label'))"""
        chips = field.evaluate(read_chips)
        if chips != tags:
            if chips != tags[:len(chips)]:
                raise Halt("자동으로 입력된 태그가 원고와 달라 편집 상태를 보존했어요.")
            for tag in tags[len(chips):]:
                field.fill(tag, timeout=4000)
                field.press("Enter", timeout=4000)
            if field.evaluate(read_chips) != tags:
                raise Halt("태그 입력 결과가 원고와 달라요.")
    ui.click(anchor, True)
    panel.wait_for(state="hidden", timeout=6500)
    return fields


def verify_classification(metadata, fields):
    if any(str(metadata.get(key)) != str(value) for key, value in fields.items()):
        raise Halt("저장 문서의 카테고리 또는 네이버 글 주제가 요청과 달라요.")


def verify_tags(metadata, tags):
    if tags and metadata.get("tags") != ",".join(tags):
        raise Halt("저장 문서의 태그 또는 태그 순서가 원고와 달라요.")


def insert_closing_sticker(page, ui, rows, sticker):
    heading = next((x["text"] for x in rows if x["sourceHeading"]), None)
    if not heading:
        raise Halt("출처 소제목을 먼저 추가해 주세요. 스티커를 그 위에 배치합니다.")
    ui.before(heading)
    page.locator('button[data-name="sticker"][data-group="documentToolbar"]').dispatch_event("click")
    choice = page.locator("button.se-sidebar-element-sticker").filter(
        has_text=re.compile("^"+re.escape(sticker)+"$"))
    if not choice.count():
        pack, _, _ = sticker.rpartition("-")
        page.locator("button.se-tab-button").filter(
            has_text=re.compile("^"+re.escape(pack)+r"\s*$")).dispatch_event("click")
    choice.dispatch_event("click")
    return heading


def verify_editor_sticker(page, ui, heading):
    component = page.locator(".se-component.se-sticker")
    component.wait_for(state="attached", timeout=8000)
    component.evaluate("x=>x.scrollIntoView({block:'center'})")
    if not component.evaluate("x=>x.querySelector('.se-section').classList.contains('se-section-align-center')"):
        target = component.locator("img") if component.locator("img").count() else component.locator(".se-module-sticker")
        ui.click(target)
        page.locator('button[data-name="align"][data-value="center"][data-group="propertyToolbar"]').dispatch_event("click")
    page.wait_for_function("""()=>{
        const x=document.querySelector('.se-component.se-sticker img');
        return x?.complete && x.naturalWidth>0;
    }""", timeout=10000, polling=125)
    if not component.evaluate("""(x,heading)=>x.querySelector('.se-section').classList.contains('se-section-align-center')
            && x.nextElementSibling?.innerText.trim().split('\\n')[0].trim()===heading""", heading):
        raise Halt("출처 위 스티커의 가운데 정렬을 확인하지 못했어요.")


def verify_sticker(model, sticker):
    if not sticker:
        return
    components = model["document"]["components"]
    index = next((i for i, item in enumerate(components) if item.get("@ctype") == "sticker"), None)
    if index is None:
        raise Halt("저장 문서에서 마무리 스티커를 찾지 못했어요.")
    item = components[index]
    if f'{item.get("packCode")}-{item.get("seq")}' != sticker or item.get("align") != "center":
        raise Halt("저장 문서의 가운데 정렬 스티커가 요청과 달라요.")


def read_saved_draft(page, draft_id, title):
    """Load the exact saved draft through the authenticated editor's draft list."""
    with page.expect_response(lambda r: urlsplit(r.url).path == "/TempPostList.naver", timeout=9500) as pending:
        page.locator('button[data-click-area="tpb*s.count"]').dispatch_event("click")
    listing = pending.value.json()
    if not pending.value.ok or not listing.get("isSuccess"):
        raise Halt("저장본을 다시 열 임시저장 목록을 읽지 못했어요.")
    if not any(str(row["logNo"]) == draft_id and normalized(row["title"]) == title
               for row in listing["result"]["tempPostList"]):
        raise Halt("다시 연 목록에 동일한 임시저장 번호의 글이 없어요.")
    item = page.locator('button[data-click-area="tpb*s.tlist"]').filter(
        has=page.get_by_text(title, exact=True))
    if item.count() != 1:
        raise Halt("목록에서 다시 열 대상을 하나로 특정하지 못했어요.")
    with page.expect_response(lambda r: urlsplit(r.url).path == "/RabbitTempPostRead.naver", timeout=11000) as pending:
        item.dispatch_event("click")
    response = pending.value
    data = response.json()
    if not response.ok or not data.get("isSuccess"):
        raise Halt("네이버가 저장본 다시 열기에 성공했다는 응답을 주지 않았어요.")
    remote = data["result"]
    metadata = remote["tempPostFormView"]["postFormMeta"]
    if str(metadata["logNo"]) != draft_id:
        raise Halt("다시 열린 글의 임시저장 번호가 일치하지 않아요.")
    return remote, response.url


def verify_remote_draft(page, draft_id, title, prepared, attachments, sticker=None, tags=None, fields=None):
    remote, _ = read_saved_draft(page, draft_id, title)
    metadata = remote["tempPostFormView"]["postFormMeta"]
    verify_tags(metadata, tags)
    verify_classification(metadata, fields or {})
    model = json.loads(remote["documentModel"])
    verify_document(model, prepared, attachments)
    verify_sticker(model, sticker)
    for index in range(len(attachments)):
        wait_for_photo(page, index)


def open_editor(work):
    """Keep a resumed manuscript intact and report whether a blank editor is available."""
    page = work.page
    page.set_default_timeout(6000)
    unknown_dialog = False

    def handle_dialog(dialog):
        nonlocal unknown_dialog
        work.preserve()
        if re.search(r"(이어서? 작성|작성 중인 글|작성 중인 내용)", dialog.message):
            dialog.accept()
        else:
            unknown_dialog = True
            dialog.dismiss()

    page.on("dialog", handle_dialog)
    page.goto(f"{BLOG}/PostWriteForm.naver?blogId={BLOG_ID}", wait_until="domcontentloaded", timeout=14000)
    page.locator(f'a[href*="admin.blog.naver.com/{BLOG_ID}"]').first.wait_for(state="attached", timeout=8500)
    resume = page.get_by_role("button", name=re.compile(r"^이어서 작성(?:하기)?$"))
    if resume.count() and resume.first.is_visible():
        work.preserve()
        resume.first.dispatch_event("click")
    if unknown_dialog or page.locator('[role="dialog"]:visible,.se-popup-dim:visible').count():
        work.preserve()
        raise Halt("편집기에 처리할 수 없는 확인 창이 열려 내용을 보존했어요.")
    recovered = editor_text(page, TITLE) != ["제목"] or page.locator(BODY+" span.__se-node").evaluate_all(
        "xs=>xs.some(x=>x.textContent.trim())")
    if recovered:
        work.preserve()
    return recovered


def verify_saved_in_fresh_tab(tabs, context, draft_id, job, prepared, fields):
    for attempt in range(2):
        verification = tabs.enter_context(NaverWorkTab(context))
        try:
            if open_editor(verification):
                if attempt == 0:
                    continue
                raise Halt("복구한 글을 보존했지만 저장 확인 탭을 확보하지 못했어요.")
            verify_remote_draft(verification.page, draft_id, job["title"], prepared,
                                job["attachments"], job.get("sticker"), job.get("tags"), fields)
            return
        except PlaywrightTimeout:
            if attempt:
                raise


def resume_verification(page, rows, db, digest, request_hash, past, job):
    _, draft_id, saved_hash, fields = past
    if saved_hash != request_hash:
        raise Halt("이전 저장 요청과 원고가 달라 기존 임시글을 보존했어요.")
    candidates = [str(row["logNo"]) for row in rows if normalized(row["title"]) == job["title"]]
    if len(candidates) != 1 or (draft_id and candidates[0] != draft_id):
        raise Halt("이전 저장의 원격 대상이 하나로 확인되지 않아 중복 저장을 막았어요.")
    if fields is None and (job.get("category") or job.get("topic")):
        raise Halt(f"기존 임시저장 번호 {candidates[0]}의 분류 검증 기록이 없어 임시글을 보존했어요.")
    draft_id = candidates[0]
    prepared = prepare_markup(page, job)
    verify_remote_draft(page, draft_id, job["title"], prepared, job["attachments"],
                        job.get("sticker"), job.get("tags"), json.loads(fields or "{}"))
    db.execute("update saves set status='saved',id=? where digest=?", (draft_id, digest))
    db.commit()
    return {"status": "saved", "id": draft_id}


def wait_for_photo(page, index):
    component = page.locator(".se-component.se-image").nth(index)
    component.wait_for(state="attached", timeout=14000)
    component.evaluate("x=>x.scrollIntoView({block:'center'})")
    page.wait_for_function("""index=>{
        const x=document.querySelectorAll('.se-component.se-image')[index]?.querySelector('img.se-image-resource');
        return x?.complete && x.naturalWidth>0;
    }""", arg=index, timeout=10000, polling=125)


def save(job, db, digest, request_hash):
    try:
        port = int((PROFILE / "DevToolsActivePort").read_text().splitlines()[0])
    except (OSError, ValueError, IndexError):
        raise Halt("로그인된 네이버 브라우저 연결 정보를 찾지 못했어요.") from None
    with sync_playwright() as driver:
        browser = driver.chromium.connect_over_cdp(f"http://127.0.0.1:{port}", timeout=8500)
        context = browser.contexts[0]
        with ExitStack() as tabs:
            work = tabs.enter_context(NaverWorkTab(context))
            if open_editor(work):
                work = tabs.enter_context(NaverWorkTab(context))
                if open_editor(work):
                    raise Halt("복구된 글을 보존했지만 새 편집기를 확보하지 못했어요.")
            page = work.page
            rows = open_draft_list(page)
            past = db.execute("select status,id,request_hash,fields from saves where digest=?", (digest,)).fetchone()
            if past and past[0] == "uncertain":
                return resume_verification(page, rows, db, digest, request_hash, past, job)
            if any(normalized(x["title"]) == job["title"] for x in rows):
                if (past and past[2] == request_hash and
                        any(str(x["logNo"]) == past[1] and normalized(x["title"]) == job["title"] for x in rows)):
                    return {"status": "saved", "id": past[1]}
                raise Halt("네이버 목록에 같은 제목이 있어 새 임시글을 만들지 않았어요.")
            if past:
                raise Halt("같은 제목을 이전에 저장한 기록이 있어 다시 만들지 않았어요.")

            prepared = prepare_markup(page, job)
            attachments = job["attachments"]
            if prepared["photos"] != len(attachments) or not prepared["rows"]:
                raise Halt("본문이나 사진 위치를 확인하지 못했어요.")
            validate_manuscript(prepared["rows"], job.get("detailed", False))
            positions = photo_positions(prepared["rows"], attachments)
            rendered_rows = visible_rows(prepared, attachments)
            expected = [x["text"] for x in rendered_rows]
            markup = render_markup(rendered_rows, leading_photo=prepared["rows"][0] is not rendered_rows[0])
            work.preserve()
            page.bring_to_front()
            ui = EditorInput(page)
            ui.click(page.locator(TITLE).first)
            ui.paste(job["title"])
            ui.click(page.locator(BODY).first)
            ui.paste(markup, "text/html")
            assert editor_text(page, BODY) == expected
            ui.click(page.locator(BODY+" span.__se-node").filter(has_text=re.compile(r"\S")).first, True)
            ui.key("ArrowLeft", 37, True)
            ui.key("a", 65, True)
            page.locator('button[data-name="align-drop-down-with-justify"]:not([data-value])').dispatch_event("click")
            page.locator('button[data-name="align-drop-down-with-justify"][data-value="left"]').dispatch_event("click")
            ui.key("ArrowRight", 39)
            ui.key("Escape", 27)

            for index, (asset, anchor) in enumerate(positions):
                ui.before(anchor)
                with page.expect_file_chooser(timeout=8500) as chooser:
                    page.locator('button[data-name="image"][data-group="documentToolbar"]').dispatch_event("click")
                chooser.value.set_files({"name": asset["name"], "mimeType": asset["mime"], "buffer": asset["bytes"]})
                wait_for_photo(page, index)
                if editor_text(page, BODY) != expected:
                    raise Halt("사진을 넣은 뒤 본문 순서가 달라 편집 상태를 보존했어요.")

            sticker_heading = None
            if job.get("sticker"):
                sticker_heading = insert_closing_sticker(page, ui, rendered_rows, job["sticker"])
            fields = configure_metadata(page, ui, job,
                                        page.locator(BODY+" span.__se-node").filter(has_text=re.compile(r"\S")).first)
            if sticker_heading:
                verify_editor_sticker(page, ui, sticker_heading)
            assert editor_text(page, TITLE) == [job["title"]] and editor_text(page, BODY) == expected
            assert page.locator(BODY).evaluate_all("xs=>xs.filter(x=>x.innerText.trim()).every(x=>getComputedStyle(x).textAlign==='left')")
            actual = page.locator(".se-component.se-text .se-link[data-href]").evaluate_all(
                "xs=>xs.map(x=>[x.textContent,x.dataset.href])")
            if actual != prepared["links"]:
                raise Halt("편집기의 링크 표시 문구 또는 연결 주소가 원고와 달라요.")
            verify_source_paragraphs(editor_source_paragraphs(page), prepared["rows"])
            if page.locator('[role="dialog"]:visible,.se-popup-dim:visible').count():
                raise Halt("편집기에 열린 확인 창 때문에 저장을 진행할 수 없어요.")
            db.execute(
                "insert into saves(digest,status,id,request_hash,fields) values(?, 'uncertain', null, ?, ?)",
                (digest, request_hash, json.dumps(fields)),
            )
            db.commit()
            try:
                with page.expect_response(lambda r: urlsplit(r.url).path == "/RabbitTempPostWrite.naver", timeout=16000) as saved:
                    page.locator('button[data-click-area="tpb.save"]').dispatch_event("click")
                response = saved.value
            except PlaywrightTimeout:
                verification = tabs.enter_context(NaverWorkTab(context))
                if open_editor(verification):
                    verification = tabs.enter_context(NaverWorkTab(context))
                    if open_editor(verification):
                        raise Halt("저장 응답은 받지 못했고 복구된 글을 보존했어요. 임시글을 다시 만들지 않았어요.")
                read_page = verification.page
                result = resume_verification(read_page, open_draft_list(read_page), db, digest, request_hash,
                                             ("uncertain", None, request_hash, json.dumps(fields)), job)
                work.saved()
                return result
            data = response.json()
            draft_id = str(data.get("result", {}).get("logNo", ""))
            if not (response.ok and data.get("isSuccess") and draft_id.isdigit()):
                raise Halt("네이버에서 임시저장 성공을 확인하지 못했어요.")
            db.execute("update saves set id=? where digest=?", (draft_id, digest))
            db.commit()
            try:
                params = parse_qs(response.request.post_data)
                model = json.loads(params["documentModel"][0])
                verify_document(model, prepared, attachments)
                verify_sticker(model, job.get("sticker"))
                metadata = json.loads(params["populationParams"][0])["populationMeta"]
                verify_tags(metadata, job.get("tags"))
                verify_classification(metadata, fields)
                verify_saved_in_fresh_tab(tabs, context, draft_id, job, prepared, fields)
            except Halt as error:
                raise Halt(f"임시저장 응답을 받았지만 검수가 끝나지 않았어요. 번호 {draft_id} · {error}") from error
            except Exception as error:
                raise Halt(f"임시저장 응답을 받았지만 저장본을 검증하지 못했어요. 번호 {draft_id}") from error
            db.execute("update saves set status='saved',id=? where digest=?", (draft_id, digest))
            db.commit()
            work.saved()
            return {"status": "saved", "id": draft_id}


def validate_photo_requirements(photos, requirements):
    if not isinstance(requirements, dict) or any(
        kind not in PHOTO_KINDS or type(count) is not int or not 1 <= count <= MAX_PHOTOS
        for kind, count in requirements.items()
    ):
        raise Halt("사진 종류와 종류별 최소 장수를 확인해 주세요.")
    for kind, count in requirements.items():
        if sum(photo.get("kind") == kind for photo in photos) < count:
            raise Halt(f"요청한 사진 종류 {kind}를 {count}장 확보하지 못했어요.")


def photo_kind(item, raw):
    kind = item.get("kind")
    if not kind and not item.get("expected_kind"):
        return None
    if not isinstance(kind, str) or kind not in PHOTO_KINDS or (item.get("expected_kind") and item["expected_kind"] != kind):
        raise Halt("확인한 사진 종류가 요청과 달라요.")
    source = urlsplit(item.get("source_url") or "")
    evidence = item.get("evidence")
    if (source.scheme not in ("http", "https") or not source.hostname
            or not isinstance(evidence, str) or not evidence.strip()
            or item.get("sha256") != hashlib.sha256(raw).hexdigest()):
        raise Halt("사진의 원본 링크, 확인한 장면, 확인한 파일의 SHA-256이 필요해요.")
    return kind


def read_attachments(job):
    if job.get("photo"):
        if job.get("photos"):
            raise Halt("기존 단일 사진과 여러 사진 입력은 함께 사용할 수 없어요.")
        photos = [{"name": "telegram-photo.jpg", "base64": job["photo"], "caption": job.get("caption", "")}]
    else:
        photos = job.get("photos", [])
    if not isinstance(photos, list) or len(photos) > MAX_PHOTOS:
        raise Halt(f"사진은 최대 {MAX_PHOTOS}장까지 첨부할 수 있어요.")
    attachments = []
    for index, item in enumerate(photos, 1):
        name = item["name"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)", name, re.I):
            raise Halt("사진 이름에는 영문·숫자·밑줄·하이픈과 JPG 또는 PNG 확장자를 사용해 주세요.")
        raw = base64.b64decode(item["base64"], validate=True)
        png = name.lower().endswith(".png")
        magic = bytes.fromhex("89504e470d0a1a0a" if png else "ffd8ff")
        if len(raw) > 10_000_000 or not raw.startswith(magic):
            raise Halt("사진은 장당 10MB 이하의 정상 JPG 또는 PNG여야 해요.")
        hide_caption = bool(item.get("hide_caption", False))
        attachments.append({"name": name, "kind": photo_kind(item, raw), "mime": "image/png" if png else "image/jpeg",
                            "bytes": raw, "hide_caption": hide_caption,
                            "caption": f"NAVERPHOTO{index:02}" if hide_caption else item.get("caption", "")})
    if len({x["name"] for x in attachments}) != len(attachments):
        raise Halt("사진 파일 이름을 서로 다르게 지정해 주세요.")
    validate_photo_requirements(attachments, job.get("photo_requirements", {}))
    return attachments


def main():
    raw = sys.stdin.buffer.read(MAX_INPUT+1)
    if len(raw) > MAX_INPUT:
        raise Halt("원고와 사진의 용량이 너무 커요.")
    return save_job(json.loads(raw))


def save_job(job):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", BLOG_ID):
        raise Halt("NAVER_BLOG_ID에 네이버 블로그 ID를 설정해 주세요.")
    job = dict(job)
    job["title"] = normalized(job["title"])
    if not job["title"]:
        raise Halt("제목을 입력해 주세요.")
    revision = "draft_id" in job
    if revision:
        from draft_revision import prepare_revision, revise
        edits = prepare_revision(job)
    request_hash = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()
    if not revision:
        job["attachments"] = read_attachments(job)
    WORKSPACE.mkdir(mode=0o700, parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{BLOG_ID}:{job['title']}".encode()).hexdigest()
    with (WORKSPACE/"writer.lock").open("a") as lock, closing(sqlite3.connect(WORKSPACE/"jobs.sqlite")) as db:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Halt("이미 Playwright 임시저장 작업이 실행 중이에요.") from None
        (WORKSPACE/"jobs.sqlite").chmod(0o600)
        db.execute("create table if not exists saves(digest text primary key,status text not null,id text,request_hash text)")
        columns = {row[1] for row in db.execute("pragma table_info(saves)")}
        if "request_hash" not in columns:
            db.execute("alter table saves add column request_hash text")
        if "fields" not in columns:
            db.execute("alter table saves add column fields text")
        db.commit()
        if revision:
            return revise(job, edits, db, request_hash)
        return save(job, db, digest, request_hash)


if __name__ == "__main__":
    try:
        result = main()
    except Halt as error:
        result = {"status": "blocked", "message": str(error)}
    except Exception as error:
        result = {"status": "unverified", "message":
                  f"네이버 임시저장을 확인하지 못했어요 ({type(error).__name__}). 열려 있는 편집기나 임시저장 목록부터 확인해 주세요."}
    print(json.dumps(result, ensure_ascii=False))
