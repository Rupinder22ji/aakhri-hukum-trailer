#!/usr/bin/env python3
"""
AAKHRI HUKUM — Theatrical 120.000s Video Renderer & Editor
Produces:
  - 19 individual 1920x1080 24 FPS MP4 scene clips inside ALL_SCENE_CLIPS/
  - Animated Beat 9 Title Reveal & Coming Soon sequence (T01-T03)
  - Accurate Devanagari + English theatrical subtitle PNG overlays (via Pillow/raqm)
  - Final assembled, color-graded, audio-synced FINAL_TRAILER.mp4 (exact 120.000s / 2880 frames)
"""
import os
import subprocess
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = "/home/antigravity/AAKHRI_HUKUM_TRAILER"
CLIPS_DIR = os.path.join(ROOT, "ALL_SCENE_CLIPS")
PLATES_DIR = os.path.join(CLIPS_DIR, "plates")
SUBS_DIR = os.path.join(ROOT, "subtitles")
os.makedirs(SUBS_DIR, exist_ok=True)

W, H = 1920, 1080
FPS = 24
TOTAL_FRAMES = 2880  # Exactly 120.000 seconds

FONT_DEV_SERIF = "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Bold.ttf"
FONT_DEV_SANS = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
FONT_LAT_SERIF = "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf"
FONT_LAT_SANS = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"

# Exact 120.000s Shot Timeline (sum of durations = 120.000s = 2880 frames)
# (clip_name, plate_file, duration_s, camera_cfg, fx_cfg)
SHOTS = [
    # Beat 1: 00:00.0 - 00:10.0 | Mysterious Punjab Opening
    ("S01_punjab_opening_mist.mp4", "plate_haveli_rain.png", 5.5,
     dict(z0=1.02, z1=1.16, cx0=0.50, cy0=0.45, cx1=0.48, cy1=0.50, shake=0.0),
     dict(rain=0.55, fog=0.45, embers=0, lightning=[0.5], flare=0.0, grade="noir_blue", fin=0.7, fout=0.0)),
    ("S02_haveli_gate_caution.mp4", "plate_haveli_rain.png", 4.5,
     dict(z0=1.32, z1=1.52, cx0=0.55, cy0=0.63, cx1=0.46, cy1=0.58, shake=0.8),
     dict(rain=0.62, fog=0.25, embers=0, lightning=[], flare=0.0, grade="noir_amber", fin=0.0, fout=0.0)),

    # Beat 2: 00:10.0 - 00:22.0 | Villain Introduction (Rudra Singh)
    ("S03_rudra_tower_storm.mp4", "plate_tower_night.png", 4.0,
     dict(z0=1.04, z1=1.22, cx0=0.50, cy0=0.62, cx1=0.50, cy1=0.38, shake=0.0),
     dict(rain=0.68, fog=0.22, embers=0, lightning=[0.3, 2.2], flare=0.18, grade="noir_blue", fin=0.0, fout=0.0)),
    ("S04_rudra_office_silhouette.mp4", "plate_rudra_office.png", 4.0,
     dict(z0=1.03, z1=1.14, cx0=0.44, cy0=0.48, cx1=0.54, cy1=0.46, shake=0.0),
     dict(rain=0.12, fog=0.08, embers=0, lightning=[], flare=0.08, grade="amber_dark", fin=0.0, fout=0.0)),
    ("S05_rudra_closeup_smirk.mp4", "plate_rudra_closeup.png", 4.0,
     dict(z0=1.04, z1=1.22, cx0=0.50, cy0=0.44, cx1=0.50, cy1=0.38, shake=0.0),
     dict(rain=0.10, fog=0.05, embers=0, lightning=[0.05], flare=0.10, grade="amber_dark", fin=0.0, fout=0.0)),

    # Beat 3: 00:22.0 - 00:35.0 | Hero Entry (Arjun Rathore)
    ("S06_suv_arrival_rain.mp4", "plate_suv_rain.png", 4.0,
     dict(z0=1.02, z1=1.18, cx0=0.54, cy0=0.52, cx1=0.44, cy1=0.50, shake=1.2),
     dict(rain=0.72, fog=0.40, embers=0, lightning=[], flare=0.55, grade="noir_blue", fin=0.0, fout=0.0)),
    ("S07_arjun_boots_splash.mp4", "plate_boots_splash.png", 4.0,
     dict(z0=1.04, z1=1.24, cx0=0.48, cy0=0.56, cx1=0.50, cy1=0.50, shake=2.0),
     dict(rain=0.78, fog=0.30, embers=0, lightning=[3.8], flare=0.35, grade="noir_amber", fin=0.0, fout=0.0)),
    ("S08_arjun_hero_reveal.mp4", "comp_arjun_hero_reveal.png", 5.0,
     dict(z0=1.00, z1=1.16, cx0=0.50, cy0=0.44, cx1=0.50, cy1=0.37, shake=1.5),
     dict(rain=0.58, fog=0.28, embers=20, lightning=[0.05], flare=0.42, grade="hero_gold", fin=0.0, fout=0.0)),

    # Beat 4: 00:35.0 - 00:48.0 | Emotional Family Story
    ("S09_brother_memory_haveli.mp4", "plate_haveli_rain.png", 6.5,
     dict(z0=1.18, z1=1.05, cx0=0.40, cy0=0.38, cx1=0.48, cy1=0.46, shake=0.0),
     dict(rain=0.30, fog=0.32, embers=0, lightning=[], flare=0.08, grade="emotional_warm", fin=0.0, fout=0.0)),
    ("S10_arjun_grief_resolve.mp4", "comp_arjun_emotional.png", 6.5,
     dict(z0=1.00, z1=1.15, cx0=0.56, cy0=0.43, cx1=0.58, cy1=0.36, shake=0.0),
     dict(rain=0.24, fog=0.14, embers=0, lightning=[], flare=0.12, grade="emotional_warm", fin=0.0, fout=0.0)),

    # Beat 5: 00:48.0 - 01:02.0 | Action Montage (Escalation)
    ("S11_warehouse_infiltration.mp4", "comp_arjun_action.png", 4.5,
     dict(z0=1.02, z1=1.22, cx0=0.42, cy0=0.46, cx1=0.40, cy1=0.38, shake=3.5),
     dict(rain=0.45, fog=0.20, embers=55, lightning=[0.08], flare=0.28, grade="action_hot", fin=0.0, fout=0.0)),
    ("S12_suv_highway_chase.mp4", "plate_suv_rain.png", 5.0,
     dict(z0=1.18, z1=1.42, cx0=0.38, cy0=0.54, cx1=0.52, cy1=0.48, shake=5.5),
     dict(rain=0.82, fog=0.24, embers=18, lightning=[0.6, 2.8], flare=0.65, grade="action_strobe", fin=0.0, fout=0.0)),
    ("S13_corridor_impact_cut.mp4", "plate_boots_splash.png", 4.5,
     dict(z0=1.22, z1=1.44, cx0=0.52, cy0=0.58, cx1=0.46, cy1=0.50, shake=6.0),
     dict(rain=0.74, fog=0.22, embers=45, lightning=[0.1], flare=0.36, grade="action_hot", fin=0.0, fout=0.0)),

    # Beat 6: 01:02.0 - 01:15.0 | Hero and Villain Face-Off
    ("S14_faceoff_split_wide.mp4", "comp_faceoff_split.png", 5.5,
     dict(z0=1.00, z1=1.10, cx0=0.50, cy0=0.46, cx1=0.50, cy1=0.42, shake=0.6),
     dict(rain=0.55, fog=0.22, embers=25, lightning=[0.1], flare=0.20, grade="faceoff", fin=0.0, fout=0.0)),
    ("S15_faceoff_tension_push.mp4", "plate_rudra_closeup.png", 3.5,
     dict(z0=1.20, z1=1.38, cx0=0.50, cy0=0.40, cx1=0.50, cy1=0.36, shake=0.8),
     dict(rain=0.20, fog=0.10, embers=10, lightning=[0.2], flare=0.12, grade="amber_dark", fin=0.0, fout=0.0)),
    ("S15b_faceoff_arjun_lock.mp4", "comp_arjun_hero_reveal.png", 4.0,
     dict(z0=1.18, z1=1.36, cx0=0.50, cy0=0.39, cx1=0.50, cy1=0.34, shake=1.2),
     dict(rain=0.62, fog=0.22, embers=30, lightning=[3.6], flare=0.30, grade="noir_blue", fin=0.0, fout=0.0)),

    # Beat 7: 01:15.0 - 01:32.0 | Mass Action Montage Climax
    ("S16_climax_fire_stunt.mp4", "comp_arjun_climax_fire.png", 5.5,
     dict(z0=1.02, z1=1.24, cx0=0.50, cy0=0.45, cx1=0.50, cy1=0.37, shake=5.2),
     dict(rain=0.48, fog=0.22, embers=135, lightning=[0.04], flare=0.60, grade="climax_fire", fin=0.0, fout=0.0)),
    ("S17_tower_searchlight_storm.mp4", "plate_tower_night.png", 5.5,
     dict(z0=1.20, z1=1.44, cx0=0.48, cy0=0.34, cx1=0.52, cy1=0.46, shake=4.2),
     dict(rain=0.85, fog=0.28, embers=40, lightning=[0.5, 2.4, 4.1], flare=0.45, grade="action_strobe", fin=0.0, fout=0.0)),
    ("S18_mass_climax_stand.mp4", "comp_arjun_climax_fire.png", 6.0,
     dict(z0=1.16, z1=1.36, cx0=0.50, cy0=0.40, cx1=0.50, cy1=0.35, shake=4.6),
     dict(rain=0.55, fog=0.26, embers=155, lightning=[0.1, 3.0], flare=0.55, grade="climax_fire", fin=0.0, fout=0.0)),

    # Beat 8: 01:32.0 - 01:45.0 | Hero's Powerful Dialogue
    ("S19_arjun_final_dialogue.mp4", "comp_arjun_monologue.png", 13.0,
     dict(z0=1.00, z1=1.20, cx0=0.50, cy0=0.42, cx1=0.50, cy1=0.34, shake=0.5),
     dict(rain=0.42, fog=0.16, embers=42, lightning=[], flare=0.22, grade="hero_gold", fin=0.0, fout=0.55)),
]

# Verify sum = 105.0s (leaving 15.0s for Beat 9 Title Reveal = 120.000s total!)
assert abs(sum(s[2] for s in SHOTS) - 105.0) < 1e-6, "SHOTS must total 105.0s"

# Subtitle cues: (start_s, end_s, hindi_text, english_text)
SUBTITLES = [
    (1.0, 8.0, "पंजाब की इस ख़ामोश धरती पर, आज भी हर साया किसी ग़ायब सच की गवाही देता है।",
     "On this silent soil of Punjab, every shadow still bears witness to a missing truth."),
    (13.2, 19.2, "यहाँ क़ानून काग़ज़ों में रहता है, और हुक्म, मेरी ख़ामोशी से चलता है।",
     "Here, the law lives on paper, and command runs on my silence."),
    (22.3, 27.6, "पर जब वो लौटता है, तो खेल नियम से नहीं, हिसाब से होता है।",
     "But when he returns, the game isn't played by rules — it's played by reckoning."),
    (35.5, 44.2, "मेरा भाई सिर्फ़ एक नाम नहीं था, वो मेरी ज़िंदगी की आख़िरी उम्मीद था। और अब, कोई बच कर नहीं जाएगा।",
     "My brother wasn't just a name, he was my last hope. And now, no one escapes."),
    (48.5, 54.0, "एक नाम। एक नेटवर्क। और एक ज़िद, जो अब नहीं रुकेगी।",
     "One name. One network. And one vow that will never stop now."),
    (62.4, 66.6, "अर्जुन राठौर, तुमने ग़लत दरवाज़ा खटखटाया है।",
     "Arjun Rathore, you have knocked on the wrong door."),
    (68.6, 72.7, "मैं दरवाज़ा खटखटाने नहीं, तोड़ने आया हूँ।",
     "I didn't come to knock on the door — I came to break it down."),
    (93.0, 100.8, "जब सब कुछ छीन लिया जाए, तो इंसान फ़ैसला नहीं लेता। वो आख़िरी हुक्म सुनाता है।",
     "When everything is taken away, a man doesn't decide. He delivers the final order."),
]


def load_fit_plate(filename):
    path = os.path.join(PLATES_DIR, filename)
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Missing plate: {path}")
    # Upscale slightly larger than 1920x1080 so zoom crops stay super sharp
    tw, th = 2240, 1260
    ih, iw = img.shape[:2]
    scale = max(tw / iw, th / ih)
    res = cv2.resize(img, (int(round(iw * scale)), int(round(ih * scale))), interpolation=cv2.INTER_LANCZOS4)
    x0 = (res.shape[1] - tw) // 2
    y0 = (res.shape[0] - th) // 2
    return res[y0 : y0 + th, x0 : x0 + tw]


def crop_camera(plate, zoom, cx, cy, sx=0.0, sy=0.0):
    ph, pw = plate.shape[:2]
    cw = W / zoom
    ch = H / zoom
    # Ensure window stays within plate dimensions
    cw = min(cw, pw - 4)
    ch = min(ch, ph - 4)
    x_center = np.clip(cx * pw + sx, cw * 0.5 + 1, pw - cw * 0.5 - 1)
    y_center = np.clip(cy * ph + sy, ch * 0.5 + 1, ph - ch * 0.5 - 1)
    x0 = x_center - cw * 0.5
    y0 = y_center - ch * 0.5
    src = np.float32([[x0, y0], [x0 + cw, y0], [x0, y0 + ch]])
    dst = np.float32([[0, 0], [W, 0], [0, H]])
    M = cv2.getAffineTransform(src, dst)
    return cv2.warpAffine(plate, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def build_vignette_mask():
    yy, xx = np.mgrid[0:H, 0:W]
    nx = (xx - W * 0.5) / (W * 0.58)
    ny = (yy - H * 0.5) / (H * 0.62)
    r2 = np.clip(nx * nx + ny * ny, 0.0, 2.0)
    return np.clip(1.0 - 0.44 * (r2 ** 1.4), 0.25, 1.0).astype(np.float32)[:, :, None]


VIG_MASK = build_vignette_mask()


def build_fog_bank(seed=1):
    rng = np.random.default_rng(seed)
    small = rng.uniform(0, 1, (36, 64)).astype(np.float32)
    fog = cv2.resize(small, (W * 2, H), interpolation=cv2.INTER_CUBIC)
    fog = cv2.GaussianBlur(fog, (95, 95), 28.0)
    # Stronger fog lower third
    yy = np.linspace(0.18, 1.0, H, dtype=np.float32)[:, None]
    fog *= yy
    return fog


FOG_TEX = build_fog_bank(42)


def make_rain_sprite(seed=5, angle=-14, length=52, n_drops=260):
    rng = np.random.default_rng(seed)
    canvas = np.zeros((H, W), dtype=np.uint8)
    dx = int(np.sin(np.deg2rad(angle)) * length)
    dy = int(np.cos(np.deg2rad(angle)) * length)
    for _ in range(n_drops):
        x = int(rng.integers(0, W))
        y = int(rng.integers(0, H))
        val = int(rng.integers(85, 235))
        th = 1 if rng.random() < 0.78 else 2
        cv2.line(canvas, (x, y), (x + dx, y + dy), val, th, cv2.LINE_AA)
    return canvas


RAIN_A = make_rain_sprite(11, -13, 56, 260)
RAIN_B = make_rain_sprite(29, -15, 34, 340)


def make_ember_particles(count, seed=7):
    rng = np.random.default_rng(seed)
    return [
        (
            float(rng.uniform(0, W)),
            float(rng.uniform(0, H)),
            float(rng.uniform(55, 195)),   # upward speed px/s
            float(rng.uniform(-42, 48)),   # horizontal drift px/s
            int(rng.choice([1, 2, 2, 3, 4])),
            float(rng.uniform(0.45, 1.0)),
            float(rng.uniform(0, 2 * math.pi)),
        )
        for _ in range(count)
    ]


def apply_grade(frame, grade_name, t_abs):
    f = frame.astype(np.float32)
    if grade_name == "noir_blue":
        f[:, :, 0] *= 1.09
        f[:, :, 1] *= 0.99
        f[:, :, 2] *= 0.90
    elif grade_name == "noir_amber":
        f[:, :, 0] *= 0.94
        f[:, :, 1] *= 1.01
        f[:, :, 2] *= 1.08
    elif grade_name == "amber_dark":
        f = (f - 120.0) * 1.12 + 112.0
        f[:, :, 0] *= 0.88
        f[:, :, 2] *= 1.11
    elif grade_name == "hero_gold":
        f = (f - 124.0) * 1.10 + 120.0
        f[:, :, 0] *= 0.96
        f[:, :, 2] *= 1.06
    elif grade_name == "emotional_warm":
        f = (f - 128.0) * 1.03 + 124.0
        f[:, :, 0] *= 0.94
        f[:, :, 1] *= 0.99
        f[:, :, 2] *= 1.08
    elif grade_name == "action_hot":
        f = (f - 126.0) * 1.16 + 120.0
        f[:, :, 2] *= 1.12
    elif grade_name == "action_strobe":
        f = (f - 122.0) * 1.18 + 118.0
        # Subtle red/blue police reflection pulse on alternate edges
        pulse = math.sin(t_abs * 14.0)
        if pulse > 0.35:
            f[:, : W // 2, 2] += 18.0 * (pulse - 0.35)
        elif pulse < -0.35:
            f[:, W // 2 :, 0] += 22.0 * (-pulse - 0.35)
    elif grade_name == "climax_fire":
        f = (f - 122.0) * 1.15 + 118.0
        f[:, :, 0] *= 0.92
        f[:, :, 1] *= 1.02
        f[:, :, 2] *= 1.14
    elif grade_name == "faceoff":
        f = (f - 124.0) * 1.12 + 120.0
    f *= VIG_MASK
    return np.clip(f, 0, 255).astype(np.uint8)


def open_ffmpeg_writer(out_path):
    return subprocess.Popen(
        [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgr24",
            "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            out_path,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def clip_is_valid(path, expected_dur):
    if not os.path.exists(path) or os.path.getsize(path) < 100_000:
        return False
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return abs(float(out) - expected_dur) < 0.08
    except Exception:
        return False


def render_scene_clip(idx, shot, t_global_start):
    name, plate_file, dur_s, cam, fx = shot
    n_frames = int(round(dur_s * FPS))
    out_path = os.path.join(CLIPS_DIR, name)
    if clip_is_valid(out_path, dur_s):
        print(f"  [RESUME] Valid clip exists: {name} ({dur_s:.1f}s)", flush=True)
        return out_path, n_frames
    plate = load_fit_plate(plate_file)
    embers = make_ember_particles(fx["embers"], seed=100 + idx) if fx["embers"] > 0 else []
    rng = np.random.default_rng(500 + idx)

    proc = open_ffmpeg_writer(out_path)
    for fi in range(n_frames):
        u = fi / max(1, n_frames - 1)
        # Smooth ease-in-out for cinematic camera glides
        eu = 0.5 - 0.5 * math.cos(math.pi * u)
        t_local = fi / FPS
        t_abs = t_global_start + t_local

        zoom = cam["z0"] + (cam["z1"] - cam["z0"]) * eu
        cx = cam["cx0"] + (cam["cx1"] - cam["cx0"]) * eu
        cy = cam["cy0"] + (cam["cy1"] - cam["cy0"]) * eu
        sx = sy = 0.0
        if cam["shake"] > 0:
            sx = math.sin(t_local * 21.0) * cam["shake"] + float(rng.normal(0, cam["shake"] * 0.45))
            sy = math.cos(t_local * 17.0) * cam["shake"] * 0.8 + float(rng.normal(0, cam["shake"] * 0.4))

        frame = crop_camera(plate, zoom, cx, cy, sx, sy)

        # Animated volumetric drifting fog
        if fx["fog"] > 0:
            fx_off = int((t_local * 52 + idx * 170) % W)
            fog_slice = FOG_TEX[:, fx_off : fx_off + W]
            fog_rgb = (fog_slice * fx["fog"] * 72.0)[:, :, None] * np.array([1.05, 0.98, 0.90])
            frame = np.clip(frame.astype(np.float32) + fog_rgb, 0, 255).astype(np.uint8)

        # Animated multi-depth monsoon rain streaks
        if fx["rain"] > 0:
            ox1 = int((-t_local * 380) % W)
            oy1 = int((t_local * 1450) % H)
            r1 = np.roll(np.roll(RAIN_A, oy1, axis=0), ox1, axis=1)
            ox2 = int((-t_local * 220) % W)
            oy2 = int((t_local * 920) % H)
            r2 = np.roll(np.roll(RAIN_B, oy2, axis=0), ox2, axis=1)
            rain_comb = (r1.astype(np.float32) * 0.65 + r2.astype(np.float32) * 0.45) * fx["rain"] * 0.48
            frame = np.clip(frame.astype(np.float32) + rain_comb[:, :, None] * np.array([1.05, 1.0, 0.95]), 0, 255).astype(np.uint8)

        # Rising glowing fire embers
        if embers:
            e_layer = np.zeros((H, W, 3), dtype=np.uint8)
            for ex, ey, vy, vx, rad, br, ph in embers:
                px = int((ex + vx * t_local + math.sin(t_local * 2.4 + ph) * 18.0) % W)
                py = int((ey - vy * t_local) % H)
                flick = 0.68 + 0.32 * math.sin(t_local * 9.0 + ph)
                b = br * flick
                cv2.circle(e_layer, (px, py), rad, (int(28 * b), int(145 * b), int(255 * b)), -1, cv2.LINE_AA)
            e_glow = cv2.GaussianBlur(e_layer, (9, 9), 2.8)
            frame = cv2.add(frame, cv2.addWeighted(e_layer, 0.85, e_glow, 0.75, 0))

        # Horizontal anamorphic flare breathing pulse
        if fx["flare"] > 0:
            fl_amp = fx["flare"] * (0.72 + 0.28 * math.sin(t_local * 3.2))
            fl_y = int(H * (0.46 + 0.03 * math.sin(t_local * 1.4)))
            band = np.zeros((H, W, 3), dtype=np.float32)
            band[max(0, fl_y - 3) : min(H, fl_y + 3), :] = np.array([180, 195, 255]) * fl_amp * 0.45
            band = cv2.GaussianBlur(band, (181, 31), 36.0)
            frame = np.clip(frame.astype(np.float32) + band, 0, 255).astype(np.uint8)

        # Lightning exposure flash
        for lt in fx["lightning"]:
            dt = t_local - lt
            if 0.0 <= dt < 0.24:
                flash = math.exp(-dt * 18.0) * (1.0 if dt < 0.07 else 0.55)
                frame = np.clip(frame.astype(np.float32) * (1.0 + flash * 0.75) + flash * 52.0, 0, 255).astype(np.uint8)

        # Subtle film grain
        grain = rng.normal(0, 3.2, (H // 2, W // 2, 1)).astype(np.float32)
        grain = cv2.resize(grain, (W, H), interpolation=cv2.INTER_NEAREST)[:, :, None]
        frame = np.clip(frame.astype(np.float32) + grain, 0, 255).astype(np.uint8)

        frame = apply_grade(frame, fx["grade"], t_abs)

        # Optional fade-in / fade-out
        if fx["fin"] > 0 and t_local < fx["fin"]:
            frame = (frame.astype(np.float32) * (t_local / fx["fin"])).astype(np.uint8)
        if fx["fout"] > 0 and t_local > dur_s - fx["fout"]:
            frame = (frame.astype(np.float32) * max(0.0, (dur_s - t_local) / fx["fout"])).astype(np.uint8)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {name}")
    print(f"  Rendered clip {name} ({dur_s:.1f}s, {n_frames} frames)")
    return out_path, n_frames


def render_title_sequence():
    """Beat 9: 01:45.0 - 02:00.0 (15.0s = 360 frames) theatrical title reveal & Coming Soon."""
    out_path = os.path.join(CLIPS_DIR, "T01_title_reveal_coming_soon.mp4")
    dur_s = 15.0
    n_frames = int(round(dur_s * FPS))
    embers = make_ember_particles(150, seed=777)

    # Pre-render crisp high-res transparent title graphics via Pillow + libraqm
    f_dev = ImageFont.truetype(FONT_DEV_SERIF, 168)
    f_eng = ImageFont.truetype(FONT_LAT_SERIF, 76)
    f_tag = ImageFont.truetype(FONT_DEV_SANS, 38)
    f_soon = ImageFont.truetype(FONT_LAT_SANS, 68)
    f_soon_hi = ImageFont.truetype(FONT_DEV_SANS, 44)
    f_cin = ImageFont.truetype(FONT_LAT_SANS, 28)
    f_bill = ImageFont.truetype(FONT_LAT_SANS, 20)

    def make_title_card():
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Main Devanagari title with warm fiery halo
        txt_dev = "आख़िरी हुक्म"
        bb = d.textbbox((0, 0), txt_dev, font=f_dev)
        tx = (W - (bb[2] - bb[0])) // 2
        ty = 318
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.text((tx, ty), txt_dev, font=f_dev, fill=(255, 118, 20, 210))
        glow = glow.filter(ImageFilter.GaussianBlur(28))
        img.alpha_composite(glow)
        d.text((tx + 5, ty + 7), txt_dev, font=f_dev, fill=(0, 0, 0, 220))
        d.text((tx, ty), txt_dev, font=f_dev, fill=(255, 218, 134, 255))

        # Gold rule
        d.rectangle([W // 2 - 260, 526, W // 2 + 260, 530], fill=(238, 178, 72, 235))

        # English spaced title
        eng = "AAKHRI HUKUM"
        trk = 22
        ws = [d.textbbox((0, 0), c, font=f_eng)[2] for c in eng]
        ex = (W - (sum(ws) + trk * (len(eng) - 1))) // 2
        for c, cw in zip(eng, ws):
            d.text((ex + 3, 558), c, font=f_eng, fill=(0, 0, 0, 200))
            d.text((ex, 554), c, font=f_eng, fill=(255, 245, 220, 255))
            ex += cw + trk

        # Tagline
        tag = "सत्य नहीं झुकता।"
        bt = d.textbbox((0, 0), tag, font=f_tag)
        d.text(((W - (bt[2] - bt[0])) // 2, 668), tag, font=f_tag, fill=(212, 218, 228, 235))
        return np.array(img)

    def make_soon_card():
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        txt = "COMING SOON"
        trk = 16
        ws = [d.textbbox((0, 0), c, font=f_soon)[2] for c in txt]
        x = (W - (sum(ws) + trk * (len(txt) - 1))) // 2
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gx = x
        for c, cw in zip(txt, ws):
            gd.text((gx, 412), c, font=f_soon, fill=(255, 145, 36, 175))
            gx += cw + trk
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
        for c, cw in zip(txt, ws):
            d.text((x + 3, 415), c, font=f_soon, fill=(0, 0, 0, 210))
            d.text((x, 412), c, font=f_soon, fill=(255, 226, 152, 255))
            x += cw + trk

        hi_a = "जल्द आ रही है"
        sep = "   •   "
        hi_b = "सिनेमाघरों में"
        wa = d.textbbox((0, 0), hi_a, font=f_soon_hi)[2]
        ws_sep = d.textbbox((0, 0), sep, font=f_cin)[2]
        wb = d.textbbox((0, 0), hi_b, font=f_soon_hi)[2]
        hx = (W - (wa + ws_sep + wb)) // 2
        d.text((hx, 514), hi_a, font=f_soon_hi, fill=(230, 234, 240, 240))
        d.text((hx + wa, 522), sep, font=f_cin, fill=(238, 178, 72, 235))
        d.text((hx + wa + ws_sep, 514), hi_b, font=f_soon_hi, fill=(230, 234, 240, 240))

        cin = "IN CINEMAS WORLDWIDE"
        tc = 10
        ws2 = [d.textbbox((0, 0), c, font=f_cin)[2] for c in cin]
        cx = (W - (sum(ws2) + tc * (len(cin) - 1))) // 2
        for c, cw in zip(cin, ws2):
            d.text((cx, 594), c, font=f_cin, fill=(238, 178, 72, 235))
            cx += cw + tc

        bill = "AAKHRI HUKUM  •  ORIGINAL HINDI ACTION THRILLER  •  ARJUN RATHORE  •  RUDRA SINGH"
        bb = d.textbbox((0, 0), bill, font=f_bill)
        d.text(((W - (bb[2] - bb[0])) // 2, 920), bill, font=f_bill, fill=(145, 150, 160, 185))
        return np.array(img)

    title_rgba = make_title_card()
    soon_rgba = make_soon_card()
    # Precompute radial dark smoke/ember canvas
    yy, xx = np.mgrid[0:H, 0:W]
    rad = np.sqrt(((xx - W * 0.5) / (W * 0.55)) ** 2 + ((yy - H * 0.52) / (H * 0.55)) ** 2)
    base_glow = np.exp(-rad ** 2 * 2.2).astype(np.float32)[:, :, None] * np.array([12, 34, 82], dtype=np.float32)

    proc = open_ffmpeg_writer(out_path)
    for fi in range(n_frames):
        t = fi / FPS
        canvas = np.zeros((H, W, 3), dtype=np.float32)
        # 0-2.0s: dramatic black hold with sparse faint embers
        # 2.0-10.0s: massive Title Reveal (AAKHRI HUKUM)
        # 10.0-15.0s: COMING SOON + fade to black at 15.0s
        if t >= 2.0:
            glow_pulse = 0.65 + 0.35 * math.exp(-max(0.0, t - 2.0) * 1.4)
            if t > 13.0:
                glow_pulse *= max(0.0, (15.0 - t) / 2.0)
            canvas += base_glow * glow_pulse

        # Drifting embers across entire 15s end sequence
        e_lvl = 0.28 if t < 2.0 else (1.0 if t < 13.2 else max(0.0, (15.0 - t) / 1.8))
        e_layer = np.zeros((H, W, 3), dtype=np.uint8)
        for ex, ey, vy, vx, r, br, ph in embers:
            px = int((ex + vx * t + math.sin(t * 2.0 + ph) * 20.0) % W)
            py = int((ey - vy * t) % H)
            b = br * e_lvl * (0.65 + 0.35 * math.sin(t * 8.0 + ph))
            cv2.circle(e_layer, (px, py), r, (int(22 * b), int(125 * b), int(255 * b)), -1, cv2.LINE_AA)
        canvas += cv2.GaussianBlur(e_layer, (9, 9), 2.5).astype(np.float32) * 0.9 + e_layer.astype(np.float32) * 0.6

        # Initial white-gold impact flash right at t=2.0s (01:47.0!)
        if 2.0 <= t < 2.45:
            fl = math.exp(-(t - 2.0) * 9.0) * 165.0
            canvas += np.array([fl * 0.55, fl * 0.80, fl * 1.0])

        # Overlay Title Card (2.0 -> 10.0s)
        if 2.0 <= t < 10.2:
            if t < 2.45:
                alpha_t = (t - 2.0) / 0.45
                scale_t = 1.24 - 0.24 * (1.0 - (1.0 - alpha_t) ** 3)
            elif t < 9.3:
                alpha_t = 1.0
                scale_t = 1.0 + 0.045 * ((t - 2.45) / 6.85)
            else:
                alpha_t = max(0.0, (10.1 - t) / 0.8)
                scale_t = 1.045 + 0.03 * (1.0 - alpha_t)
            nw, nh = int(W * scale_t), int(H * scale_t)
            scaled = cv2.resize(title_rgba, (nw, nh), interpolation=cv2.INTER_LINEAR)
            x0 = (nw - W) // 2
            y0 = (nh - H) // 2
            crop = scaled[y0 : y0 + H, x0 : x0 + W]
            a = (crop[:, :, 3:4].astype(np.float32) / 255.0) * alpha_t
            bgr = crop[:, :, [2, 1, 0]].astype(np.float32)
            canvas = canvas * (1.0 - a) + bgr * a

        # Overlay Coming Soon Card (10.0 -> 15.0s)
        if t >= 9.9:
            if t < 10.45:
                alpha_s = (t - 9.9) / 0.55
            elif t < 13.6:
                alpha_s = 1.0
            else:
                alpha_s = max(0.0, (14.85 - t) / 1.25)
            a = (soon_rgba[:, :, 3:4].astype(np.float32) / 255.0) * alpha_s
            bgr = soon_rgba[:, :, [2, 1, 0]].astype(np.float32)
            canvas = canvas * (1.0 - a) + bgr * a

        proc.stdin.write(np.clip(canvas, 0, 255).astype(np.uint8).tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("FFmpeg failed on title sequence")
    print(f"  Rendered clip T01_title_reveal_coming_soon.mp4 ({dur_s:.1f}s, {n_frames} frames)")
    return out_path, n_frames


def render_subtitle_overlays():
    """Render crisp Devanagari + English theatrical subtitles as transparent PNGs."""
    f_hi = ImageFont.truetype(FONT_DEV_SANS, 40)
    f_en = ImageFont.truetype(FONT_LAT_SANS, 25)
    sub_items = []
    for i, (t0, t1, hi, en) in enumerate(SUBTITLES, 1):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Subtle bottom gradient scrim behind text for cinema legibility
        bh_hi = d.textbbox((0, 0), hi, font=f_hi)
        wh = bh_hi[2] - bh_hi[0]
        bh_en = d.textbbox((0, 0), en, font=f_en)
        we = bh_en[2] - bh_en[0]
        bw = max(wh, we) + 64
        x0 = (W - bw) // 2
        d.rounded_rectangle([x0, 916, x0 + bw, 1032], radius=10, fill=(8, 10, 14, 152))
        d.text(((W - wh) // 2 + 2, 928), hi, font=f_hi, fill=(0, 0, 0, 200))
        d.text(((W - wh) // 2, 926), hi, font=f_hi, fill=(255, 248, 224, 255))
        d.text(((W - we) // 2 + 1, 988), en, font=f_en, fill=(0, 0, 0, 190))
        d.text(((W - we) // 2, 986), en, font=f_en, fill=(212, 220, 232, 245))
        out = os.path.join(SUBS_DIR, f"sub_{i:02d}.png")
        img.save(out)
        sub_items.append((t0, t1, out))
    return sub_items


def assemble_final(clip_paths, sub_items):
    print("[3/3] Assembling FINAL_TRAILER.mp4 (1920x1080, 24 FPS, exact 120.000s)...")
    concat_txt = os.path.join(CLIPS_DIR, "concat_list.txt")
    with open(concat_txt, "w") as f:
        for p in clip_paths:
            f.write(f"file '{p}'\n")

    raw_vid = os.path.join(ROOT, "temp_concat.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-c:v", "copy", raw_vid,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    audio_mix = os.path.join(ROOT, "audio", "MASTER_MIX.wav")
    final_mp4 = os.path.join(ROOT, "FINAL_TRAILER.mp4")

    # Build FFmpeg filter_complex with PNG subtitle overlays + exact 120.000s trim
    inputs = ["-i", raw_vid, "-i", audio_mix]
    for _, _, sp in sub_items:
        inputs.extend(["-i", sp])

    filters = ["[0:v]format=yuv420p[v0]"]
    last = "v0"
    for idx, (t0, t1, _) in enumerate(sub_items):
        inp_idx = idx + 2
        nxt = f"v{idx + 1}"
        # Crisp fade-in/out handled by timed enable window
        filters.append(f"[{last}][{inp_idx}:v]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})'[{nxt}]")
        last = nxt

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", f"[{last}]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-r", str(FPS), "-s", f"{W}x{H}", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-t", "120.000",
        "-movflags", "+faststart",
        final_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(raw_vid)
    print(f"  EXPORTED {final_mp4}", flush=True)


def main():
    print("[1/3] Rendering 21 cinematic 1920x1080 24 FPS scene clips (resuming completed)...", flush=True)
    clip_paths = []
    t_cur = 0.0
    total_f = 0
    for i, shot in enumerate(SHOTS):
        p, nf = render_scene_clip(i, shot, t_cur)
        clip_paths.append(p)
        t_cur += shot[2]
        total_f += nf

    tp, nf = render_title_sequence()
    clip_paths.append(tp)
    total_f += nf
    print(f"  Total rendered frames: {total_f} (target {TOTAL_FRAMES} = 120.000s)")

    print("[2/3] Rendering Devanagari + English theatrical subtitle overlays...")
    sub_items = render_subtitle_overlays()

    assemble_final(clip_paths, sub_items)
    print("TRAILER RENDER COMPLETE.")


if __name__ == "__main__":
    main()
