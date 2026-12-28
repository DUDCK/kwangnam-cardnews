"""Render Kwangnam card news in the fixed B/W + yellow form."""
import json, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350
YEL = (255, 201, 40)
WHITE = (255, 255, 255)
DARK = (25, 25, 25)
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc"
KR = 1  # KR face index in the .ttc
SERIF_IT = "/usr/share/fonts/truetype/google-fonts/ofl/gelasio/Gelasio-Italic[wght].ttf"


def font(weight, size):
    return ImageFont.truetype(CJK.format(weight), size, index=KR)


def logo_from_card(path):
    """Cut the white The K logo out of an existing dark card."""
    im = np.array(Image.open(path).convert("L")).astype(np.float32)
    crop = im[60:175, 460:620]
    m = cv2.dilate(((crop > 95) * 255).astype(np.uint8), np.ones((7, 7), np.uint8))
    bg = cv2.inpaint(crop.astype(np.uint8), m, 9, cv2.INPAINT_TELEA).astype(np.float32)
    a = np.clip((crop - bg - 18) / np.maximum(255 - bg - 18, 1), 0, 1)
    rgba = np.zeros(crop.shape + (4,), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = (a * 255).astype(np.uint8)
    lg = Image.fromarray(rgba)
    return lg.crop(lg.getbbox())


def shadow_text(img, xy, text, f, fill, blur=5, alpha=170, anchor="la"):
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).text((xy[0] + 2, xy[1] + 3), text, font=f, fill=alpha, anchor=anchor)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor=anchor)


def spaced(draw, xy, text, f, fill, spacing):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=f, fill=fill, anchor="ls")
        x += draw.textlength(ch, font=f) + spacing
    return x


def swipe(img, y):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(SERIF_IT, 30)
    x = spaced(d, (768, y + 11), "SWIPE", f, YEL, 9)
    d.line([(x + 18, y), (1022, y)], fill=YEL, width=2)
    d.line([(1010, y - 8), (1022, y)], fill=YEL, width=2)
    d.line([(1010, y + 8), (1022, y)], fill=YEL, width=2)


def mixed_line(img, cy, parts, size=34):
    """parts: list of (text, highlight). Centered line, highlight = yellow bold."""
    d = ImageDraw.Draw(img)
    fr, fb = font("Regular", size), font("Bold", size)
    widths = [d.textlength(t, font=fb if h else fr) for t, h in parts]
    x = W / 2 - sum(widths) / 2
    for (t, h), w in zip(parts, widths):
        shadow_text(img, (x, cy), t, fb if h else fr, YEL if h else (235, 235, 235), blur=4, alpha=150, anchor="lm")
        x += w


def bg_image(path, scrim=True):
    im = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    if scrim:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - 640) / 330) ** 2
        im *= (1 - 0.55 * np.exp(-d))[..., None]
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def issue_card(bg, n, total, tag, date_label, title1, title2, sub1, sub2, note=None):
    img = bg_image(bg)
    d = ImageDraw.Draw(img)
    # top bar: tag pill, date, page
    ft = font("Bold", 30)
    tw = d.textlength(tag, font=ft)
    d.rounded_rectangle([55, 52, 55 + tw + 48, 110], radius=29, fill=(18, 18, 18))
    d.text((55 + 24 + tw / 2, 81), tag, font=ft, fill=YEL, anchor="mm")
    d.text((55 + tw + 48 + 21, 81), date_label, font=font("Regular", 30), fill=WHITE, anchor="lm")
    d.text((1024, 81), f"{n}/{total}", font=font("Bold", 30), fill=WHITE, anchor="rm")
    # number circle
    d.ellipse([502, 379, 578, 455], fill=YEL)
    d.text((540, 417), str(n), font=font("Bold", 40), fill=DARK, anchor="mm")
    # title
    size = 92
    while size > 64 and max(ImageDraw.Draw(img).textlength(t, font=font("Black", size)) for t in (title1, title2)) > 900:
        size -= 2
    fT = font("Black", size)
    shadow_text(img, (540, 541), title1, fT, WHITE, anchor="mm", blur=7, alpha=190)
    shadow_text(img, (540, 650), title2, fT, WHITE, anchor="mm", blur=7, alpha=190)
    d = ImageDraw.Draw(img)
    w2 = d.textlength(title2, font=fT)
    d.rectangle([540 - w2 / 2 - 8, 691, 540 + w2 / 2 + 8, 704], fill=YEL)
    mixed_line(img, 771, sub1)
    mixed_line(img, 825, sub2)
    swipe(img, 1208)
    if note:
        ImageDraw.Draw(img).text((58, 1208), note, font=font("Regular", 22), fill=(185, 185, 185), anchor="lm")
    footer(img)
    return img


def footer(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1258, W, H], fill=YEL)
    fb = font("Bold", 28)
    d.text((58, 1305), "@kwangnam_re", font=fb, fill=DARK, anchor="lm")
    d.text((1022, 1305), "빌딩 매입·매각 상담 DM 또는 02-511-8177", font=fb, fill=DARK, anchor="rm")


def cover(bg, logo, date_label, items, t1="오늘의", t2="부동산 이슈 5"):
    img = bg_image(bg)
    lg = logo.resize((122, int(logo.height * 122 / logo.width)), Image.LANCZOS)
    img.paste(lg, (540 - lg.width // 2, 73), lg)
    d = ImageDraw.Draw(img)
    fp = font("Bold", 40)
    pw = d.textlength(date_label, font=fp)
    d.rounded_rectangle([65, 347, 65 + pw + 64, 428], radius=40, fill=YEL)
    d.text((65 + 32, 388), date_label, font=fp, fill=DARK, anchor="lm")
    fT = font("Black", 138)
    shadow_text(img, (62, 525), t1, fT, YEL, anchor="lm", blur=8, alpha=200)
    shadow_text(img, (62, 668), t2, fT, YEL, anchor="lm", blur=8, alpha=200)
    d = ImageDraw.Draw(img)
    y0, rh = 754, 89
    fn, fi = font("Bold", 38), font("Bold", 38)
    for i, text in enumerate(items):
        y = y0 + i * rh
        d.line([(65, y), (1015, y)], fill=(150, 150, 150), width=1)
        d.text((65, y + rh / 2), f"{i + 1:02d}", font=fn, fill=YEL, anchor="lm")
        shadow_text(img, (147, y + rh / 2), text, fi, WHITE, anchor="lm", blur=4, alpha=150)
        d = ImageDraw.Draw(img)
    d.line([(65, y0 + 5 * rh), (1015, y0 + 5 * rh)], fill=(150, 150, 150), width=1)
    swipe(img, 1277)
    return img


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    logo = logo_from_card(spec["logo_src"])
    logo.save(f"{out}/logo.png")
    cover(spec["cover_bg"], logo, spec["date_label"], [i["list"] for i in spec["issues"]], spec.get("cover_t1", "오늘의"), spec.get("cover_t2", "부동산 이슈 5")).save(f"{out}/01.png")
    for k, it in enumerate(spec["issues"], 1):
        issue_card(it["bg"], k, len(spec["issues"]), it["tag"], spec["date_label"], it["t1"], it["t2"],
                   [tuple(p) for p in it["s1"]], [tuple(p) for p in it["s2"]], spec.get("note")).save(f"{out}/{k + 1:02d}.png")
