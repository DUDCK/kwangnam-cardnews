"""Download public-domain / CC0 city photos from Wikimedia Commons and make B/W 1080x1350 backgrounds.

usage: python3 fetch_photos.py OUT_DIR [max_per_query]
Writes OUT_DIR/<pageid>.jpg plus OUT_DIR/credits.json (title, license, source url).
"""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error
import numpy as np, cv2

UA = "KwangnamCardNews/1.0 (instagram card news; contact via github.com/DUDCK)"
API = "https://commons.wikimedia.org/w/api.php"
QUERIES = ["Seoul skyline", "Gangnam skyscraper", "Teheran-ro", "Yeouido building",
           "Seoul office building", "Seoul night city", "Jongno building", "Seoul skyscraper",
           "Lotte World Tower", "Seoul apartment complex", "Seoul street building"]
OK_LICENSES = ("public domain", "cc0", "pd")


def get(url, raw=False, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                time.sleep(10 * (k + 1)); continue
            raise


def search(q, n):
    p = {"action": "query", "format": "json", "generator": "search", "gsrsearch": q + " filetype:bitmap",
         "gsrnamespace": 6, "gsrlimit": n, "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime",
         "iiurlwidth": 1280}
    d = get(API + "?" + urllib.parse.urlencode(p))
    return list(d.get("query", {}).get("pages", {}).values())


def to_bw(buf):
    img = cv2.imdecode(np.frombuffer(buf, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    tw, th = 1080, 1350
    s = max(tw / w, th / h)
    g = cv2.resize(g, (int(w * s + 1), int(h * s + 1)), interpolation=cv2.INTER_AREA)
    y = (g.shape[0] - th) // 2; x = (g.shape[1] - tw) // 2
    g = g[y:y + th, x:x + tw]
    g = cv2.createCLAHE(2.0, (8, 8)).apply(g)
    return g


def main():
    out = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    want = int(sys.argv[3]) if len(sys.argv) > 3 else 999
    os.makedirs(out, exist_ok=True)
    cpath = os.path.join(out, "credits.json")
    credits = json.load(open(cpath)) if os.path.exists(cpath) else {}
    for q in QUERIES:
        if len(credits) >= want:
            break
        time.sleep(4)
        try:
            pages = search(q, n)
        except Exception as e:
            print("search fail", q, e); continue
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            meta = ii.get("extmetadata", {})
            lic = meta.get("LicenseShortName", {}).get("value", "").lower()
            if not any(k in lic for k in OK_LICENSES):
                continue
            if ii.get("size", 0) > 8_000_000:
                continue
            if ii.get("mime") not in ("image/jpeg", "image/png") or ii.get("width", 0) < 1200 or ii.get("height", 0) < 900:
                continue
            pid = str(p["pageid"])
            if pid in credits:
                continue
            try:
                bw = to_bw(get(ii["thumburl"], raw=True))
            except Exception as e:
                print("dl fail", p["title"], e); continue
            if bw is None:
                continue
            cv2.imwrite(os.path.join(out, pid + ".jpg"), bw, [cv2.IMWRITE_JPEG_QUALITY, 90])
            credits[pid] = {"title": p["title"], "license": meta.get("LicenseShortName", {}).get("value"),
                            "url": ii.get("descriptionurl"), "query": q}
            print("ok", p["title"], "|", credits[pid]["license"], flush=True)
            json.dump(credits, open(cpath, "w"), ensure_ascii=False, indent=1)
            time.sleep(2)
    json.dump(credits, open(cpath, "w"), ensure_ascii=False, indent=1)
    print("total", len(credits))


if __name__ == "__main__":
    main()
