"""Operate the real Atlas entry point and local-only path downloads in Chromium."""
from pathlib import Path
from hashlib import sha256
from http.server import ThreadingHTTPServer
from threading import Thread
import argparse, os, runpy, json, math
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[3]
HELPER=runpy.run_path(str(ROOT/"verify-flow-browser.py"))
CHANNELS={"back":"sn2","anti":"e2","tilt":"secondary","methyl":"rotation"}
def exercise(browser,url,folder,cfg,width):
    mobile=width<=800
    full=width in (1440,390)
    data=json.loads((folder/"summary.json").read_bytes())
    done=data["kind"]=="accepted-frame-replay"
    assert done or cfg.prefix
    page=browser.new_page(viewport=dict(width=width,height=844 if mobile else 1100),has_touch=mobile,
                          is_mobile=mobile,reduced_motion="reduce",accept_downloads=True)
    page.set_default_timeout(90000)
    errors=[];requests=[]
    page.on("pageerror",lambda e:errors.append(e.stack))
    page.on("console",lambda c:errors.append(c.text) if c.type=='error' else None)
    page.on("request",lambda r:requests.append(r.url))
    page.on("response",lambda r:errors.append(str(r.status)+" "+r.url) if r.status>=400 else None)
    loc=page.locator
    panel=loc("#rhf-paths")
    def act(sel):
        (loc(sel).tap if mobile else loc(sel).click)()
    def check():
        assert not errors,errors
        bad=page.evaluate("""() => Array.from(document.querySelectorAll(
          'html,#rhf-paths,#mp-view,.mp-main,.mp-model,.mp-profile,.mp-controls,.mp-group,.mp-legend,.mp-report,.mp-direction article,.mp-structure,.mp-plot,.mp-group button,.mp-download'
        )).filter(a=>a.scrollWidth>a.clientWidth+1).map(a=>[a.className,a.scrollWidth,a.clientWidth])""")
        assert not bad,(width,bad)
        assert not any(x in panel.inner_text()for x in ["undefined","NaN","Infinity"])
    def ready():
        loc(".mp-structure svg").wait_for(state="visible")
        assert panel.evaluate("p=>p.open")
        assert loc("[data-mp-atom]").count()==9
        if not done:assert "in progress" in loc(".mp-warning").inner_text()
        assert "RHF/6-31+G(d,p)" in loc(".mp-top").inner_text()
        assert "no time scale" in loc(".mp-note").inner_text()
        check()
    def frame(code,side,step,pair,fine=False):
        key=code+"-"+side+("-fine" if fine else "")
        f=data["tracks"][key]["frames"][step]
        pairs=list(data["pairs"])
        assert loc(".mp-arc").inner_text().replace("−","-")==("s = "+("+" if f["arc"]>=.00005 else "")+f"{f['arc']:.4f} Å √u")
        assert loc(".mp-pick").inner_text()==pairs[pair]
        assert loc(".mp-distance").inner_text()==f"{f['d'][pair]:.3f} Å"
        assert loc(".mp-order").inner_text()==f"{f['w'][pair]:.3f}"
        marked=loc(".mp-selected").evaluate_all("els=>els.map(el=>+el.dataset.mpAtom).sort()")
        assert marked==sorted(data["pairs"][pairs[pair]])
        assert pairs[pair] in loc(".mp-structure svg").get_attribute("aria-label")
        assert math.isclose(float(loc(".mp-arc").inner_text().split()[2].replace("−","-")),f['arc'],abs_tol=.000051)
        assert int(loc("#mp-frame").input_value())==len(data["tracks"][code+"-minus"]["frames"])-1+(1 if side=="plus" else -1)*f["k"]
    def sweep(code,key,fine=False):
        if not full:return
        left=data["tracks"][code+"-minus"]["frames"]
        right=data["tracks"][code+"-plus"+("-fine" if fine else "")]["frames"]
        frames=list(reversed(left))+right[1:]
        values=loc("#mp-frame").evaluate("""slider=>{
          const q=s=>document.querySelector('#mp-view '+s);
          const n=e=>parseFloat(e.textContent.replaceAll('−','-'));
          const result=[];
          for(let j=0;j<=+slider.max;j++) {
            slider.value=''+j;
            slider.dispatchEvent(new Event('input',{bubbles:true}));
            const h=q('[data-mp-ray="2"] line');
            const angle=h?180/Math.PI*Math.atan2(+h.getAttribute('x2'),-h.getAttribute('y2')):null;
            const coordinates=Array.from(document.querySelectorAll('#mp-view [data-mp-atom]'))
              .map(v=>v.transform.baseVal.getItem(0).matrix).map(t=>[t.e,t.f]);
            const count=coordinates.filter(([x,y])=>x>13 && x<387 && y>13 && y<227).length;
            const foot=q('.mp-plane circle');
            if(!foot || +foot.getAttribute('cx')<28 || +foot.getAttribute('cx')>372 ||
              +foot.getAttribute('cy')<27 || +foot.getAttribute('cy')>213) throw Error("Guide outside frame "+j);
            const extra=document.querySelectorAll('#mp-view .mp-link').length;
            const key=q('.mp-focus-link');
            if(!key) throw Error("Missing selected contact");
            const dashed=key.hasAttribute("stroke-dasharray");
            result.push([n(q('.mp-legend b')),angle,count,n(q('.mp-order')),n(q('.mp-distance')),extra,dashed]);
          }
          return result;
        }""")
        assert len(values)==len(frames)
        pair=dict(back=4,anti=0,tilt=2,methyl=2)[code]
        for got,f in zip(values,frames):
            z,angle,atoms,order,distance,extra,dashed=got
            assert extra==4+sum(a>=.15 for j,a in enumerate(f["w"]) if j!=pair)
            assert dashed==(f["w"][pair]<.55)
            assert atoms==9 and abs(z-f["shape"][key])<.000501
            if key=="methylDeg":assert abs(angle-f["shape"][key])<.00002
            assert abs(order-f["w"][pair])<.000501 and abs(distance-f["d"][pair])<.000501
        print("Sweep",code,"smaller step" if fine else "base",len(values),"frames",width,flush=True)
    def shot(name):
        if full and cfg.screenshots:
            panel.screenshot(path=cfg.screenshots/(("touch" if mobile else "desktop")+"-"+name+".png"),
                             animations="disabled",timeout=100000)
    if cfg.standalone:
        page.context.set_offline(True)
        page.goto(url,wait_until="load")
    else:
        page.goto(url,wait_until="domcontentloaded")
        assert loc("#reaction-total").text_content()=="120" and loc("#event-total").text_content()=="377"
        assert not loc(".mp-plot").count()
        act("a.flow-shortcut")
        assert page.url.endswith("#electron-flow")
        act("#flow-compare [data-preset='0']")
        assert loc("#flow-compare [data-model='0']").input_value()=="e2:0"
        act("#flow-compare [data-reader='0']")
        loc("#reaction-dialog").wait_for(state="visible")
        act("[data-tab=data]")
        act("#panel-data .fr-entry")
        page.wait_for_function("()=>location.hash==='#model-response' && document.querySelector('#model-response').open")
        assert not loc("#reaction-dialog").is_visible()
        act("[data-level=dense]")
        act("[data-fr-step='4']")
        old=loc("#fr-status").text_content()
        assert "B3LYP" in old
        assert not any("fluoride-paths/" in u for u in requests),requests[-5:]
        if width in (320,768):
            loc("#rhf-paths>summary").press("Enter")
        else:
            act("a.mp-entry")
            page.wait_for_function("()=>location.hash==='#rhf-paths'")
    ready()
    assert not any(u.endswith('.zip')for u in requests)
    frame("back","plus",0,4)
    shot("saddle")
    assert loc("[data-mp-channel]").count()==len(data["centers"])
    for code in data["centers"]:
        act(f'[data-mp-channel="{code}"]')
        default={"back":4,"anti":0,"tilt":2,"methyl":2}[code]
        frame(code,"plus",0,default)
        act('[data-mp-move="first"]')
        frame(code,"minus",-1,default)
        assert loc('[data-mp-move="prev"]').is_disabled()
        act('[data-mp-move="zero"]')
        loc("#mp-frame").press("ArrowRight")
        frame(code,"plus",1,default)
        act('[data-mp-move="prev"]')
        frame(code,"plus",0,default)
        act('[data-mp-move="last"]')
        assert loc('[data-mp-move="next"]').is_disabled()
        for pair in range(5):
            act(f'[data-mp-pair="{pair}"]')
            frame(code,"plus",-1,pair)
        act(f'[data-mp-pair="{default}"]')
        before=loc(".mp-structure").inner_html()
        loc("#mp-rotate").press("ArrowRight")
        assert before!=loc(".mp-structure").inner_html()
        assert loc(".mp-rotation").inner_text()=="2°"
        loc("#mp-rotate").press("ArrowLeft")
        for k,label in (("shape","Signed height"),("charges","Löwdin"),("E","ΔE"),("d","Distance"),("w","Wiberg")):
            act(f'[data-mp-metric="{k}"]')
            if k=="shape" and code=="methyl":label="Signed methyl"
            assert label in loc(".mp-axis-title").inner_text()
            assert loc(".mp-plot polyline").count()==(1 if k in ("E","shape") else 2)
            if k=="shape":
                key={"tilt":"chlorideA","methyl":"methylDeg"}.get(code,"alphaA")
                f=data["tracks"][code+"-plus"]["frames"][-1]
                assert loc(".mp-plane polygon").count()==1
                assert loc(".mp-shape-note").is_visible()
                measured=float(loc(".mp-legend b").inner_text().split()[0].replace("−","-").replace("°",""))
                if code=="methyl":
                    assert loc("[data-mp-ray]").count()==6
                    assert loc(".mp-newman").is_visible()
                    angle=loc('[data-mp-ray="2"] line').evaluate("el=>180/Math.PI*Math.atan2(+el.getAttribute('x2'),-el.getAttribute('y2'))")
                    assert abs(angle-f["shape"][key])<.00002
                else:assert not loc(".mp-newman").is_visible()
                assert abs(measured-f["shape"][key])<.000501
                sweep(code,key)
                if code=="back" and full:
                    act("#mp-resolution")
                    sweep(code,key,True)
                    act("#mp-resolution")
                    act('[data-mp-move="last"]')
                shot(CHANNELS[code]+"-shape")
            else:
                assert not loc(".mp-plane").count()
            assert loc(".mp-paircharge").is_visible()==(k=="charges")
            if k=="charges":
                f=data["tracks"][code+"-plus"]["frames"][-1]
                for p in range(5) if full else [default]:
                    if full:act(f'[data-mp-pair="{p}"]')
                    nums=[float(s.split()[-2]) for s in loc(".mp-paircharge").inner_text().replace("−","-").split("·")]
                    chosen=list(data["pairs"].values())[p]
                    assert len(nums)==2 and all(abs(n-f["charges"][i])<.000501 for n,i in zip(nums,chosen))
                if full:act(f'[data-mp-pair="{default}"]')
                if code=="anti":shot("charge")
            if code=="back" and k=="E":shot("energy")
            check()
        assert loc('[data-mp-metric="height"]').is_visible()==(code=="anti")
        if code=="anti":
            act('[data-mp-metric="height"]')
            assert "Cl height" in loc(".mp-axis-title").inner_text()
            assert loc(".mp-plane polygon").count()==1 and not loc(".mp-newman").is_visible()
            assert loc(".mp-plot polyline").count()==(2 if "eliminationControl" in data else 1)
            if "eliminationControl" in data:
                assert loc('.mp-plot g[data-mp-curve="1"] circle').count()==len(data["eliminationControl"]["height"])
                cut=data.get("eliminationTransverse",{}).get("bracket")
                if cut and cut["signsResolved"]:
                    arcs=cut["arcs"]
                    assert loc(".mp-ticks").count()==1
                    assert loc(".mp-held").evaluate("el=>!el.nextElementSibling.hasAttribute('data-mp-curve')")
                    values=loc(".mp-crossing").evaluate("el=>[+el.getAttribute('x'),+el.getAttribute('width')]")
                    assert all(f"{a:.3f}" in loc(".mp-shape-note").inner_text() for a in arcs)
                    left=data["tracks"]["anti-minus"]["frames"][-1]["arc"]
                    right=max(data["tracks"]["anti-plus"]["frames"][-1]["arc"],data["eliminationControl"]["height"][-1][0])
                    assert abs(values[0]-(57+345*(arcs[0]-left)/(right-left)))<1.e-8
                    assert abs(values[1]-345*(arcs[1]-arcs[0])/(right-left))<1.e-8
                else:assert loc(".mp-crossing").count()==0
            sweep(code,"chlorideA")
            shot("cl-tilt")
            act('[data-mp-metric="w"]')
            check()
        assert loc('[data-mp-metric="turn"]').is_visible()==(code=="back")
        if code=="back":
            act('[data-mp-metric="turn"]')
            assert "Signed methyl" in loc(".mp-axis-title").inner_text()
            assert loc(".mp-plot polyline").count()==(3 if "reflection" in data else 2)
            assert loc(".mp-legend b").count()==1 and loc(".mp-cursor circle").count()==1
            assert loc("[data-mp-ray]").count()==6 and loc(".mp-plane").count()==1
            if "reflection" in data:
                assert "plane" in loc(".mp-shape-note").inner_text()
                dots=loc('.mp-plot g[data-mp-curve="2"] circle')
                assert dots.count()==len(data["reflection"]["turn"])
                if data.get("transverse",{}).get("bracket",{}).get("signsResolved"):
                    arcs=data["transverse"]["bracket"]["arcs"]
                    assert loc(".mp-ticks").count()==1
                    assert loc(".mp-held").evaluate("el=>!el.nextElementSibling.hasAttribute('data-mp-curve')")
                    values=loc(".mp-crossing").evaluate("el=>[+el.getAttribute('x'),+el.getAttribute('width')]")
                    assert all(f"{a:.3f}" in loc(".mp-shape-note").inner_text() for a in arcs)
                    left=data["tracks"]["back-minus"]["frames"][-1]["arc"]
                    right=max(data["tracks"][k]["frames"][-1]["arc"] for k in ("back-plus","back-plus-fine"))
                    right=max(right,data["reflection"]["turn"][-1][0])
                    assert abs(values[0]-(57+345*(arcs[0]-left)/(right-left)))<1.e-8
                    assert abs(values[1]-345*(arcs[1]-arcs[0])/(right-left))<1.e-8
            sweep(code,"methylDeg")
            shot("turn")
            act("#mp-resolution")
            sweep(code,"methylDeg",True)
            act("#mp-resolution")
            act('[data-mp-metric="w"]')
            check()
            assert loc(".mp-fine").is_visible()
            act("#mp-resolution")
            act('[data-mp-move="last"]')
            frame(code,"plus",-1,default,True)
            assert loc("#mp-resolution").is_checked()
            act("#mp-resolution")
        else:
            assert not loc(".mp-fine").is_visible()
        act('[data-mp-move="last"]')
        frame(code,"plus",-1,default)
        shot(CHANNELS[code])
        act(".mp-quality summary")
        assert loc(".mp-direction article").count()==2
        assert "free-energy barrier" in loc(".mp-report").inner_text()
        if done:
            if code=="anti" and "eliminationControl" in data:
                assert "Plane held" in loc(".mp-report").inner_text()
                assert str(data["eliminationControl"]["meta"]["accepted"])+" accepted steps" in loc(".mp-report").inner_text()
            if code=="back" and "reflection" in data:
                assert "Plane held" in loc(".mp-report").inner_text()
                assert str(data["reflection"]["meta"]["accepted"])+" accepted steps" in loc(".mp-report").inner_text()
            assert data["downloads"]["paths.zip"]["sha256"] in loc(".mp-hash").inner_text()
            assert str(data["tracks"][code+"-plus"]["meta"]["accepted"])+" accepted" in loc(".mp-report").inner_text()
        if code=="back":shot("evidence")
        check()
        act(".mp-quality summary")
        landmarks=data["landmarks"].get(code+"-plus",[])
        if landmarks:
            act(".mp-when summary")
            assert loc("[data-mp-hit]").count()==len(landmarks)*2
            if code=="back":shot("brackets")
            check()
            for j,target in enumerate(landmarks):
                for side in (0,1):
                    sel=f'[data-mp-hit="{j},{side}"]'
                    act(sel)
                    assert loc(sel).get_attribute("aria-pressed")=="true"
                    s=target["arcs"][side]
                    assert loc("#mp-frame").input_value()==str(target["index"]+side)
                    delta=float(loc(".mp-arc").inner_text().split()[2].replace("−","-"))-s
                    assert abs(delta)<.000051
                    assert loc('[data-mp-metric][aria-pressed="true"]').get_attribute('data-mp-metric')==target["metric"]
            act(".mp-when summary")
            act(f'[data-mp-pair="{default}"]')
            check()
        else:assert not loc(".mp-when").is_visible()
        svg=loc('.mp-plot svg')
        a=svg.bounding_box()
        for x,side in [(57,"minus"),(402,"plus")]:
            pos={"x":a["width"]*x/425,"y":a["height"]*.45}
            if mobile:svg.tap(position=pos)
            else:svg.click(position=pos)
            frame(code,side,-1,default)
    if not cfg.standalone:
        assert loc("#fr-status").text_content()==old
        assert loc("[data-level=dense]").get_attribute("aria-pressed")=="true"
        assert loc("[data-fr-step='4']").get_attribute("aria-pressed")=="true"
        assert not loc("#rhf-endpoints").get_attribute("open")
    if full:
        for name in (*data["downloads"],"summary.json"):
            with page.expect_download() as dl:
                act(f".mp-download a[download='{name}']")
            assert dl.value.suggested_filename==name
            assert sha256(dl.value.path().read_bytes()).digest()==sha256((folder/name).read_bytes()).digest()
        loc("#rhf-paths>summary").press("Enter")
        assert loc(".mp-plot").is_hidden()
        loc("#rhf-paths>summary").press("Space")
        assert loc(".mp-plot").is_visible()
        if cfg.standalone:page.goto(url+"#rhf-paths",wait_until="load")
        page.reload(wait_until="load")
        ready()
        page.wait_for_function("()=>Math.abs(document.getElementById('rhf-paths').getBoundingClientRect().top)<190")
        frame("back","plus",0,4)
    if cfg.standalone:
        assert all(u.split("#")[0]==url or u.startswith(("data:","blob:")) for u in requests),requests
    else:
        assert all(u.startswith(url) or u.startswith('data:')for u in requests)
    check()
    print(f"PASS {width}px · touch={mobile} · offline={bool(cfg.standalone)} · {len(data['centers'])} saddles · 5 pairs · 5 metrics plus SN2 turn and E2 chloride tilt · change brackets, camera, smaller steps, fit · downloads={full}",flush=True)
    page.close()

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--dist",type=Path,default=ROOT/"dist")
    cli.add_argument("--chromium",default=os.environ.get("CHROMIUM_PATH"))
    cli.add_argument("--screenshots",type=Path)
    cli.add_argument("--widths",nargs="+",type=int,default=[1440,390,320,768])
    cli.add_argument("--standalone",type=Path,help="Extracted single-file preview")
    cli.add_argument("--prefix",action="store_true",help="Allow incomplete input for private development")
    cfg=cli.parse_args()
    dist=cfg.dist.resolve()
    if cfg.screenshots:cfg.screenshots.mkdir(parents=True,exist_ok=True)
    http=None
    if cfg.standalone:url=cfg.standalone.resolve().as_uri()
    else:
        assert (dist/"vendor/three.core.js").exists()
        http=ThreadingHTTPServer(("127.0.0.1",0),HELPER["handler"](dist))
        Thread(target=http.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{http.server_port}"+HELPER["BASE"]
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=cfg.chromium,args=["--enable-unsafe-swiftshader"],timeout=90000)
            print("Chromium",b.version,flush=True)
            for w in cfg.widths:
                exercise(b,url,dist/"fluoride-paths",cfg,w)
            b.close()
    finally:
        if http:
            http.shutdown();http.server_close()
if __name__=="__main__":main()
