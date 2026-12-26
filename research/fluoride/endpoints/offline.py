"""Make a self-contained HTML view of the RHF endpoint evidence.

Run python3 research/fluoride/endpoints/offline.py NEW_FOLDER from the repository.
The resulting index.html includes all five downloads. It can be moved or renamed.
"""
from base64 import b64encode
from pathlib import Path
import json
import re
import sys
import verify

DIST = verify.DIST
CSS = ("styles.css", "fluoride.css", "endpoints.css")
JS = ("fluoride-endpoints/summary.js", "endpoints.js")


def create(target):
    verify.verify()
    target.mkdir(exist_ok=False,parents=True)
    html = (DIST/"index.html").read_text(encoding="utf8")
    match = re.search(r'<details id="rhf-endpoints">(.+?)</details>',html,re.S)
    if not match:raise ValueError("Missing endpoint panel")
    body = match[0].replace('<details id="rhf-endpoints">','<details id="rhf-endpoints" open>')
    body = re.sub(r'<div id="ep-view">.+?</div>',
                  '<div id="ep-view"><p>Enable JavaScript to explore the structures and save the data.</p></div>',
                  body,flags=re.S)
    styles = "\n".join((DIST/p).read_text(encoding="utf8") for p in CSS)
    scripts = [(DIST/p).read_text(encoding="utf8") for p in JS]
    if re.search(r'@import|url\(|</style',styles,re.I) or any("</script" in s.lower() for s in scripts):
        raise ValueError("Review external assets or HTML delimiters before inlining")
    folder = DIST/"fluoride-endpoints"
    names = json.loads((folder/"summary.json").read_bytes())["downloads"]
    blobs = {name:b64encode((folder/name).read_bytes()).decode("ascii") for name in (*names,"summary.json")}
    icon = b64encode((DIST/"icon.svg").read_bytes()).decode("ascii")
    page = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SORG · RHF endpoints · Offline review</title>
  <link rel="icon" href="data:image/svg+xml;base64,"""+icon+"""" type="image/svg+xml">
  <style>
""" + styles + """
    main.wrap { padding-block:30px }
    .offline-title { margin:0 0 6px; font:normal clamp(24px,4vw,40px)/1.14 var(--serif) }
    .offline-id { color:#285e58; font-size:12px; letter-spacing:1.1px; font-weight:bold }
    #rhf-endpoints { border-top:0 }
  </style>
</head>
<body>
  <main class="wrap">
    <p class="offline-id">SORG · ORGANIC REACTION ATLAS · OFFLINE EXCERPT</p>
    <h1 class="offline-title">Where does fluoride attack?</h1>
    <p>F⁻ + CH₃CH₂Cl · Calculated structures in the gas phase</p>
    <section class="fr-panel" aria-label="RHF structures">
      """ + body + """
    </section>
  </main>
  <script>""" + "</script>\n  <script>".join(scripts) + """</script>
  <script>
    // Local file origins may navigate to a text download. Give each link its own named Blob.
    (() => {
      const files = """ + json.dumps(blobs,separators=(",",":")) + """;
      for (const a of document.querySelectorAll(".ep-download a")) {
        const name = a.getAttribute("href").split("/").pop();
        const bytes = Uint8Array.from(atob(files[name]), c => c.charCodeAt(0));
        a.download = name;
        a.href = URL.createObjectURL(new Blob([bytes],{type:"application/octet-stream"}));
      }
    })();
  </script>
</body>
</html>
"""
    (target/"index.html").write_text(page,encoding="utf8")
    print("PASS standalone HTML excerpt with five embedded, byte-preserving downloads")


if __name__=="__main__":create(Path(sys.argv[1]))
