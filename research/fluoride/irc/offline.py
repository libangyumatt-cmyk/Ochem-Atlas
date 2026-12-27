"""Create a self-contained local HTML copy of the optional path panel."""
from pathlib import Path
from base64 import b64encode
import re, json,sys,argparse
BASE=Path(__file__).resolve().parents[3]

def build(folder,out,allow_prefix=False):
    if not allow_prefix:
        from verify import run
        run(folder)
    text=(folder/"index.html").read_text(encoding="utf8")
    match=re.search(r'<details id="rhf-paths">.*?</details>',text,re.S)
    if not match:raise ValueError("Path section missing")
    panel=match.group().replace('id="rhf-paths"','id="rhf-paths" open',1)
    panel=re.sub(r'<div id="mp-view">.*?</div>',
                 '<div id="mp-view"><p>Enable JavaScript to inspect the recorded geometries.</p></div>',panel,flags=re.S)
    data=folder/"fluoride-paths"
    s=json.loads((data/"summary.json").read_text(encoding="utf8"))
    assert s["kind"]=="accepted-frame-replay" or allow_prefix
    css="\n".join((folder/n).read_text(encoding="utf8") for n in ("styles.css","fluoride.css","paths-rhf.css"))
    js=[(folder/n).read_text(encoding="utf8")for n in ("fluoride-paths/summary.js","paths-rhf.js")]
    if re.search(r"@import|url\(|</style",css,re.I) or any("</script" in e.lower() for e in js):
        raise ValueError("External assets or unescaped script content")
    def b64(file):return b64encode(file.read_bytes()).decode("ascii")
    ico=b64(folder/"icon.svg")
    downloads={n:b64(data/n) for n in (*s["downloads"],"summary.json")}
    doc="""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:image/svg+xml;base64,"""+ico+"""">
  <title>Ochem Atlas · Mass-weighted RHF paths</title>
  <style>
"""+css+"""
    main.wrap { padding-block:26px }
    .local-heading { font:normal clamp(25px,4vw,42px)/1.14 var(--serif); margin:8px 0 }
    .local-info { color:var(--teal); font-weight:650; letter-spacing:1.2px; font-size:12px }
    #rhf-paths { border-top:none }
  </style>
</head>
<body>
  <main class="wrap">
    <p class="local-info">OCHEM ATLAS · PRIVATE OFFLINE REVIEW</p>
    <h1 class="local-heading">Where does fluoride attack?</h1>
    <p>F⁻ + CH₃CH₂Cl · Electronic changes in a gas-phase model</p>
    <section class="fr-panel" aria-label="Calculated reaction paths">"""+panel+"""</section>
  </main>
  <script>"""+"</script>\n  <script>".join(js)+"""</script>
  <script>
  (() => {
    const files="""+json.dumps(downloads,separators=(",",":"))+""";
    for (const a of document.querySelectorAll('.mp-download a')) {
      const name=a.download;
      const raw=atob(files[name]);
      const bytes=new Uint8Array(raw.length);
      for (let i=0;i<bytes.length;i++) bytes[i]=raw.charCodeAt(i);
      const type=name.endsWith('.zip')?'application/zip':name.endsWith('.json')?'application/json':'text/plain';
      a.href=URL.createObjectURL(new Blob([bytes],{type}));
    }
  })();
  </script>
</body>
</html>
"""
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(doc,encoding="utf8")
    print("Single-file offline copy",out.name,out.stat().st_size)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("html",type=Path)
    p.add_argument("--dist",type=Path,default=BASE/"dist")
    p.add_argument("--prefix",action="store_true",help="Develop against incomplete local traces")
    args=p.parse_args()
    build(args.dist,args.html,args.prefix)
