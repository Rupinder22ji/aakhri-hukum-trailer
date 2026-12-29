#!/usr/bin/env python3
"""
AAKHRI HUKUM — Photorealistic Theatrical Plate Compositor & Thumbnail Builder
Builds consistent 1920x1080 cinematic composite plates and THUMBNAIL.png
strictly from our generated character references & scene plates so actor
faces, hairstyles, beards, and outfits remain 100% locked across every shot.
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = "/home/antigravity/AAKHRI_HUKUM_TRAILER"
PLATES = os.path.join(ROOT, "ALL_SCENE_CLIPS", "plates")
W, H = 1920, 1080

FONT_DEV_SERIF = "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Bold.ttf"
FONT_DEV_SANS = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
FONT_LAT_SERIF = "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf"
FONT_LAT_SANS = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"


def load_bgr(path):
    return cv2.imread(path, cv2.IMREAD_COLOR)


def fit_cover(img, tw=W, th=H):
    ih, iw = img.shape[:2]
    scale = max(tw / iw, th / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    res = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return res[y0 : y0 + th, x0 : x0 + tw]


def add_rain_layer(img, seed=1, intensity=0.32, angle=-14, length=58):
    rng = np.random.default_rng(seed)
    rain = np.zeros((H, W), dtype=np.float32)
    n_drops = int(720 * intensity * 2.2)
    xs = rng.integers(-100, W + 100, n_drops)
    ys = rng.integers(-100, H + 100, n_drops)
    dx = int(np.sin(np.deg2rad(angle)) * length)
    dy = int(np.cos(np.deg2rad(angle)) * length)
    for x, y in zip(xs, ys):
        b = float(rng.uniform(0.25, 0.95))
        th = 1 if rng.random() < 0.78 else 2
        cv2.line(rain, (int(x), int(y)), (int(x + dx), int(y + dy)), b, th, cv2.LINE_AA)
    rain = cv2.GaussianBlur(rain, (3, 3), 0.7)
    tint = np.array([210, 222, 238], dtype=np.float32) / 255.0
    out = img.astype(np.float32) + (rain[:, :, None] * intensity * 145.0) * tint
    return np.clip(out, 0, 255).astype(np.uint8)


def add_glow(img, cx, cy, rx, ry, color_bgr, strength=0.45):
    yy, xx = np.mgrid[0:H, 0:W]
    d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    g = np.exp(-d2 * 1.4).astype(np.float32)
    col = np.array(color_bgr, dtype=np.float32).reshape(1, 1, 3)
    out = img.astype(np.float32) + g[:, :, None] * col * strength
    return np.clip(out, 0, 255).astype(np.uint8)


def add_embers(img, seed=7, count=85, strength=1.0):
    rng = np.random.default_rng(seed)
    layer = np.zeros((H, W, 3), dtype=np.float32)
    for _ in range(count):
        x = int(rng.integers(0, W))
        y = int(rng.integers(int(H * 0.12), H))
        r = int(rng.choice([1, 2, 2, 3, 4]))
        b = float(rng.uniform(0.45, 1.0))
        col = (int(30 * b), int(rng.uniform(110, 195) * b), int(255 * b))
        cv2.circle(layer, (x, y), r, col, -1, cv2.LINE_AA)
    bloom = cv2.GaussianBlur(layer, (17, 17), 5.0)
    out = img.astype(np.float32) + (layer + bloom * 0.8) * strength
    return np.clip(out, 0, 255).astype(np.uint8)


def add_vignette(img, strength=0.52):
    yy, xx = np.mgrid[0:H, 0:W]
    nx = (xx - W * 0.5) / (W * 0.58)
    ny = (yy - H * 0.5) / (H * 0.62)
    r2 = np.clip(nx * nx + ny * ny, 0.0, 2.0)
    vig = np.clip(1.0 - strength * (r2 ** 1.35), 0.18, 1.0).astype(np.float32)
    return np.clip(img.astype(np.float32) * vig[:, :, None], 0, 255).astype(np.uint8)


def grade_teal_orange(img, cool=0.22, warm=0.18, contrast=1.12, sat=0.92):
    f = img.astype(np.float32) / 255.0
    f = np.clip((f - 0.48) * contrast + 0.48, 0.0, 1.0)
    lum = (0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2])[:, :, None]
    sh = np.clip(1.0 - lum * 1.9, 0.0, 1.0)
    hi = np.clip((lum - 0.42) * 1.8, 0.0, 1.0)
    f[:, :, 0] += sh[:, :, 0] * cool * 0.55 - hi[:, :, 0] * warm * 0.28
    f[:, :, 1] += sh[:, :, 0] * cool * 0.14 + hi[:, :, 0] * warm * 0.12
    f[:, :, 2] -= sh[:, :, 0] * cool * 0.22 - hi[:, :, 0] * warm * 0.42
    lum2 = (0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2])[:, :, None]
    f = lum2 + (f - lum2) * sat
    return np.clip(f * 255.0, 0, 255).astype(np.uint8)


def make_seamless_hero_canvas(hero_bgr, x_center=W * 0.50, hero_h=1180, bg_tint=(28, 42, 58)):
    """
    Seamlessly place full-resolution HERO_REFERENCE portrait onto a 1920x1080
    cinematic canvas by matching & feathering its natural dark studio slate backdrop
    with zero cutout halos, zero missing hair, and zero chopped shoulders.
    """
    ih, iw = hero_bgr.shape[:2]
    scale = hero_h / ih
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    fg = cv2.resize(hero_bgr, (nw, nh), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

    # Sample smooth slate edge color from top-left / top-right portrait corners
    edge_samples = np.concatenate([
        fg[:120, :50].reshape(-1, 3),
        fg[:120, -50:].reshape(-1, 3),
        fg[nh // 4 : nh // 2, :25].reshape(-1, 3),
        fg[nh // 4 : nh // 2, -25:].reshape(-1, 3),
    ], axis=0)
    slate = np.median(edge_samples, axis=0)

    # Build canvas initialized with smooth radial gradient matching slate backdrop
    yy, xx = np.mgrid[0:H, 0:W]
    rad = np.sqrt(((xx - x_center) / (W * 0.52)) ** 2 + ((yy - H * 0.44) / (H * 0.62)) ** 2)
    falloff = np.clip(1.0 - 0.55 * (rad ** 1.35), 0.22, 1.0)[:, :, None]
    base_col = np.array(bg_tint, dtype=np.float32).reshape(1, 1, 3) * 0.45 + slate.reshape(1, 1, 3) * 0.55
    canvas = base_col * falloff

    # Soft wide feathered horizontal & top edge mask so portrait dissolves naturally
    mx = np.ones((nh, nw), dtype=np.float32)
    fx = max(1, int(nw * 0.20))
    mx[:, :fx] = (np.linspace(0, 1, fx) ** 1.8)[None, :]
    mx[:, -fx:] = (np.linspace(1, 0, fx) ** 1.8)[None, :]
    # Keep bottom solid (jacket extends below frame) and soften very top edge slightly
    ft = max(1, int(nh * 0.08))
    my = np.ones((nh, nw), dtype=np.float32)
    my[:ft, :] = (np.linspace(0, 1, ft) ** 1.4)[:, None]
    mask = (mx * my)[:, :, None]

    # Position portrait centered at x_center, bottom slightly past frame edge
    x0 = int(x_center - nw // 2)
    y0 = int(H - nh + 40)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    cw = min(nw - sx0, W - dx0)
    ch = min(nh - sy0, H - dy0)
    if cw > 0 and ch > 0:
        m = mask[sy0 : sy0 + ch, sx0 : sx0 + cw]
        canvas[dy0 : dy0 + ch, dx0 : dx0 + cw] = (
            canvas[dy0 : dy0 + ch, dx0 : dx0 + cw] * (1.0 - m)
            + fg[sy0 : sy0 + ch, sx0 : sx0 + cw] * m
        )
    return np.clip(canvas, 0, 255).astype(np.uint8)


def screen_blend(base, top, strength=1.0):
    b = base.astype(np.float32) / 255.0
    t = (top.astype(np.float32) / 255.0) * strength
    out = 1.0 - (1.0 - b) * (1.0 - np.clip(t, 0.0, 1.0))
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


def build_all():
    print("[1/3] Loading character references and master cinema plates...")
    hero_bgr = load_bgr(os.path.join(ROOT, "HERO_REFERENCE.png"))
    p_haveli = fit_cover(load_bgr(os.path.join(PLATES, "plate_haveli_rain.png")))
    p_tower = fit_cover(load_bgr(os.path.join(PLATES, "plate_tower_night.png")))
    p_suv = fit_cover(load_bgr(os.path.join(PLATES, "plate_suv_rain.png")))
    p_rudra = fit_cover(load_bgr(os.path.join(PLATES, "plate_rudra_closeup.png")))

    print("[2/3] Compositing seamless theatrical 1920x1080 scene plates...")

    # 1) S08: Arjun Iconic Hero Entry Reveal (seamless dark rain + golden headlight bokeh flare)
    s08 = make_seamless_hero_canvas(hero_bgr, x_center=W * 0.50, hero_h=1160, bg_tint=(38, 30, 18))
    bokeh_suv = cv2.GaussianBlur(p_suv, (75, 75), 24.0)
    s08 = screen_blend(s08, bokeh_suv, strength=0.34)
    # Horizontal anamorphic headlight streak behind shoulders (masked away from center face)
    s08 = add_glow(s08, W * 0.18, H * 0.48, 380, 32, (95, 195, 255), strength=0.45)
    s08 = add_glow(s08, W * 0.82, H * 0.48, 380, 32, (95, 195, 255), strength=0.45)
    s08 = add_glow(s08, W * 0.80, H * 0.36, 360, 290, (70, 175, 255), strength=0.32)
    s08 = add_rain_layer(s08, seed=8, intensity=0.44, angle=-12, length=62)
    s08 = add_vignette(grade_teal_orange(s08, cool=0.22, warm=0.18, contrast=1.12, sat=0.92), 0.54)
    cv2.imwrite(os.path.join(PLATES, "comp_arjun_hero_reveal.png"), s08)

    # 2) S10: Arjun Emotional Family Story (soft amber window glow vs deep cool night rain)
    s10 = make_seamless_hero_canvas(hero_bgr, x_center=W * 0.58, hero_h=1230, bg_tint=(42, 32, 20))
    bokeh_hav = cv2.GaussianBlur(p_haveli, (85, 85), 26.0)
    s10 = screen_blend(s10, bokeh_hav, strength=0.28)
    s10 = add_glow(s10, W * 0.20, H * 0.38, 420, 360, (55, 155, 255), strength=0.48)
    s10 = add_rain_layer(s10, seed=10, intensity=0.24, angle=-6, length=46)
    s10 = add_vignette(grade_teal_orange(s10, cool=0.28, warm=0.26, contrast=1.08, sat=0.82), 0.64)
    cv2.imwrite(os.path.join(PLATES, "comp_arjun_emotional.png"), s10)

    # 3) S11: Arjun Action Warehouse (steel-blue storm + diagonal warm industrial sparks)
    s11 = make_seamless_hero_canvas(hero_bgr, x_center=W * 0.40, hero_h=1180, bg_tint=(36, 26, 16))
    bokeh_twr = cv2.GaussianBlur(p_tower, (65, 65), 20.0)
    s11 = screen_blend(s11, bokeh_twr, strength=0.38)
    s11 = add_glow(s11, W * 0.80, H * 0.60, 480, 340, (35, 130, 255), strength=0.48)
    s11 = add_embers(s11, seed=11, count=105, strength=0.95)
    s11 = add_rain_layer(s11, seed=12, intensity=0.36, angle=-18, length=68)
    s11 = add_vignette(grade_teal_orange(s11, cool=0.24, warm=0.26, contrast=1.18, sat=0.95), 0.56)
    cv2.imwrite(os.path.join(PLATES, "comp_arjun_action.png"), s11)

    # 4) S14/S15: Hero vs Villain EPIC SPLIT-SCREEN FACE-OFF (100% seamless!)
    left_comp = make_seamless_hero_canvas(hero_bgr, x_center=W * 0.27, hero_h=1210, bg_tint=(50, 34, 16))
    left_comp = add_glow(left_comp, W * 0.08, H * 0.35, 360, 360, (255, 185, 95), strength=0.26)
    left_comp = grade_teal_orange(left_comp, cool=0.36, warm=0.06, contrast=1.15, sat=0.88)

    rudra_crop = p_rudra[:, int(W * 0.14) : int(W * 0.86)]
    rudra_r = cv2.resize(rudra_crop, (int(W * 0.72), H), interpolation=cv2.INTER_LANCZOS4)
    right_comp = np.zeros((H, W, 3), dtype=np.uint8)
    right_comp[:, W - rudra_r.shape[1] :] = rudra_r
    right_comp = grade_teal_orange(right_comp, cool=0.06, warm=0.36, contrast=1.16, sat=0.94)

    yy, xx = np.mgrid[0:H, 0:W]
    seam_x = W * 0.50 + (yy - H * 0.5) * -0.14
    mask_right = np.clip((xx - seam_x + 42.0) / 84.0, 0.0, 1.0)[:, :, None]
    faceoff = left_comp.astype(np.float32) * (1.0 - mask_right) + right_comp.astype(np.float32) * mask_right
    seam_glow = np.exp(-((xx - seam_x) / 16.0) ** 2).astype(np.float32)
    seam_core = np.exp(-((xx - seam_x) / 2.2) ** 2).astype(np.float32)
    faceoff += seam_glow[:, :, None] * np.array([255, 205, 140]) * 0.38
    faceoff += seam_core[:, :, None] * np.array([255, 248, 232]) * 0.58
    faceoff = add_rain_layer(np.clip(faceoff, 0, 255).astype(np.uint8), seed=15, intensity=0.36, angle=-14, length=62)
    faceoff = add_vignette(faceoff, 0.46)
    cv2.imwrite(os.path.join(PLATES, "comp_faceoff_split.png"), faceoff)

    # 5) S16/S18: Arjun Climax Firestorm Mass Action Plate (seamless atmospheric fire glow!)
    s16 = make_seamless_hero_canvas(hero_bgr, x_center=W * 0.50, hero_h=1150, bg_tint=(22, 18, 24))
    fire_bg = np.zeros((H, W, 3), dtype=np.uint8)
    fire_bg = add_glow(fire_bg, W * 0.22, H * 0.62, 560, 420, (22, 118, 255), strength=0.92)
    fire_bg = add_glow(fire_bg, W * 0.80, H * 0.58, 560, 420, (22, 128, 255), strength=0.96)
    fire_bg = add_glow(fire_bg, W * 0.50, H * 0.85, 620, 240, (60, 175, 255), strength=0.55)
    s16 = screen_blend(s16, fire_bg, strength=0.72)
    s16 = add_embers(s16, seed=16, count=185, strength=1.18)
    s16 = add_rain_layer(s16, seed=17, intensity=0.36, angle=-10, length=56)
    s16 = add_vignette(grade_teal_orange(s16, cool=0.14, warm=0.34, contrast=1.18, sat=1.06), 0.56)
    cv2.imwrite(os.path.join(PLATES, "comp_arjun_climax_fire.png"), s16)

    # 6) S19: Arjun Signature Monologue Ultra-Tight Close-Up (split amber/blue chiaroscuro)
    s19 = make_seamless_hero_canvas(hero_bgr, x_center=W * 0.50, hero_h=1420, bg_tint=(28, 24, 24))
    side_glow = np.zeros((H, W, 3), dtype=np.uint8)
    side_glow = add_glow(side_glow, W * 0.88, H * 0.42, 460, 440, (28, 130, 255), strength=0.72)
    side_glow = add_glow(side_glow, W * 0.12, H * 0.36, 420, 400, (215, 145, 70), strength=0.45)
    s19 = screen_blend(s19, side_glow, strength=0.68)
    s19 = add_embers(s19, seed=19, count=72, strength=0.82)
    s19 = add_rain_layer(s19, seed=20, intensity=0.36, angle=-12, length=60)
    s19 = add_vignette(grade_teal_orange(s19, cool=0.22, warm=0.24, contrast=1.16, sat=0.92), 0.62)
    cv2.imwrite(os.path.join(PLATES, "comp_arjun_monologue.png"), s19)

    print("[3/3] Building theatrical THUMBNAIL.png (1920x1080) with dual-script typography...")
    thumb = faceoff.copy()
    yy = np.linspace(0, 1, H)[:, None]
    grad = np.clip((yy - 0.50) / 0.50, 0.0, 1.0) ** 1.32
    thumb = np.clip(thumb.astype(np.float32) * (1.0 - 0.86 * grad[:, :, None]), 0, 255).astype(np.uint8)
    thumb = add_embers(thumb, seed=99, count=140, strength=1.10)

    pil = Image.fromarray(cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB)).convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_dev = ImageFont.truetype(FONT_DEV_SERIF, 138)
    f_eng = ImageFont.truetype(FONT_LAT_SERIF, 72)
    f_tag_hi = ImageFont.truetype(FONT_DEV_SANS, 34)
    f_tag_en = ImageFont.truetype(FONT_LAT_SANS, 25)
    f_badge = ImageFont.truetype(FONT_LAT_SANS, 27)

    # Main Hindi title with warm fiery halo
    txt_dev = "आख़िरी हुक्म"
    bb = draw.textbbox((0, 0), txt_dev, font=f_dev)
    tw = bb[2] - bb[0]
    tx = (W - tw) // 2
    ty = 648
    g_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g_img)
    gd.text((tx, ty), txt_dev, font=f_dev, fill=(255, 118, 20, 195))
    overlay.alpha_composite(g_img.filter(ImageFilter.GaussianBlur(22)))
    draw.text((tx + 4, ty + 6), txt_dev, font=f_dev, fill=(0, 0, 0, 225))
    draw.text((tx, ty), txt_dev, font=f_dev, fill=(255, 218, 132, 255))

    # Gold divider rule
    draw.rectangle([W // 2 - 230, 826, W // 2 + 230, 829], fill=(238, 178, 72, 235))

    # Spaced English title
    eng = "AAKHRI HUKUM"
    trk = 18
    widths = [draw.textbbox((0, 0), ch, font=f_eng)[2] for ch in eng]
    x = (W - (sum(widths) + trk * (len(eng) - 1))) // 2
    for ch, cw in zip(eng, widths):
        draw.text((x + 3, 849), ch, font=f_eng, fill=(0, 0, 0, 220))
        draw.text((x, 845), ch, font=f_eng, fill=(255, 245, 218, 255))
        x += cw + trk

    # Dual-script tagline (separate Devanagari & Latin fonts -> ZERO tofu boxes!)
    hi_part = "सत्य नहीं झुकता"
    sep_part = "   •   "
    en_part = "OFFICIAL THEATRICAL TRAILER"
    w_hi = draw.textbbox((0, 0), hi_part, font=f_tag_hi)[2]
    w_sep = draw.textbbox((0, 0), sep_part, font=f_tag_en)[2]
    w_en = draw.textbbox((0, 0), en_part, font=f_tag_en)[2]
    tx0 = (W - (w_hi + w_sep + w_en)) // 2
    draw.text((tx0, 944), hi_part, font=f_tag_hi, fill=(242, 206, 128, 245))
    draw.text((tx0 + w_hi, 950), sep_part, font=f_tag_en, fill=(238, 178, 72, 235))
    draw.text((tx0 + w_hi + w_sep, 950), en_part, font=f_tag_en, fill=(216, 224, 236, 240))

    # Top-left clean "COMING SOON" pill
    bx0, by0, bx1, by1 = 56, 48, 336, 100
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(16, 20, 28, 205), outline=(238, 178, 72, 225), width=2)
    draw.text((bx0 + 36, by0 + 12), "COMING SOON", font=f_badge, fill=(255, 220, 140, 255))

    pil = Image.alpha_composite(pil, overlay)
    thumb_out = os.path.join(ROOT, "THUMBNAIL.png")
    pil.convert("RGB").save(thumb_out, quality=98)
    print(f"  Saved {thumb_out} and 6 seamless composite 1920x1080 plates.")


if __name__ == "__main__":
    build_all()
