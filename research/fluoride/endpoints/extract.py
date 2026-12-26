"""Copy a small, verified subset of the v0.5.0 archive for endpoint work."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from io import BytesIO
import json,re,sys
import numpy as np

SOURCE_HASH="5e3654b2636f729406a3ef0f49b87a1488d0bec061ed55c89fba696bbe466a48"
FIELDS=("x","energy","gradient","mass","hessian","freq","modes","direction",
        "offset","atomic_number","ao_bounds","scf_converged")


def extract(archive,dest):
    if sha256(archive.read_bytes()).hexdigest()!=SOURCE_HASH:
        raise ValueError("This requires the published v0.5.0 fluoride archive")
    source={"url":"https://libangyumatt-cmyk.github.io/Ochem-Atlas/fluoride/replay.zip",
            "commit":"a582195c1fd81dcd7c45d1879f463dbc06ada85d","sha256":SOURCE_HASH,
            "method":"RHF/6-31+G(d,p)","cases":{}}
    with ZipFile(archive) as z:
        assert z.testzip() is None
        hashes=json.loads(z.read("sha256.json"))
        def read(p):
            text=z.read(p)
            assert sha256(text).hexdigest()==hashes[p]
            return text
        dest.mkdir(parents=True,exist_ok=False)
        for k in ("anti","back"):
            name="rhf-"+k
            raw=name+"-probe.npz"
            record=np.load(BytesIO(read(raw)),allow_pickle=False)
            screen=read(name+"-stability.log").decode("utf-8")
            roots={}
            for line in screen.splitlines():
                if "lowest eigs of H =" in line:
                    roots[line.split(":")[0]]=list(map(float,line.split("[")[1].split("]")[0].split()))
            assert set(roots)=={"rhf_internal","rhf_external","rhf_real2complex"}
            assert np.all(record["scf_converged"]) and record["x"].shape==(7,9,3)
            np.savez_compressed(dest/raw,**{field:record[field] for field in FIELDS})
            source["cases"][k]=dict(archiveMember=raw,memberSHA256=hashes[raw],fields=FIELDS,
                                   originalDavidson=roots)
        (dest/"source.json").write_text(json.dumps(source,indent=2)+"\n",encoding="utf8")
    print("PASS verified original archive and extracted RHF inputs")


if __name__=="__main__":
    extract(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else Path("inputs"))
