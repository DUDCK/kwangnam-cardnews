"""Turn a building photo into a 1080x1350 moody black-and-white card background.

usage: python3 prep_photo.py IN OUT
"""
import sys
import numpy as np
import cv2

W, H = 1080, 1350


def prep(path):
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    s = max(W / w, H / h)
    g = cv2.resize(g, (int(w * s + 1), int(h * s + 1)), interpolation=cv2.INTER_AREA)
    y = max(0, int((g.shape[0] - H) * 0.35)); x = (g.shape[1] - W) // 2
    g = g[y:y + H, x:x + W]
    g = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g)
    f = g.astype(np.float32) / 255.0
    f = np.power(f, 1.35)                    # deepen midtones
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    f *= 0.62 - 0.12 * np.abs(yy - 0.45)     # overall night-like darkening
    f += np.random.default_rng(0).normal(0, 0.012, f.shape).astype(np.float32)  # light film grain
    return np.clip(f * 255, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    cv2.imwrite(sys.argv[2], prep(sys.argv[1]))
