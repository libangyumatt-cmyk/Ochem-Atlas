"""Exercise the real Atlas entry, nested comparison, mobile and offline deep links."""
from http.server import ThreadingHTTPServer
from threading import Thread
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import runpy
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
HELPER = runpy.run_path(str(ROOT/"verify-flow-browser.py"))
SIDES = ("minus","center","plus")


def check(browser,url,dist,out,width,standalone=False):
    mobile = width<=800
    full = width in (390,1440)
    folder = (ROOT/"dist" if standalone else dist)/"fluoride-endpoints"
    dataset = json.loads((folder/"summary.json").read_text())
    p = browser.new_page(viewport=dict(width=width,height=844 if mobile else 1100),
                         has_touch=mobile,is_mobile=mobile,reduced_motion="reduce")
    p.set_default_timeout(35000)
    errors,requests = [],[]
    p.on("pageerror",lambda e:errors.append(e.stack))
    p.on("console",lambda c:errors.append(c.text) if c.type=="error" else None)
    p.on("request",lambda r:requests.append(r.url))
    p.on("response",lambda r:errors.append(str(r.status)+" "+r.url) if r.status>=400 else None)
    loc = p.locator
    panel = loc("#rhf-endpoints")
    def act(sel):
        el = loc(sel)
        if mobile:el.tap()
        else:el.click()
    def fit():
        errors = p.evaluate("""() => Array.from(document.querySelectorAll(
          'html,#rhf-endpoints,#ep-view,.ep-pairs,.ep-group,.ep-tools,.ep-checks article,.ep-cards article,.ep-meter,.ep-switch,.ep-switch button,.ep-download'
        )).filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>[e.className,e.scrollWidth,e.clientWidth])""")
        assert not errors, (width,errors)
        assert not any(v in panel.inner_text() for v in ("undefined","NaN","Infinity"))
    def shot(title):
        if out and full:
            tag = "touch" if mobile else "desktop"
            panel.screenshot(path=out/f"{tag}-{title}.png",animations="disabled")
    def loaded():
        p.wait_for_function("""()=>document.querySelector('#rhf-endpoints').open &&
            document.querySelectorAll('.ep-picture svg').length===3""")
        assert "RHF/6-31+G(d,p)" in loc(".ep-top").inner_text()
        assert "No IRC" in loc(".ep-boundary").inner_text()
        assert loc(".ep-cards article:visible").count()==(1 if width<=760 else 3)
        assert loc(".ep-switch").is_visible()==(width<=760)
        fit()
    insights = {}
    def verify(k,pair):
        route = dataset["cases"][k]
        status = loc("#ep-status").inner_text()
        changes = " / ".join(f"{route[s]['pairs'][pair][1]:.3f}" for s in SIDES)
        prefix = f"{pair} · Wiberg indices (−, saddle, +) {changes}. "
        assert status.startswith(prefix)
        insights[(k,pair)] = status[len(prefix):]
        assert ("restart" in loc('[data-ep-show="plus"]').text_content())==("secondary" in route["plus"])
        assert loc("#ep-view > .ep-restart").is_visible()==("secondary" in route["plus"])
        if "secondary" in route["plus"]:
            restart = route["plus"]["secondary"]
            assert "another saddle" in loc("#ep-view > .ep-restart").inner_text()
            assert f"{abs(restart['firstLowest']):.1f}i" in loc("#ep-view > .ep-restart").inner_text()
        assert loc("[data-ep-channel][aria-pressed=true]").get_attribute("data-ep-channel")==k
        assert loc("[data-ep-pair][aria-pressed=true]").get_attribute("data-ep-pair")==pair
        shown = p.eval_on_selector_all(".ep-cards article","""cards=>cards.map(c=>({
          key:c.dataset.epState,
          distance:c.querySelector('.ep-distance').textContent,
          wbi:c.querySelector('.ep-index').textContent,
          formula:c.querySelector('.ep-formula').textContent,
          frequency:c.querySelector('.ep-frequency').textContent,
          label:c.querySelector('svg').getAttribute('aria-label'),
          selected:Array.from(c.querySelectorAll('.ep-mark'),a=>+a.dataset.epAtom),
          count:c.querySelectorAll('[data-ep-atom]').length,
          fixed:c.querySelectorAll('.ep-link').length,
          contacts:c.querySelectorAll('.ep-partial').length
        }))""")
        assert len(shown)==3
        for item,state in zip(shown,SIDES):
            rec = route[state]
            r,w = rec["pairs"][pair]
            assert item["key"]==state and item["count"]==9
            assert item["distance"]==f"{r:.3f} Å" and item["wbi"]==f"{w:.3f}"
            assert pair in item["label"] and f"{r:.3f}" in item["label"]
            assert ("restart" in item["label"])==("secondary" in rec)
            assert sorted(item["selected"])==sorted(dataset["pairs"][pair])
            suffix = "i" if state=="center" else ""
            assert item["frequency"]==f"{abs(rec['lowest']):.1f}{suffix} cm⁻¹"
            if state!="center":
                assert item["fixed"]==sum(edge[2] for edge in rec["graph"]) and not item["contacts"]
            else:
                assert item["contacts"]==(3 if k=="anti" else 2)
            if state=="plus":
                assert ("HF" if k=="anti" else "CH₃CH₂F") in item["formula"]
        fit()
    if standalone:
        p.context.set_offline(True)
        p.goto(url,wait_until="load")
        assert loc("h1").inner_text()=="Where does fluoride attack?"
        assert loc("h1").evaluate("e=>e.getBoundingClientRect().top>=0")
    else:
        p.goto(url,wait_until="domcontentloaded")
        assert loc("#reaction-total").text_content()=="120" and loc("#event-total").text_content()=="377"
        act("a.flow-shortcut")
        assert p.url.endswith("#electron-flow")
        act("#flow-compare [data-preset='0']")
        assert loc("#flow-compare [data-model='0']").input_value()=="e2:0"
        act("#flow-compare [data-reader='0']")
        loc("#reaction-dialog").wait_for(state="visible")
        act("[data-tab=data]")
        act("#panel-data .fr-entry")
        p.wait_for_function("()=>location.hash==='#model-response' && document.querySelector('#model-response').open")
        assert not loc("#reaction-dialog").is_visible()
        assert not loc(".ep-cards").count() and not panel.get_attribute("open")
        assert "no IRC or barrier" in loc(".fr-reading").inner_text()
        act("[data-level=dense]")
        act("[data-fr-step='4']")
        old_status = loc("#fr-status").text_content()
        assert "B3LYP" in old_status
        if width in (320,768):
            loc("#rhf-endpoints > summary").press("Enter")
        else:
            act("a.ep-shortcut")
            p.wait_for_function("()=>location.hash==='#rhf-endpoints'")
    loaded()
    assert not [s for s in requests if s.endswith(".zip")]
    verify("anti","H–F")
    shot("anti")
    for k,focus in (("anti","H–F"),("back","F–Cα")):
        act(f"[data-ep-channel={k}]")
        if k=="back":
            verify(k,focus)
        for pair in dataset["pairs"]:
            act(f"[data-ep-pair='{pair}']")
            verify(k,pair)
        act(f"[data-ep-pair='{focus}']")
        if width<=760:
            for state in SIDES:
                act(f"[data-ep-show={state}]")
                assert loc(f"[data-ep-state={state}]").is_visible()
                assert loc(f"[data-ep-show={state}]").get_attribute("aria-pressed")=="true"
                fit()
        if k=="back":shot("back")
        before = loc('.ep-selected .ep-picture').inner_html()
        loc("#ep-tilt").press("ArrowRight")
        assert before!=loc('.ep-selected .ep-picture').inner_html()
        assert loc('#ep-angle').inner_text()==loc('#ep-tilt').input_value()+'°'
        verify(k,focus)
        loc("#ep-tilt").press("ArrowLeft")
        act(".ep-audit summary")
        assert loc(".ep-checks").is_visible()
        assert dataset["downloads"]["endpoints.zip"]["sha256"] in loc(".ep-sha").text_content()
        loc(".ep-overlay svg").wait_for(state="visible")
        for kind in ("proper","mirrored","entrance"):
            act(f"[data-ep-fit={kind}]")
            pose = dataset["entrance"]["fit"] if kind=="entrance" else dataset["cases"]["anti"]["plus"]["secondary"]["fits"][kind]
            observed = loc(".ep-residual").inner_text().split()[2].replace("−","-")
            assert abs(float(observed)-pose["rmsAngstrom"])<max(5.01e-5 if pose["rmsAngstrom"]>=.001 else 0,pose["rmsAngstrom"]*.005)
            assert loc(".ep-overlay circle").count()==18
            assert loc("[data-ep-fit][aria-pressed=true]").get_attribute("data-ep-fit")==kind
            rings = p.eval_on_selector_all(".ep-fit-second circle","nodes=>nodes.map(c=>c.querySelector('title').textContent)")
            assert [int(item.split()[-1]) for item in rings]==pose["order"]
            fit()
            if out and width==1440 and k=="anti":
                loc(".ep-fit").screenshot(path=out/f"fit-{kind}.png",animations="disabled")
        assert "Löwdin" in loc(".ep-checks").inner_text()
        assert loc(".ep-checks .ep-restart").count()==sum(len(r["direct"]["residualWarnings"]) for r in dataset["cases"][k].values())
        for n,s in enumerate(SIDES):
            rec = dataset["cases"][k][s]
            check = loc(".ep-checks article").nth(n).inner_text().replace("−","-")
            assert f"{rec['energy']:.9f}" in check
            if s!="center":
                assert f"{rec['accepted']} downhill" in check and f"{rec['optTrials']} optimizer" in check
        assert loc(".ep-inversion").is_visible()==(k=="back")
        fit()
        if k=="back" and width==1440:shot("checks")
        act(".ep-audit summary")
    assert len(set(insights.values()))==10 and all(insights.values())
    if not standalone:
        assert loc("#fr-status").text_content()==old_status
        assert loc("[data-level=dense]").get_attribute("aria-pressed")=="true"
        assert loc("[data-fr-step='4']").get_attribute("aria-pressed")=="true"
    if full:
        assert loc(".ep-download a").count()==5
        for name in (*dataset["downloads"],"summary.json"):
            with p.expect_download() as download:
                act(f".ep-download a[download='{name}']" if standalone else
                    f".ep-download a[href='fluoride-endpoints/{name}']")
            assert download.value.suggested_filename==name
            blob = download.value.path().read_bytes()
            assert sha256(blob).digest()==sha256((folder/name).read_bytes()).digest()
        loc("#rhf-endpoints > summary").press("Enter")
        assert loc(".ep-cards").is_hidden()
        loc("#rhf-endpoints > summary").press("Space")
        assert loc(".ep-cards").is_visible()
        if standalone:p.goto(url+"#rhf-endpoints",wait_until="load")
        p.reload(wait_until="load")
        loaded()
        p.wait_for_function("()=>Math.abs(document.getElementById('rhf-endpoints').getBoundingClientRect().top)<190")
        assert loc("#rhf-endpoints > summary").evaluate("e=>e.getBoundingClientRect().top>=-2")
        verify("anti","H–F")
    if standalone:
        assert all(item.split('#')[0]==url or item.startswith(('data:','blob:')) for item in requests), requests
    else:
        assert all(item.startswith(url) or item.startswith('data:') for item in requests), [s for s in requests if not s.startswith(url)]
    assert not errors,errors
    print(f"PASS {width}px · touch={mobile} · offline={standalone} · 2 channels, 5 pairs, 6 structures, 10 comparisons · controls, checks, fit · downloads={full}",flush=True)
    p.close()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--chromium",default=os.environ.get("CHROMIUM_PATH"))
    cli.add_argument("--dist",type=Path,default=ROOT/"dist")
    cli.add_argument("--screenshots",type=Path)
    cli.add_argument("--widths",nargs="+",type=int,default=[1440,390,320,768])
    cli.add_argument("--standalone",action="store_true",help="Check an extracted, separate file-only preview.")
    cfg = cli.parse_args()
    dist = cfg.dist.resolve()
    if cfg.screenshots:cfg.screenshots.mkdir(parents=True,exist_ok=True)
    if cfg.standalone:
        server = None
        url = (dist/"index.html").as_uri()
    else:
        assert (dist/"vendor/three.core.js").exists()
        server = ThreadingHTTPServer(("127.0.0.1",0),HELPER["handler"](dist))
        Thread(target=server.serve_forever,daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}"+HELPER["BASE"]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=cfg.chromium,args=["--enable-unsafe-swiftshader"])
            print("Chromium",browser.version,flush=True)
            for width in cfg.widths:
                check(browser,url,dist,cfg.screenshots,width,cfg.standalone)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()


if __name__=="__main__":main()
