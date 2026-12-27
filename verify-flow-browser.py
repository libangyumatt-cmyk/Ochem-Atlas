"""Run desktop and touch paths on a local GitHub Pages style subpath.
Requires Python Playwright and Chromium. No deployment or remote browser is used.
"""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit, unquote
import argparse
import json
import os

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT/"dist"
BASE = "/Ochem-Atlas/"


def handler(folder):
    class Preview(SimpleHTTPRequestHandler):
        def translate_path(self,path):
            path=unquote(urlsplit(path).path)
            target=(folder/path.removeprefix(BASE)).resolve()
            if not path.startswith(BASE) or not target.is_relative_to(folder):
                return str(folder/".no-route")
            return str(target)
        def log_message(self,*args):
            pass
    return Preview


def run(browser,url,out,width,full=True):
    mobile=width<800
    page=browser.new_page(viewport={"width":width,"height":844 if mobile else 1080},
                          has_touch=mobile,is_mobile=mobile,reduced_motion="reduce")
    page.set_default_timeout(60000)
    errors=[]
    page.on("pageerror",lambda e:errors.append(e.stack))
    page.on("response",lambda r:errors.append(f"{r.status} {r.url}") if r.status>=400 else None)
    page.on("console",lambda c:errors.append(c.text) if c.type=="error" else None)
    prefix="mobile" if width==390 else ("desktop" if not mobile else str(width))
    loc=page.locator

    def act(selector):
        target=loc(selector)
        target.tap() if mobile else target.click()

    def shot(name,selector=None):
        if out:
            if selector:
                loc(selector).screenshot(path=out/f"{prefix}-{name}.png")
            else:
                page.screenshot(path=out/f"{prefix}-{name}.png")

    def fit(selector="html"):
        seen=loc(selector).evaluate("(e)=>[e.scrollWidth,e.clientWidth]")
        assert seen[0]<=seen[1]+1,(width,selector,seen)

    def status(event):
        page.wait_for_function("""k => document.querySelector('#rr-event').value===k &&
          document.querySelector('#rr-status').innerText.startsWith('CALCULATED DISCRETE')""",arg=event)
        assert loc("#rr-geometry option").count()>1
        assert loc("#rr-calculated").is_visible()

    page.goto(url+"?v=0.5.0",wait_until="domcontentloaded")
    assert loc(".card-title").count()==120
    assert loc("#event-total").text_content()=="377"
    assert loc("#rr-event option").count()==377
    assert loc(".flow-marker").count()==70
    fit()
    if full:
        status("sn2:0")
        shot("home")
    act("a.flow-shortcut")
    assert page.url.endswith("#electron-flow")
    fit("#flow-compare")
    left,right=loc("[data-model='0']"),loc("[data-model='1']")
    assert left.input_value()=="e2:0" and right.input_value()=="diels-alder:0"
    assert loc(".flow-axis.differs b").text_content()=="O"
    assert loc("#flow-compare .flow-curve").count()==6
    default_note=loc(".flow-note").inner_text()
    act("[data-flow-axis='1']")
    text=loc(".flow-note").inner_text()
    assert "O1 · Donor–acceptor" in text and "O3 · Concerted cyclic interaction" in text
    assert loc("[data-flow-axis='1']").get_attribute("aria-pressed")=="true"
    if full:shot("orbital-comparison","#flow-compare")
    act("[data-flow-axis='0']")
    assert "Both · S1" in loc(".flow-note").inner_text()
    loc("[data-flow-axis='0']").press("Enter")
    assert loc(".flow-note").inner_text()==default_note
    fit("#flow-compare")
    if full:
        shot("comparison","#electron-flow")
        act("#flow-compare [data-action=map]")
        assert not loc("#flow-compare .flow-maps").first.is_visible()
        act("#flow-compare [data-action=map]")
        act("#flow-compare button[data-phase=before]")
        assert not loc("#flow-compare .flow-guide").first.is_visible()
        act("#flow-compare [data-action=play]")
        page.wait_for_function("()=>document.querySelectorAll('#flow-compare .flow-view[data-phase=after]').length===2")
        assert loc("#flow-compare .flow-curve").count()==0
        act("#flow-compare [data-preset='1']")
        assert (left.input_value(),right.input_value())==("sn2:0","carbonyl-add:0")
        shot("sn2-carbonyl","#flow-compare")
        act("#flow-compare [data-preset='4']")
        assert loc("#flow-compare [data-electrons='1']").count()==6
        shot("fishhooks","#flow-compare")
        act("#flow-compare [data-preset='6']")
        assert (left.input_value(),right.input_value())==("imine-formation:5","enamine-formation:5")
        assert loc("#flow-compare .flow-curve").count()==5
        shot("imine-enamine","#flow-compare")
        act("#flow-compare [data-preset='5']")
        assert left.input_value()=="amine-electron-transfer:0"
        assert loc(".flow-uncoded").count()==1
        assert loc(".flow-pane").first.locator(".flow-curve").count()==1
        shot("electron-transfer","#flow-compare")
        act("[data-flow-axis='2']")
        assert "First · Unassigned" in loc(".flow-note").inner_text()
        act("[data-flow-axis='2']")
        act("#flow-compare [data-reader='0']")
        assert "N2 lone pair" in loc(".flow-traces").inner_text()
        act("#flow-reader [data-action=practice]")
        act(".flow-options button:has-text('O6 (atom)')")
        act("#flow-reader button[data-phase=after]")
        act(".flow-ledger summary")
        assert "N2 charge" in loc(".flow-ledger").inner_text()
        assert "O6 charge" in loc(".flow-ledger").inner_text()
        fit("#reaction-dialog")
        act("#close-dialog")
        for slug,step,filename in (("fischer-esterification",2,"fischer-esterification-step-3.svg"),("imine-formation",4,"imine-formation-step-5.svg")):
            left.select_option(f"{slug}:{step}")
            act("#flow-compare [data-reader='0']")
            assert loc(".step-button.active").get_attribute("data-step")==str(step)
            assert loc("#flow-reader .flow-curve").count()>=1
            picture=loc(".flow-original .event-focus img")
            assert picture.is_hidden()
            act(".flow-original summary")
            picture.scroll_into_view_if_needed()
            page.wait_for_function("()=>document.querySelector('.flow-original img').naturalWidth>0")
            assert picture.get_attribute("src")=="mechanisms/"+filename
            assert loc(".flow-original a").get_attribute("href")==picture.get_attribute("src")
            fit("#reaction-dialog")
            if step==2:shot("original-diagram",".flow-original")
            act(".flow-original summary")
            assert picture.is_hidden()
            act("#close-dialog")
        left.select_option("nitrile-hydration:0")
        assert loc(".flow-uncoded").count()==1
        right.select_option("thiol-ene:1")
        act("#flow-compare [data-reader='1']")
        assert page.url.endswith("#reaction/thiol-ene?step=2")
        fit("#reaction-dialog")
        act("#close-dialog")
    act("#flow-browse")
    assert loc(".card-title").count()==70 and loc("#flow-filter").is_checked()
    loc("#search").fill("Henry reaction")
    act(".card-title[data-open=henry]")
    act("#step-next")
    assert page.url.endswith("#reaction/henry?step=2")
    assert loc(".step-button.active").get_attribute("data-step")=="1"
    fit("#reaction-dialog")
    fit("#flow-reader")
    act("#flow-reader [data-action=practice]")
    assert "O4 lone pair" in loc(".flow-prompt").inner_text()
    assert loc("#flow-reader .flow-curve").first.is_hidden()
    if full: shot("practice")
    act(".flow-options button:has-text('O8 (atom)')")
    assert "Try again" in loc(".flow-feedback").inner_text()
    for answer in ("N3–O4 (bond)","C1–C7 (bond)","O8 (atom)"):
        act(f".flow-options button:has-text('{answer}')")
    assert "All arrows placed" in loc(".flow-key").inner_text()
    assert loc("#flow-reader .flow-curve").count()==3
    if full:
        act("#flow-reader [data-trace='1']")
        assert loc("#flow-reader .flow-muted").count()==2
        loc("#flow-reader").evaluate("e=>e.scrollIntoView({block:'center'})")
        shot("henry")
        act("#flow-reader button[data-phase=after]")
        act(".flow-ledger summary")
        assert "C1–C7" in loc(".flow-ledger").inner_text()
        fit("#reaction-dialog")
        act("#save-reaction")
        page.reload(wait_until="domcontentloaded")
        assert loc("#dialog-title").inner_text().startswith("Henry")
        assert loc(".step-button.active").get_attribute("data-step")=="1"
        assert loc("#saved-count").text_content()=="1"
        act("[data-tab=sources]")
        assert "nitro" in loc("#panel-sources").inner_text().lower()
        act("[data-tab=mechanism]")
        act("#event-quantum-open")
        assert loc("#rr-event").input_value()=="henry:1"
        assert loc("#rr-unavailable").is_visible()
        assert loc("#rr-calculated").is_hidden()
        loc("#rr-event").select_option("carbonyl-add:0")
        status("carbonyl-add:0")
        loc("#rr-event").select_option("diels-alder:0")
        status("diels-alder:0")
        assert "IRC" in loc("#rr-quantum-wrap").text_content()
        loc("#rr-field").select_option("difference")
        page.wait_for_function("()=>document.querySelector('#rr-legend').textContent.includes('GEOMETRY DIFFERENCE')")
        status("diels-alder:0")
        act("#rr-open")
        # A fragment link schedules hashchange. The closed dialog still holds Henry's title.
        loc("#reaction-dialog[open]").wait_for(state="visible")
        assert page.url.endswith("#reaction/diels-alder?step=1")
        assert "Diels" in loc("#dialog-title").inner_text()
        page.keyboard.press("Escape")
        loc("#reaction-dialog").wait_for(state="hidden")
        act("#show-saved")
        assert loc(".card-title").count()==1
        act("[data-save=henry]")
        assert loc("#saved-count").inner_text()=="0"
        act("#reset")
        assert loc(".card-title").count()==120
    else:
        act("#close-dialog")
    fit()
    assert not errors,errors
    print(f"PASS {width}px · touch={mobile} · 120/377 · matched 70 · deep link and corrected Henry practice · full={full}",flush=True)
    page.close()


def walk_all(browser,url,folder):
    """Exercise each reader through its selector, including split-pair choices."""
    import re
    records=json.loads((folder/"electron-flow.json").read_text())
    page=browser.new_page(viewport={"width":1440,"height":1080},reduced_motion="reduce")
    page.set_default_timeout(15000)
    errors=[]
    page.on("pageerror",lambda e:errors.append(e.stack))
    page.on("response",lambda r:errors.append(str(r.status)+" "+r.url) if r.status>=400 else None)
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    page.goto(url+"?v=0.5.0#electron-flow",wait_until="domcontentloaded")
    loc=page.locator
    selector=loc("#flow-compare [data-model='0']")
    assert selector.locator("option").count()==len(records)
    count=splits=0
    for n,(key,e) in enumerate(records.items(),1):
        reaction,step=key.split(":")
        selector.select_option(key)
        loc("#flow-compare [data-reader='0']").click()
        assert page.url.endswith("#reaction/"+reaction+("?step="+str(int(step)+1) if int(step) else "")),key
        assert loc(".step-button.active").get_attribute("data-step")==step,key
        view=loc("#flow-reader")
        assert view.locator(".flow-curve").count()==len(e["arrows"]),key
        assert view.locator("[data-atom]").count()==len(e["atoms"]),key
        assert view.evaluate("e=>e.scrollWidth<=e.clientWidth+1"),key
        view.locator("[data-action=practice]").click()
        remaining=list(e["arrows"])
        def target(site):
            atoms=[re.match("[A-Z][a-z]?",e["atoms"][i-1]).group()+str(i) for i in site]
            return "–".join(atoms)+(" (atom)" if len(atoms)==1 else " (bond)")
        while remaining:
            choices=[t for t in remaining if t[0]==remaining[0][0]]
            if len(choices)>1:splits+=1
            correct=choices[-1]
            assert view.locator(".flow-view").get_attribute("data-phase")=="before",key
            assert view.locator("[data-action=play]").is_disabled(),key
            expected=target(correct[1])
            button=view.locator(".flow-options").get_by_role("button",name=expected,exact=True)
            assert button.count()==1,(key,expected)
            button.click()
            remaining.remove(correct)
            count+=1
        assert "All arrows placed" in view.locator(".flow-key").inner_text(),key
        view.locator("button[data-phase=after]").click()
        assert view.locator(".flow-view").get_attribute("data-phase")=="after",key
        assert view.locator(".flow-key").text_content().startswith(e["right"]),key
        assert view.locator(".flow-curve").count()==0,key
        bonds=view.locator("[data-bond]").evaluate_all("xs=>xs.map(x=>x.dataset.bond).sort()")
        assert bonds==sorted(str(i)+"-"+str(j) for i,j,k in e["end"]["bonds"]),key
        loc("#close-dialog").click()
        assert not errors,(key,errors)
        if n%10==0 or n==len(records):print(f"Checked {n} readers / {count} placements · {key}",flush=True)
    assert splits==11 and count==367
    print(f"PASS all {len(records)} readers · {count} choices · {splits} same-source splits in reverse order",flush=True)
    page.close()


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--all-events",action="store_true",help="Also operate every reader in desktop Chromium")
    cli.add_argument("--walk-only",action="store_true",help="Only operate every reader in desktop Chromium")
    cli.add_argument("--dist",type=Path,default=DEFAULT)
    cli.add_argument("--screenshots",type=Path)
    cli.add_argument("--widths",nargs="+",type=int,default=[1440,390,320,768])
    cli.add_argument("--chromium",default=os.environ.get("CHROMIUM_PATH"))
    args=cli.parse_args()
    folder=args.dist.resolve()
    if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True)
    assert (folder/"vendor/three.core.js").exists(),"Use the Pages build step to copy three.core.js first"
    server=ThreadingHTTPServer(("127.0.0.1",0),handler(folder))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=args.chromium,args=["--enable-unsafe-swiftshader"])
            print("Chromium",browser.version,flush=True)
            if args.all_events or args.walk_only:
                walk_all(browser,f"http://127.0.0.1:{server.server_port}"+BASE,folder)
            for width in ([] if args.walk_only else args.widths):
                run(browser,f"http://127.0.0.1:{server.server_port}"+BASE,args.screenshots,width,width in [1440,390])
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main()
