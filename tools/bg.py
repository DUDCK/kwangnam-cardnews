"""Procedural black-and-white city backgrounds for card news (1080x1350)."""
import sys
import numpy as np
import cv2

W, H = 1080, 1350


def noise(h, w, scale, rng):
    small = rng.random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def sky(rng, top=40, bottom=95):
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    img = np.repeat(top + (bottom - top) * y, W, 1)
    clouds = sum(noise(H, W, s, rng) * a for s, a in [(160, 0.6), (60, 0.3), (20, 0.1)])
    clouds = cv2.GaussianBlur(clouds, (0, 0), 6)
    img += (clouds - 0.5) * 50 * (1 - y) ** 0.5
    return img


def building(img, x0, x1, ytop, base, rng, lit_p, depth):
    x0, x1 = int(max(-50, x0)), int(min(W + 50, x1))
    ytop = int(ytop)
    xa, xb = max(0, x0), min(W, x1)
    if xb <= xa or ytop >= H:
        return
    # facade shade with left-right lighting
    t = np.linspace(0, 1, x1 - x0, dtype=np.float32)[None, xa - x0:xb - x0]
    shade = base + 14 * (t - 0.5) * rng.choice([-1, 1])
    img[ytop:H, xa:xb] = shade
    # roof detail
    if rng.random() < 0.5 and x1 - x0 > 80:
        cw = int((x1 - x0) * rng.uniform(0.3, 0.6)); cx = (x0 + x1) // 2 - cw // 2
        ch = int(rng.uniform(10, 40))
        cv2.rectangle(img, (cx, ytop - ch), (cx + cw, ytop), float(base - 6), -1)
        if rng.random() < 0.4:
            cv2.line(img, ((x0 + x1) // 2, ytop - ch), ((x0 + x1) // 2, ytop - ch - int(rng.uniform(30, 90))), float(base + 20), 2)
    # windows
    ww = int(rng.uniform(6, 14) * depth); wh = int(rng.uniform(8, 16) * depth)
    gx = ww + max(2, int(rng.uniform(3, 8) * depth)); gy = wh + max(3, int(rng.uniform(4, 10) * depth))
    style = rng.random()
    margin = int(6 * depth)
    for yy in range(ytop + margin, H, gy):
        if style < 0.3:  # horizontal ribbon windows
            v = base + rng.uniform(-10, 10)
            lit = rng.random() < lit_p
            col = rng.uniform(150, 235) if lit else base - rng.uniform(8, 25)
            cv2.rectangle(img, (x0 + margin, yy), (x1 - margin, yy + wh // 2), float(col if lit else v - 15), -1)
            if lit:
                continue
            continue
        for xx in range(x0 + margin, x1 - margin - ww, gx):
            r = rng.random()
            if r < lit_p:
                col = rng.uniform(140, 240)
            else:
                col = base - rng.uniform(10, 30)
            cv2.rectangle(img, (xx, yy), (xx + ww, yy + wh), float(col), -1)
    # vertical mullion lines for glass towers
    if style > 0.75:
        for xx in range(x0, x1, max(4, int(9 * depth))):
            cv2.line(img, (xx, ytop), (xx, H), float(base - 12), 1)
    # edge highlight
    cv2.line(img, (x0, ytop), (x0, H), float(base + 18), 1)


def skyline(seed, n_layers=3, lit=(0.08, 0.15, 0.25), horizon=(0.55, 0.40, 0.18)):
    rng = np.random.default_rng(seed)
    img = sky(rng)
    for li in range(n_layers):
        depth = 0.55 + 0.45 * li / max(1, n_layers - 1)
        layer = img.copy()
        base = 70 - 18 * li
        x = rng.uniform(-80, 0)
        while x < W + 40:
            bw = rng.uniform(70, 220) * depth
            top = H * (horizon[li] + rng.uniform(-0.12, 0.10)) if li < 2 else H * rng.uniform(0.0, 0.35)
            if li == n_layers - 1 and rng.random() < 0.35:
                x += bw * rng.uniform(0.6, 1.4)
                continue
            building(layer, x, x + bw, top, base + rng.uniform(-8, 8), rng, lit[li], depth)
            x += bw + rng.uniform(0, 25) * depth
        if li < n_layers - 1:
            layer = cv2.GaussianBlur(layer, (0, 0), 1.6 - 0.6 * li)
        # atmospheric haze for far layers
        haze = (n_layers - 1 - li) * 0.18
        img = layer * (1 - haze) + img * haze if li else layer
    return img


def facade(seed):
    """Close-up office facade looking up (perspective)."""
    rng = np.random.default_rng(seed)
    big = np.full((H, W), 60, np.float32)
    cols = rng.integers(5, 8); rows = rng.integers(16, 24)
    cw = W / cols; rh = H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(c * cw), int(r * rh)
            pane = rng.uniform(25, 70)
            if rng.random() < 0.08:
                pane = rng.uniform(100, 150)
            cv2.rectangle(big, (x0 + 10, y0 + 8), (int(x0 + cw) - 10, int(y0 + rh) - 8), float(pane), -1)
            cv2.line(big, (x0 + 10, y0 + int(rh * 0.5)), (int(x0 + cw) - 10, y0 + int(rh * 0.5)), float(pane - 15), 2)
    refl = noise(H, W, 300, rng)
    big += (refl - 0.5) * 60
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    k = rng.uniform(0.18, 0.3)
    dst = np.float32([[W * k, 0], [W * (1 - k), 0], [W * 1.05, H], [-W * 0.05, H]])
    M = cv2.getPerspectiveTransform(src, dst)
    out = cv2.warpPerspective(big, M, (W, H), borderValue=float(85))
    s = sky(rng, 70, 110)
    mask = cv2.warpPerspective(np.ones((H, W), np.float32), M, (W, H))
    mask = cv2.GaussianBlur(mask, (0, 0), 1)
    return out * mask + s * (1 - mask)


def finish(img, seed, darken=0.62, blur=2.2):
    rng = np.random.default_rng(seed + 99)
    img = cv2.GaussianBlur(img, (0, 0), blur)
    bright = np.clip(img - 110, 0, None)
    img = img + cv2.GaussianBlur(bright, (0, 0), 9) * 0.9 + cv2.GaussianBlur(bright, (0, 0), 3) * 0.5
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
    img = img * (1 - 0.55 * d ** 1.6)
    img += rng.normal(0, 6, img.shape).astype(np.float32)
    img = img * darken + 4
    return np.clip(img, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    kind, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    if kind == "skyline":
        img = skyline(seed)
    elif kind == "dense":
        img = skyline(seed, 3, lit=(0.1, 0.2, 0.3), horizon=(0.35, 0.25, 0.1))
    else:
        img = facade(seed)
    cv2.imwrite(out, finish(img, seed))
