import hashlib, json, os, sys, time, urllib.parse, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from wm_list import L
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cp = f'{REPO}/photos/credits.json'; cred = json.load(open(cp))
UA = "KwangnamCardNews/1.0 (instagram card news; contact via github.com/DUDCK)"
for pid, cat, lic, artist, name in L:
    if pid in cred and os.path.exists(f'{REPO}/photos/{pid}.jpg'):
        continue
    n = name.replace(' ', '_'); h = hashlib.md5(n.encode()).hexdigest()
    q = urllib.parse.quote(n)
    url = f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/1280px-{q}'
    for k in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read(); break
        except urllib.error.HTTPError as e:
            print('http', e.code, name, flush=True); data = None
            if e.code == 429: time.sleep(15 * (k + 1)); continue
            break
        except Exception as e:
            print('err', e, name, flush=True); data = None; break
    if not data: continue
    sys.path.insert(0, f'{REPO}/tools'); import fetch_photos
    bw = fetch_photos.to_bw(data)
    if bw is None: print('bad', name); continue
    import cv2; cv2.imwrite(f'{REPO}/photos/{pid}.jpg', bw, [cv2.IMWRITE_JPEG_QUALITY, 90])
    cred[pid] = {"title": "File:" + name, "license": lic, "artist": artist, "url": "https://commons.wikimedia.org/wiki/File:" + q, "category": cat}
    json.dump(cred, open(cp, 'w'), ensure_ascii=False, indent=1)
    print('ok', cat, name, flush=True); time.sleep(3)
print('total', len(cred))
