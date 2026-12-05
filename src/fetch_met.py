"""Fetch public-domain painting images from the Met Open Access API.

Output: data/clean/*.jpg  (long edge normalised to 1600 px) + manifest.json
"""
import json
import os
import time
import urllib.error
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN = os.path.join(ROOT, "data", "clean")
os.makedirs(CLEAN, exist_ok=True)

# search moved to v1.1 (Elastic, paginated) but objects/ is still served by v1
API_SEARCH = "https://collectionapi.metmuseum.org/public/collection/v1.1"
API_OBJECT = "https://collectionapi.metmuseum.org/public/collection/v1"
UA = {"User-Agent": "CDT501-student-research/0.1"}
LONG_EDGE = 1400
TARGET = 15
# web-large derivatives are ~200 KB and >=1200 px; the "original" files are 8 MB+ each
# and dominate download time without helping a 1000 px benchmark.
USE_DERIVATIVE = True


def get_json(url, retries=4):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:  # dead object id: retrying cannot help
                return None
            print(f"    json retry {i}: {exc}")
            time.sleep(2)
        except Exception as exc:  # noqa: BLE001
            print(f"    json retry {i}: {exc}")
            time.sleep(2)
    return None


def download(url, path, retries=4):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            with open(path, "wb") as fh:
                fh.write(data)
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"    dl retry {i}: {exc}")
            time.sleep(2)
    return False


def main():
    manifest = []
    seen = set()
    offset = 0
    while len(manifest) < TARGET and offset < 400:
        url = (f"{API_SEARCH}/search?q=painting&hasImages=true&medium=Paintings"
               f"&limit=60&offset={offset}")
        page = get_json(url)
        if not page:
            break
        ids = page.get("objectIDs") or []
        print(f"offset={offset} got {len(ids)} ids (total={page.get('total')})")
        if not ids:
            break
        for oid in ids:
            if len(manifest) >= TARGET:
                break
            if oid in seen:
                continue
            seen.add(oid)
            obj = get_json(f"{API_OBJECT}/objects/{oid}")
            if not obj or not obj.get("isPublicDomain"):
                continue
            img_url = ""
            if USE_DERIVATIVE:
                img_url = obj.get("primaryImageSmall") or ""
            img_url = img_url or obj.get("primaryImage") or ""
            if not img_url.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            low = (obj.get("title") or "").lower()
            if any(k in low for k in ("fragment", "study for", "copy after")):
                continue
            name = f"met_{oid}.jpg"
            dst = os.path.join(CLEAN, name)
            if not os.path.exists(dst):
                if not download(img_url, dst):
                    continue
            try:
                with Image.open(dst) as im:
                    im = im.convert("RGB")
                    w, h = im.size
                    scale = LONG_EDGE / max(w, h)
                    if scale < 1:
                        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))),
                                       Image.LANCZOS)
                    im.save(dst, "JPEG", quality=95)
                    w, h = im.size
            except Exception as exc:  # noqa: BLE001
                print(f"    image error {name}: {exc}")
                os.remove(dst)
                continue
            manifest.append({
                "file": name,
                "objectID": oid,
                "title": obj.get("title"),
                "artist": obj.get("artistDisplayName"),
                "date": obj.get("objectDate"),
                "medium": obj.get("medium"),
                "width": w,
                "height": h,
                "source": obj.get("objectURL"),
                "license": "Public Domain (CC0), The Met Open Access",
            })
            print(f"  [{len(manifest):2d}] {name}  {w}x{h}  {obj.get('artistDisplayName')} - {obj.get('title')}")
        offset += 60

    with open(os.path.join(ROOT, "data", "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(f"\nDONE: {len(manifest)} images -> {CLEAN}")


if __name__ == "__main__":
    main()
