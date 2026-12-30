"""Google's own numbers, the ground truth: the classic Explore page (inputs.json google_page: "coffee" and "tea", United
States, past 12 months) loaded ONCE, signed out, in a headless Chrome with a fresh empty profile, and the data its
widgets get kept as the page gets them (/trends/api/explore, then /trends/api/widgetdata/multiline, comparedgeo and
relatedsearches). The compared page shows, under the compared chart, each term's own interest by subregion and related
queries: the same requests as the page of "coffee" alone. Then the CSV button of each chart is clicked, as a visitor
would, and the files kept. Everything lands in raw/google/ (page-<n>.json, page-<n>.png, csv-<n>/):
    python3 bench/google_page.py
No retry, no proxy, nothing changed in the browser: a 429 is kept as Google's answer."""
import asyncio, base64, json, os, pathlib, shutil, subprocess, sys, tempfile, time, urllib.parse
import httpx, websockets
from common import RAW, INPUTS

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = RAW / "google"
WAIT_S = 60


def strip_xssi(text):
    """Google prefixes its JSON with )]}' (and a comma), a guard against JSON hijacking."""
    return text[text.index("\n") + 1:] if text.startswith(")]}'") else text


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = len(list(OUT.glob("page-*.json"))) + 1
    if n > 2:
        sys.exit("two page loads already: no third")
    profile = tempfile.mkdtemp(prefix="gt-profile-")
    csv_dir = OUT / f"csv-{n}"
    csv_dir.mkdir(exist_ok=True)
    proc = subprocess.Popen([CHROME, "--headless=new", "--use-mock-keychain", f"--user-data-dir={profile}",
                             "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check",
                             "--window-size=1600,1000", "--lang=en-US", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port_file = pathlib.Path(profile, "DevToolsActivePort")
        for _ in range(100):
            if port_file.exists() and port_file.read_text().strip():
                break
            await asyncio.sleep(0.1)
        port = port_file.read_text().split()[0]
        page = next(t for t in httpx.get(f"http://127.0.0.1:{port}/json").json() if t["type"] == "page")
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=None) as ws:
            try:
                await load(ws, n, csv_dir)
            finally:
                await ws.send(json.dumps({"id": 0, "method": "Browser.close"}))
                await asyncio.sleep(1)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
        shutil.rmtree(profile, ignore_errors=True)


async def load(ws, n, csv_dir):
    seq = 0
    events = []

    async def send(method, **params):
        nonlocal seq
        seq += 1
        my = seq
        await ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == my:
                return m.get("result") or m
            events.append(m)

    await send("Network.enable")
    await send("Page.enable")
    await send("Emulation.setDeviceMetricsOverride", width=1600, height=1000, deviceScaleFactor=1, mobile=False,
               screenWidth=1600, screenHeight=1000)
    r = await send("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(csv_dir.resolve()))
    if "error" in r:
        await send("Page.setDownloadBehavior", behavior="allow", downloadPath=str(csv_dir.resolve()))
    url = INPUTS["google_page"]
    t0 = time.perf_counter()
    await send("Page.navigate", url=url)
    responses = {}  # requestId -> {url, status}
    bodies = []

    async def drain(until):
        while time.perf_counter() < until:
            try:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout=max(0.1, until - time.perf_counter())))
            except asyncio.TimeoutError:
                break
            events.append(m)
            await handle()

    async def handle():
        while events:
            m = events.pop(0)
            meth, p = m.get("method"), m.get("params") or {}
            if meth == "Network.responseReceived":
                u = p["response"]["url"]
                if "/trends/api/" in u or (p.get("type") == "Document" and "trends.google.com" in u):
                    responses[p["requestId"]] = {"url": u, "status": p["response"]["status"], "type": p.get("type"),
                                                 "at_s": round(time.perf_counter() - t0, 3)}
            elif meth == "Network.loadingFinished" and p.get("requestId") in responses:
                r = responses.pop(p["requestId"])
                b = await send("Network.getResponseBody", requestId=p["requestId"])
                text = base64.b64decode(b["body"]).decode("utf-8", "replace") if b.get("base64Encoded") else b.get("body")
                r["body"] = text
                bodies.append(r)

    def have(kind):
        return any(f"/widgetdata/{kind}" in b["url"] and "/csv" not in b["url"] for b in bodies)

    deadline = time.perf_counter() + WAIT_S
    while time.perf_counter() < deadline:
        await drain(min(deadline, time.perf_counter() + 2))
        await send("Runtime.evaluate", expression="window.scrollBy(0, 700)")
        if any(b.get("status") == 429 for b in bodies):
            break
        if have("multiline") and have("comparedgeo") and have("relatedsearches"):
            await drain(time.perf_counter() + 4)  # the last widgets of the page
            break
    data_s = round(time.perf_counter() - t0, 3)
    shot = await send("Page.captureScreenshot", format="png", captureBeyondViewport=True)
    if shot.get("data"):
        (OUT / f"page-{n}.png").write_bytes(base64.b64decode(shot["data"]))
    tz = await send("Runtime.evaluate", expression="new Date().getTimezoneOffset()")
    clicked = []
    if have("multiline"):
        # The CSV button of each chart, top to bottom, as a visitor clicks them.
        count = await send("Runtime.evaluate", returnByValue=True, expression=(
            "Array.from(document.querySelectorAll('button.widget-actions-item.export')).length"))
        for i in range((count.get("result") or {}).get("value") or 0):
            r = await send("Runtime.evaluate", returnByValue=True, expression=(
                "(() => { const b = document.querySelectorAll('button.widget-actions-item.export')[%d];"
                " const w = b.closest('widget'); b.click(); return w ? w.getAttribute('widget-name') : null; })()" % i))
            clicked.append((r.get("result") or {}).get("value"))
            await drain(time.perf_counter() + 2.5)
    await drain(time.perf_counter() + 3)
    page = {"url": url, "loaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "data_seconds": data_s,
            "tz_offset_min": (tz.get("result") or {}).get("value"), "csv_clicked": clicked,
            "csv_files": sorted(p.name for p in csv_dir.iterdir()),
            "responses": [{**{k: v for k, v in b.items() if k != "body"}, "req": req_of(b["url"]),
                           "json": parse(b), "text": None if parse(b) is not None else (b.get("body") or "")[:3000]}
                          for b in bodies]}
    (OUT / f"page-{n}.json").write_text(json.dumps(page, ensure_ascii=False, indent=1))
    print(json.dumps({"page": n, "data_seconds": data_s, "tz": page["tz_offset_min"], "csv": page["csv_files"],
                      "responses": [(b["status"], b["url"][:110]) for b in page["responses"]]}, indent=1))


def req_of(u):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
    try:
        return json.loads(q["req"][0]) if "req" in q else None
    except ValueError:
        return q.get("req")


def parse(b):
    if "/trends/api/" not in b["url"] or "/csv" in b["url"]:
        return None
    try:
        return json.loads(strip_xssi(b.get("body") or ""))
    except ValueError:
        return None


if __name__ == "__main__":
    asyncio.run(main())
