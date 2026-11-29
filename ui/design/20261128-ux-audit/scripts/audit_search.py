"""Read-only product UX observations; browser state stays in an isolated context."""
import hashlib
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "ui/previews/ux-audit-20261128/search"
URL = "http://127.0.0.1:8792/app"


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    observations, errors = {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-proxy-server"])
        context = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(7000)

        def ready():
            page.evaluate("document.fonts.ready")
            page.wait_for_function("() => !document.querySelector('.planet-loader,.app[inert]')")
            page.locator("main").evaluate("el => Promise.race([Promise.all([...el.querySelectorAll('img')].filter(i=>i.complete&&i.getBoundingClientRect().top<innerHeight).map(i=>i.decode().catch(()=>{}))),new Promise(r=>setTimeout(r,1200))])")
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

        def screenshot(name):
            ready()
            page.screenshot(path=OUT / (name + ".png"), animations="disabled")
            print("Captured " + name, flush=True)

        def act(action, ident=None):
            selector = f'button[data-act="{action}"]'
            if ident is not None:
                selector += f'[data-id="{ident}"]'
            page.locator(selector + ":visible").first.click()

        def state():
            return page.evaluate("""() => {
              const box=e=>{if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom}};
              const root=document.querySelector('#jz-pocket-062'), main=root.querySelector('main'), input=main.querySelector('[name=q]');
              return {page:root.dataset.page,url:location.href,historyLength:history.length,
                title:main.querySelector('h1')?.textContent,input:input?.value,active:document.activeElement?.outerHTML.slice(0,400),
                main:box(main),scrollTop:main.scrollTop,head:box(main.querySelector('.pr-query-head')),form:box(input?.form),
                facets:box(main.querySelector('.pr-facets')),results:box(main.querySelector('.search-results')),
                resultsCount:main.querySelectorAll('.pr-match').length,
                resultTitles:[...main.querySelectorAll('.pr-match .name')].map(e=>e.textContent),
                sortButtons:[...main.querySelectorAll('[data-act=rank],[data-act=period]')].map(e=>e.textContent),
                cards:[...main.querySelectorAll('.pr-match')].map(box)};
            }""")

        page.goto(URL)
        ready()
        observations["home"] = state()
        act("tab", "1")
        ready()
        observations["directory"] = state()
        screenshot("01-directory")
        act("global-search")
        ready()
        observations["search_entry"] = state()
        screenshot("02-search-entry")
        field = page.locator('form[data-form="search"] [name=q]')
        field.fill("校园")
        field.press("Enter")
        ready()
        observations["search_submitted_keyboard"] = state()
        screenshot("03-search-results")
        # A pending edit should be visibly distinct from the already submitted query.
        field.fill("唐栗")
        observations["draft_changed_without_submit"] = state()
        screenshot("04-pending-edit-old-results")
        page.locator('form[data-form="search"] [type=submit]').click()
        ready()
        observations["search_submitted_button"] = state()
        screenshot("05-author-query-results")
        first = page.locator(".pr-match").first
        if first.count():
            first.click()
            ready()
            observations["detail_from_results"] = state()
            screenshot("06-work-detail")
            act("back")
            ready()
            observations["detail_back_to_results"] = state()
        act("back")
        ready()
        observations["back_from_results"] = state()
        act("global-search")
        ready()
        observations["search_reopened"] = state()
        field.fill("校园")
        field.press("Enter")
        ready()
        page.locator("main").evaluate("el=>el.scrollTop=el.scrollHeight")
        observations["results_scrolled_to_bottom"] = state()
        screenshot("07-results-bottom")
        page.locator("main").evaluate("el=>el.scrollTop=0")
        field.fill("无此作品98765")
        field.press("Enter")
        ready()
        observations["empty_results"] = state()
        screenshot("08-empty-results")
        act("reset-search")
        ready()
        observations["reset_empty_results"] = state()
        for width, height in [(320,568),(473,685)]:
            page.set_viewport_size({"width":width,"height":height})
            field.fill("校园")
            field.press("Enter")
            ready()
            observations[f"results_{width}"] = state()
            screenshot(f"09-results-{width}")
        observations["page_errors"] = errors
        browser.close()

    # Verify artifact snapshots, not a product build or source write.
    observations["source_files"] = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in ("ui/src/search.js","ui/src/planet-reading.js","ui/src/views.js")
    }
    (OUT / "observations.json").write_text(json.dumps(observations,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({key:value for key,value in observations.items() if key not in ("source_files",)},ensure_ascii=True,indent=2))


if __name__ == "__main__":
    run()
