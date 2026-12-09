#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""마이도 QR 메뉴판 — QR 코드 + 인쇄용 테이블 카드 생성."""
import os
import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image, ImageDraw, ImageFont, ImageFilter

URL = "https://arisu7842-png.github.io/maido-menu/"
OUT_DIR = "/workspace/downloads"
QR_PATH = os.path.join(OUT_DIR, "maido_qr_menu_code.png")
CARD_PATH = os.path.join(OUT_DIR, "maido_qr_table_card.png")

F_SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf"
F_SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
F_SANS_B = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.otf"
if not os.path.exists(F_SANS_B):
    F_SANS_B = F_SANS

GOLD = (200, 160, 84)
GOLD_BRIGHT = (238, 207, 130)
GOLD_DIM = (150, 118, 62)
TEXT = (248, 242, 232)
SUB = (196, 178, 156)
FAINT = (140, 122, 102)


# ---------------------------------------------------------------- QR
def make_qr():
    qr = qrcode.QRCode(version=None, error_correction=ERROR_CORRECT_H,
                       box_size=24, border=3)
    qr.add_data(URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color=(17, 13, 10), back_color="white").convert("RGB")
    os.makedirs(OUT_DIR, exist_ok=True)
    img.save(QR_PATH)
    print("QR", img.size, "modules", qr.modules_count, QR_PATH)
    return img


# ---------------------------------------------------------------- helpers
def font(path, size):
    return ImageFont.truetype(path, int(round(size)))


def tracked(d, s, f, fill, cx=None, left=None, y=0, tracking=0):
    widths = [d.textlength(c, font=f) for c in s]
    total = sum(widths) + tracking * max(0, len(s) - 1)
    x = (cx - total / 2) if cx is not None else left
    for c, w in zip(s, widths):
        d.text((x, y), c, font=f, fill=fill)
        x += w + tracking
    return total


def pastel_background(W, H):
    img = Image.new("RGB", (W, H), (10, 8, 7))
    d = ImageDraw.Draw(img)
    top, bot = (30, 23, 17), (9, 8, 7)
    for yy in range(H):
        t = yy / H
        c = tuple(int(top[i] + (bot[i] - top[i]) * (t ** 0.85)) for i in range(3))
        d.line([(0, yy), (W, yy)], fill=c)
    # warm glow behind the QR
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gx, gy, r = W // 2, int(H * 0.42), int(W * 0.62)
    for i in range(60, 0, -1):
        rr = int(r * i / 60)
        gd.ellipse([gx - rr, gy - rr, gx + rr, gy + rr],
                   fill=int(26 * (1 - i / 60) ** 1.4) + 1)
    warm = Image.new("RGB", (W, H), (128, 82, 38))
    img = Image.composite(warm, img, glow.filter(ImageFilter.GaussianBlur(30)))
    noise = Image.effect_noise((W, H), 9).convert("L")
    img = Image.blend(img, Image.merge("RGB", (noise, noise, noise)), 0.025)
    return img, ImageDraw.Draw(img)


def rounded_panel(img, box, radius, fill):
    x0, y0, x1, y1 = box
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(box, radius=radius, fill=fill)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- card
def make_card(qr_img):
    W, H = 1240, 1754          # A4 / 150dpi 세로 — A6로 축소 인쇄해도 선명
    img, d = pastel_background(W, H)

    # 프레임
    M = 46
    d.rectangle([M, M, W - M, H - M], outline=(78, 60, 42), width=2)
    CA = 46
    for (ax, ay, dx, dy) in [(M, M, 1, 1), (W - M, M, -1, 1), (M, H - M, 1, -1), (W - M, H - M, -1, -1)]:
        d.line([(ax, ay), (ax + dx * CA, ay)], fill=GOLD_DIM, width=3)
        d.line([(ax, ay), (ax, ay + dy * CA)], fill=GOLD_DIM, width=3)

    cx = W // 2
    # 상단 표기
    tracked(d, "I Z A K A Y A   ·   J E J U", font(F_SANS, 19), FAINT, cx=cx, y=112, tracking=1.2)
    tracked(d, "MAIDO", font(F_SERIF, 96), GOLD_BRIGHT, cx=cx, y=148, tracking=16)
    tracked(d, "마이도 ・ まいど", font(F_SANS, 27), (214, 186, 132), cx=cx, y=268, tracking=6)

    # 골드 라인 + 다이아몬드
    ly = 330
    d.line([(cx - 150, ly), (cx - 18, ly)], fill=GOLD_DIM, width=2)
    d.line([(cx + 18, ly), (cx + 150, ly)], fill=GOLD_DIM, width=2)
    d.polygon([(cx, ly - 9), (cx + 9, ly), (cx, ly + 9), (cx - 9, ly)], outline=GOLD, width=2)

    # QR 패널
    qr_target = 660
    qr = qr_img.resize((qr_target, qr_target), Image.LANCZOS)
    pad = 34
    panel_w = qr_target + pad * 2
    px0, py0 = cx - panel_w // 2, 380
    img = rounded_panel(img, (px0, py0, px0 + panel_w, py0 + panel_w),
                        26, (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    img.paste(qr, (px0 + pad, py0 + pad))

    # QR 아래 문구
    y = py0 + panel_w + 54
    tracked(d, "SCAN FOR MENU", font(F_SANS_B, 22), GOLD, cx=cx, y=y, tracking=3.4)
    tracked(d, "MENU  ·  メニュー  ·  菜单  ·  메뉴", font(F_SANS, 40), TEXT, cx=cx, y=y + 44, tracking=1.6)
    tracked(d, "English  ·  日本語  ·  中文  ·  한국어", font(F_SANS, 27), SUB, cx=cx, y=y + 106, tracking=1.2)

    # 안내 문구 두 줄
    tracked(d, "휴대폰 카메라로 QR을 비춰 주세요", font(F_SANS, 22), FAINT, cx=cx, y=y + 160, tracking=1.0)
    tracked(d, "Please scan the code with your phone camera", font(F_SANS, 21), FAINT, cx=cx, y=y + 194, tracking=0.4)

    # 하단 매장 정보
    fy = 1436
    d.line([(cx - 210, fy), (cx + 210, fy)], fill=(96, 74, 48), width=2)
    d.polygon([(cx, fy - 7), (cx + 7, fy), (cx, fy + 7), (cx - 7, fy)], fill=GOLD)
    tracked(d, "화–토 18:00–01:30  ·  일 18:00–00:30  ·  월 휴무", font(F_SANS, 20), SUB, cx=cx, y=fy + 24, tracking=0.6)
    tracked(d, "제주시 은남2길 35 1층", font(F_SANS, 26), TEXT, cx=cx, y=fy + 62, tracking=1.6)
    tracked(d, "064 – 747 – 7972", font(F_SANS, 21), GOLD_DIM, cx=cx, y=fy + 104, tracking=2.2)

    img.save(CARD_PATH, optimize=True)
    print("CARD", img.size, CARD_PATH)


if __name__ == "__main__":
    qr = make_qr()
    make_card(qr)
