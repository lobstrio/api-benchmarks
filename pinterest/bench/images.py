"""For each API and pin of the get job: the largest image the answer gives (Pinterest's sizes: originals, then 1200x,
736x, 564x, 474x, 236x), checked live: does the file answer 200, and how wide is it in pixels. Writes results/images.json."""
import json, re, struct
import httpx
from common import ROOT, RAW
from parse_get import APIS, PINS, pin_of

ORDER = ["originals", "1200x", "736x", "564x", "474x", "236x"]
SIZE = re.compile(r"https://i\.pinimg\.com/(originals|1200x|736x|564x|474x|236x)/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{2}/([0-9a-f]{32})\.(?:jpg|png|gif|webp)")


def jpeg_size(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    i = 2
    while i < len(b) - 9 and b[i] == 0xFF:
        m = b[i + 1]; n = struct.unpack(">H", b[i + 2:i + 4])[0]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", b[i + 5:i + 9]); return w, h
        i += 2 + n
    return None


def largest(api, pin):
    f = RAW / api / "get" / f"{pin['pin']}.json"
    p = pin_of(api, json.loads(f.read_text()).get("json")) if f.exists() else None
    found = [(m.group(1), m.group(0)) for m in SIZE.finditer(json.dumps(p or {})) if m.group(2) == pin["image_signature"]]
    return min(found, key=lambda x: ORDER.index(x[0]))[1] if found else None


if __name__ == "__main__":
    seen, out = {}, {}
    with httpx.Client(timeout=30) as c:
        for api in APIS:
            out[api] = {}
            for pin in PINS:
                u = largest(api, pin)
                if u and u not in seen:
                    r = c.get(u)
                    wh = jpeg_size(r.content) if r.status_code == 200 else None
                    seen[u] = {"status": r.status_code, "width": wh[0] if wh else None, "height": wh[1] if wh else None}
                out[api][pin["pin"]] = {"url": u, **(seen.get(u) or {})}
    (ROOT / "results" / "images.json").write_text(json.dumps(out, indent=1))
    print(f"{'api':15} image given  file opens  median width  narrowest")
    for api in APIS:
        rows = [r for r in out[api].values() if r.get("url")]
        ok = [r for r in rows if r.get("status") == 200 and r.get("width")]
        ws = sorted(r["width"] for r in ok)
        print(f"{api:15} {len(rows):2}/20        {len(ok):2}/20      {ws[len(ws)//2] if ws else '-':>5}         {ws[0] if ws else '-'}")
