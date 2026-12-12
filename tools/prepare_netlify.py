#!/usr/bin/env python3
"""Stage only the verified audience files. No network access or deployment."""
import argparse, hashlib, os, shutil, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "netlify-dist"
APPROVAL = "8fcebd3845df5d978bc90ddd44a572237778c795"
FILES = {
    "index.html": "6ec79edba7e10cdaae0b9213e28153df3ccbab6e",
    "gallery.html": "ca6fdf9ce8ec32c09282916f79c9ba16b5c4b415",
    "research.html": "ecc6ed7ee75a6401ad426177e19eb21c8444f322",
    "flagella-motion.html": "0733eabd384fe49ae1ed352b22ebfbba214fa25e",
    **{f"research-data/part-{i}.txt": sha for i, sha in enumerate([
        "9e5bed9dfb5d8a0700e3c499f9441f192734d38c",
        "4c4b532ad7bd1e32cd93ca2ea016c53f70708178",
        "d2f4ab79c65851353f3cee834a9e1ba8b12ec5d7",
        "9a5417192c482edb81b92ec2d0a2c8bfd4cff712",
        "56973c89267379f94b93db2281c9e8222616f65e",
        "979e321adc81fde79f4b9d6f1a4261a01b3c37c6",
        "39ebd15d294faf3e0379c26469b739b37add1b46",
        "aba2042a44f2aeddb1d209a40358b2147292b332",
    ])}
}

def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netlify-build", action="store_true")
    args = parser.parse_args()
    if args.netlify_build and (
        os.getenv("PYLORI_RELEASE_APPROVED") != APPROVAL
        or os.getenv("CONTEXT") != "production"
    ):
        parser.error("Remote build blocked: explicit release approval and production context required.")
    data = {}
    for name, expected in FILES.items():
        p = ROOT / name
        if p.is_symlink() or not p.is_file():
            raise SystemExit(f"Unexpected source: {name}")
        b = p.read_bytes()
        if blob(b) != expected:
            raise SystemExit(f"Source differs from tested candidate: {name}")
        data[name] = b
    science = b"".join(data[f"research-data/part-{i}.txt"] for i in range(8))
    if hashlib.sha256(science).hexdigest() != "201db8528e343adc6a3b98843d5a45e381f4022c0db0762f98c5e718a2a2c999":
        raise SystemExit("Scientific data differ")
    # No deletion of arbitrary directories; the fixed output must be new or
    # already contain exactly the expected files. Reject unexpected contents.
    if OUT.exists():
        if OUT.is_symlink() or not OUT.is_dir():
            raise SystemExit("Invalid output")
        existing = {str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file() or p.is_symlink()}
        if existing != set(FILES):
            raise SystemExit("Unexpected output contents; use a clean checkout.")
        for name, b in data.items():
            p = OUT / name
            if p.is_symlink() or p.read_bytes() != b:
                raise SystemExit("Existing output differs; use a clean checkout.")
    else:
        with tempfile.TemporaryDirectory(prefix=".netlify-stage-",dir=ROOT) as temp:
            stage = Path(temp)/"site"
            stage.mkdir()
            for name,b in data.items():
                p = stage/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(b)
            stage.rename(OUT)
    print(f"NETLIFY_PACKAGE_READY={len(data)} files; {sum(map(len,data.values()))} bytes; no deployment")

if __name__ == "__main__":
    main()
