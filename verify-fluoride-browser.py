"""Read the deployed-shaped local site through Chromium's real desktop and touch UI."""
import argparse
import base64
import math
import struct
from hashlib import sha256
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
import runpy

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
helper=runpy.run_path(str(ROOT/"verify-flow-browser.py"))
BASE=helper["BASE"]


def run(browser,url,folder,out,width):
    data=json.loads((folder/"fluoride/summary.json").read_text())
    mobile=width<=800
    full=width in (1440,390)
    page=browser.new_page(viewport={"width":width,"height":844 if mobile else 1080},
                          has_touch=mobile,is_mobile=mobile,reduced_motion="reduce")
    page.set_default_timeout(25000)
    errors=[]
    requests=[]
    page.on("request",lambda r:requests.append(r.url))
    page.on("pageerror",lambda e:errors.append(e.stack))
    page.on("response",lambda r:errors.append(str(r.status)+" "+r.url) if r.status>=400 else None)
    page.on("console",lambda c:errors.append(c.text) if c.type=="error" else None)
    loc=page.locator
    def act(selector):
        target=loc(selector)
        target.tap() if mobile else target.click()
    def shot(name):
        if out:
            prefix={390:"mobile",1440:"desktop"}.get(width,str(width))
            loc("#model-response").screenshot(path=out/f"{prefix}-{name}.png")
    def fit():
        bad=page.evaluate("""()=>Array.from(document.querySelectorAll(
          'html,#model-response,#fr-content,.fr-controls,.fr-case,.fr-measure,.fr-values,.fr-reading,.fr-download,.fr-scale,.fr-buttons'
          )).filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>[e.className,e.scrollWidth,e.clientWidth])""")
        assert not bad,(width,bad)
    def ready():
        page.wait_for_function("""()=>document.querySelectorAll('.fr-sampler').length===2 &&
          Array.from(document.querySelectorAll('.fr-sample')).every(e=>e.textContent.includes('e/bohr³'))""")
    cached_planes={}
    def verify_pixels(c,el,step,kind):
        # Decode the packaged little-endian binary separately from the JS viewer.
        meta=c["plane"]
        label=c["id"]
        if label not in cached_planes:
            script=(folder/meta["script"]).read_text()
            raw=base64.b64decode(json.loads(script.splitlines()[-1].split(" = ",1)[-1].rstrip(";")),validate=True)
            assert sha256(raw).hexdigest()==meta["sha256"]
            cached_planes[label]=raw
        raw=cached_planes[label]
        w,h=meta["width"],meta["height"]
        def value(index,x,y):
            return struct.unpack_from("<f",raw,4*((index*h+y)*w+x))[0]
        out=el.locator(".fr-sample")
        x,y=map(int,out.get_attribute("data-pixel").split(","))
        shown=out.inner_text().split()
        assert shown[0]=="ρ" and shown[2:4]==["·","Δρ"] and shown[-1]=="e/bohr³"
        rho=value(step,x,y)
        change=rho-value(2,x,y)
        for shown_value,target in [(shown[1],rho),(shown[4],change)]:
            assert math.isclose(float(shown_value),target,rel_tol=5.1e-4,abs_tol=1.e-10),(label,step,target,shown)
        # Compare actual canvas pixels to the independent numeric color transform.
        points=[[x,y],[0,0],[w-1,h-1],[w//2,h//2],[w//3,h//2],[2*w//3,h//2]]
        points.extend([[int(px*w/360),int(py*h/152)] for px,py in meta["projected"][step]])
        colors=el.locator("canvas").evaluate("""(canvas,pts)=>{
          const ctx=canvas.getContext('2d');
          return pts.map(([x,y])=>Array.from(ctx.getImageData(x,y,1,1).data));
        }""",points)
        for (i,j),rgba in zip(points,colors):
            v=value(step,i,j)
            if kind=="diff":v-=value(2,i,j)
            color=[31,101,97] if kind=="rho" else ([192,77,22] if v<0 else [56,91,155])
            t=math.sqrt(min(1,abs(v)/(.26 if kind=="rho" else .024)))
            expected=[round(a+(b-a)*t) for a,b in zip([254,254,249],color)]
            assert rgba[3]==255 and max(abs(a-b) for a,b in zip(rgba,expected))<=1,(label,step,i,j,rgba,expected)

    def check(level,step):
        assert loc("[data-level][aria-pressed=true]").get_attribute("data-level")==level
        assert loc("[data-fr-step][aria-pressed=true]").get_attribute("data-fr-step")==str(step)
        for track in ["anti","back"]:
            c=data["cases"][level+"-"+track]
            f=c["frames"][c["representative"][step]]
            el=loc(f"[data-fr-path='{track}']")
            assert f"{abs(c['frequencies'][0]):.1f}i" in el.locator(".fr-vibration").text_content()
            assert f"{f['energyEh']:.8f} Eh" in el.locator(".fr-energy").text_content()
            g=c["geometryDegrees"][c["representative"][step]]
            desc=el.locator(".fr-angle").inner_text()
            if track=="anti":
                assert desc==f"F–H–Cβ {g['angle_F_H_Cbeta_deg']:.1f}° · |H–Cβ–Cα–Cl| {g['abs_dihedral_H_Cbeta_Calpha_X_deg']:.1f}°"
            else:
                assert desc==f"F–Cα–Cl {g['angle_F_Calpha_X_deg']:.1f}°"
            assert el.locator("svg .fr-atom").count()==5
            assert el.locator("svg .fr-highlight").count()==2
            assert el.locator("svg .fr-active").count()==1
            rows=el.locator("tbody tr").evaluate_all("""rs=>rs.map(r=>[
                  r.querySelector('button').dataset.atomPair,
                  ...Array.from(r.querySelectorAll('td')).map(td=>td.innerText)])""")
            if el.locator('canvas').count():
                verify_pixels(c,el,step,loc('[data-field-view][aria-pressed=true]').get_attribute('data-field-view'))
            assert len(rows)==5
            for k,d,w,dw in rows:
                b=f["bonds"][k]
                assert d==f"{b['angstrom']:.3f}" and w==f"{b['wiberg']:.3f}"
                assert abs(float(dw.replace("−","-"))-(b["wiberg"]-c["frames"][0]["bonds"][k]["wiberg"]))<.000501
        fit()
    page.goto(url+"?v=0.5.0#reaction/e2",wait_until="domcontentloaded")
    assert loc("#reaction-dialog").is_visible()
    act("[data-tab=data]")
    assert "CH₃CH₂Cl" in loc("#panel-data .fr-entry").text_content()
    act("#panel-data .fr-entry")
    page.wait_for_function("()=>location.hash==='#model-response' && document.querySelector('#model-response').open")
    assert not loc("#reaction-dialog").is_visible()
    assert "no IRC or barrier" in loc(".fr-reading").inner_text()
    assert not [path for path in requests if "-field.js" in path]
    check(data["levels"][-1],2)
    if full:shot("geometry")
    act("[data-field-view=rho]")
    ready()
    check(data["levels"][-1],2)
    if full:shot("density")
    act("[data-field-view=diff]")
    ready()
    assert all("Δρ 0.000" in x for x in loc(".fr-sample").all_inner_texts())
    for level in data["levels"]:
        act(f"[data-level='{level}']")
        for step in ([0,1,2,3,4] if full else [0,4]):
            act(f"[data-fr-step='{step}']")
            ready()
            check(level,step)
    shot("response")
    assert len([p for p in requests if "-field.js" in p])==len(data["levels"])*2
    act("[data-fr-path=anti] [data-atom-pair='Cβ–Cα']")
    ready()
    assert "Cβ–Cα" in loc("[data-fr-path=anti] svg").get_attribute("aria-label")
    act("[data-fr-path=back] [data-atom-pair='Cα–X']")
    ready()
    assert "Cα–Cl" in loc("[data-fr-path=back] svg").get_attribute("aria-label")
    act("[data-fr-path=back] canvas")
    output=loc("[data-fr-path=back] .fr-sample")
    x,y=map(int,output.get_attribute("data-pixel").split(","))
    assert abs(x-135)<=3 and abs(y-57)<=3,(width,x,y)
    loc("[data-fr-path=back] canvas").press("ArrowRight")
    assert output.get_attribute("data-pixel")==f"{x+1},{y}"
    verify_pixels(data["cases"][data["levels"][-1]+"-back"],loc("[data-fr-path=back]"),4,"diff")
    act(".fr-detail summary")
    methods=loc("#fr-methods").inner_text()
    assert "failed the acceptance tests" in methods
    assert "Can an angle distinguish the two?" in methods
    for track in ["anti","back"]:
        degrees=data["cases"][data["levels"][-1]+"-"+track]["geometryDegrees"][3]
        assert f"{degrees['angle_F_Calpha_X_deg']:.1f}°" in methods
    assert data["archive"]["sha256"] in loc(".fr-digest").inner_text()
    fit()
    if full:
        shot("methods")
        for name in ("replay.zip","summary.json","frames.csv"):
            with page.expect_download() as event:
                act(f".fr-download a[href='fluoride/{name}']")
            download=event.value
            assert download.suggested_filename==name
            assert sha256(download.path().read_bytes()).digest()==sha256((folder/"fluoride"/name).read_bytes()).digest()
        page.reload(wait_until="load")
        assert loc("#model-response").get_attribute("open") is not None
        page.wait_for_function("()=>Math.abs(document.getElementById('model-response').getBoundingClientRect().top)<180")
        assert loc("#model-response > summary").evaluate("e=>e.getBoundingClientRect().top>=0")
        page.goto(url+"?v=0.5.0#reaction/sn2")
        loc("#reaction-dialog").wait_for(state="visible")
        act("#panel-mechanism .fr-entry")
        page.wait_for_function("()=>location.hash==='#model-response' && document.querySelector('#model-response').open")
        act("#model-response > summary")
        assert loc("#fr-content").is_hidden()
        act("#model-response > summary")
        assert loc("#fr-content").is_visible()
    assert not errors,errors
    print(f"PASS {width}px · touch={mobile} · {len(data['levels'])} levels · 2 surfaces · pixel colors, numeric readouts, rows, focus and routes · downloads={full}",flush=True)
    page.close()


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--dist",type=Path,default=ROOT/"dist")
    cli.add_argument("--screenshots",type=Path)
    cli.add_argument("--widths",nargs="+",type=int,default=[1440,390,320,768])
    cli.add_argument("--chromium",default=os.environ.get("CHROMIUM_PATH"))
    cfg=cli.parse_args()
    folder=cfg.dist.resolve()
    if cfg.screenshots:cfg.screenshots.mkdir(parents=True,exist_ok=True)
    assert (folder/"vendor/three.core.js").exists()
    server=ThreadingHTTPServer(("127.0.0.1",0),helper["handler"](folder))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=cfg.chromium,args=["--enable-unsafe-swiftshader"])
            print("Chromium",browser.version,flush=True)
            for width in cfg.widths:
                run(browser,f"http://127.0.0.1:{server.server_port}"+BASE,folder,cfg.screenshots,width)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":main()
