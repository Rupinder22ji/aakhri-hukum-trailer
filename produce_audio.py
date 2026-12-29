#!/usr/bin/env python3
"""
AAKHRI HUKUM — Audio Production Pipeline
Generates:
  1. Distinct neural Hindi voice performances (edge-tts + theatrical FFmpeg vocal chains)
  2. Original 120.000s 48kHz stereo cinematic orchestral + Punjabi dhol score (BACKGROUND_MUSIC.wav)
  3. Atmospheric monsoon rain, thunder, risers, blasts, rotor & impact SFX stem
  4. Loudness-balanced, sidechain-ducked audio/MASTER_MIX.wav
"""
import asyncio
import os
import subprocess
import numpy as np
from scipy.io import wavfile
from scipy import signal
import edge_tts

ROOT = "/home/antigravity/AAKHRI_HUKUM_TRAILER"
AUDIO_DIR = os.path.join(ROOT, "audio")
RAW_DIR = os.path.join(AUDIO_DIR, "raw")
MASTER_DIR = os.path.join(AUDIO_DIR, "mastered")
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(MASTER_DIR, exist_ok=True)

SR = 48000
DUR = 120.0
N = int(SR * DUR)

# Dialogue cues: (id, character, start_sec, max_dur_sec, text, voice, rate, pitch)
DIALOGUES = [
    (
        "d01_narrator_open",
        "narrator",
        1.0,
        8.2,
        "पंजाब की इस ख़ामोश धरती पर, आज भी हर साया किसी ग़ायब सच की गवाही देता है।",
        "hi-IN-MadhurNeural",
        "+2%",
        "-6Hz",
    ),
    (
        "d02_rudra_intro",
        "rudra",
        13.2,
        8.2,
        "यहाँ क़ानून काग़ज़ों में रहता है, और हुक्म, मेरी ख़ामोशी से चलता है।",
        "hi-IN-MadhurNeural",
        "+2%",
        "-10Hz",
    ),
    (
        "d03_narrator_hero",
        "narrator",
        22.3,
        6.8,
        "पर जब वो लौटता है, तो खेल नियम से नहीं, हिसाब से होता है।",
        "hi-IN-MadhurNeural",
        "+6%",
        "-5Hz",
    ),
    (
        "d04_arjun_brother",
        "arjun",
        35.5,
        11.2,
        "मेरा भाई सिर्फ़ एक नाम नहीं था, वो मेरी ज़िंदगी की आख़िरी उम्मीद था। और अब, कोई बच कर नहीं जाएगा।",
        "hi-IN-MadhurNeural",
        "+4%",
        "-2Hz",
    ),
    (
        "d05_narrator_action",
        "narrator",
        48.5,
        6.2,
        "एक नाम। एक नेटवर्क। और एक ज़िद, जो अब नहीं रुकेगी।",
        "hi-IN-MadhurNeural",
        "+8%",
        "-6Hz",
    ),
    (
        "d06_rudra_faceoff",
        "rudra",
        62.4,
        5.5,
        "अर्जुन राठौर, तुमने ग़लत दरवाज़ा खटखटाया है।",
        "hi-IN-MadhurNeural",
        "+5%",
        "-10Hz",
    ),
    (
        "d07_arjun_reply",
        "arjun",
        68.6,
        5.4,
        "मैं दरवाज़ा खटखटाने नहीं, तोड़ने आया हूँ।",
        "hi-IN-MadhurNeural",
        "+5%",
        "-2Hz",
    ),
    (
        "d08_arjun_final",
        "arjun",
        93.0,
        10.8,
        "जब सब कुछ छीन लिया जाए, तो इंसान फ़ैसला नहीं लेता। वो आख़िरी हुक्म सुनाता है।",
        "hi-IN-MadhurNeural",
        "-2%",
        "-3Hz",
    ),
]


async def synth_voices():
    print("[1/4] Generating Hindi neural voice stems via edge-tts...")
    for cid, char, start, max_dur, text, voice, rate, pitch in DIALOGUES:
        mp3_path = os.path.join(RAW_DIR, f"{cid}.mp3")
        for attempt in range(5):
            try:
                comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
                await comm.save(mp3_path)
                if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 1024:
                    break
            except Exception as e:
                print(f"    retry {attempt + 1}/5 for {cid}: {type(e).__name__}")
                await asyncio.sleep(1.5 * (attempt + 1))
        else:
            raise RuntimeError(f"Failed to synthesize {cid} after 5 attempts")

        # Distinct theatrical vocal character chains (pitch/formant, EQ, compression, reverb)
        tmp_wav = os.path.join(MASTER_DIR, f"{cid}_tmp.wav")
        out_wav = os.path.join(MASTER_DIR, f"{cid}.wav")
        if char == "narrator":
            # Deep gravelly trailer voiceover with lush theatrical hall tail
            af = (
                "silenceremove=start_periods=1:start_threshold=-48dB:stop_periods=-1:stop_duration=0.45:stop_threshold=-48dB,"
                "aresample=48000,"
                "asetrate=48000*0.91,aresample=48000,atempo=1/0.91,"
                "highpass=f=55,"
                "equalizer=f=110:t=q:w=1.2:g=5.5,"
                "equalizer=f=320:t=q:w=1.4:g=-2.5,"
                "equalizer=f=2800:t=q:w=1.2:g=3.5,"
                "equalizer=f=6500:t=q:w=1.0:g=1.8,"
                "acompressor=threshold=-20dB:ratio=4.5:attack=8:release=140:makeup=5,"
                "aecho=0.8:0.55:42|78:0.22|0.14,"
                "alimiter=limit=0.92"
            )
        elif char == "rudra":
            # Cold velvety authoritative villain baritone inside dark marble penthouse
            af = (
                "silenceremove=start_periods=1:start_threshold=-48dB:stop_periods=-1:stop_duration=0.45:stop_threshold=-48dB,"
                "aresample=48000,"
                "asetrate=48000*0.86,aresample=48000,atempo=1/0.86,"
                "highpass=f=60,"
                "equalizer=f=135:t=q:w=1.2:g=6.0,"
                "equalizer=f=450:t=q:w=1.5:g=-3.0,"
                "equalizer=f=2400:t=q:w=1.1:g=4.0,"
                "acompressor=threshold=-20dB:ratio=4:attack=6:release=120:makeup=5,"
                "aecho=0.8:0.5:28|54:0.18|0.10,"
                "alimiter=limit=0.92"
            )
        else:  # arjun
            # Controlled, intense, intimate close-mic hero voice in rain
            af = (
                "silenceremove=start_periods=1:start_threshold=-48dB:stop_periods=-1:stop_duration=0.45:stop_threshold=-48dB,"
                "aresample=48000,"
                "asetrate=48000*0.95,aresample=48000,atempo=1/0.95,"
                "highpass=f=65,"
                "equalizer=f=150:t=q:w=1.3:g=4.0,"
                "equalizer=f=3100:t=q:w=1.1:g=4.2,"
                "equalizer=f=7000:t=q:w=1.0:g=1.5,"
                "acompressor=threshold=-19dB:ratio=3.8:attack=5:release=110:makeup=4.5,"
                "aecho=0.8:0.45:22|46:0.13|0.08,"
                "alimiter=limit=0.92"
            )

        subprocess.run(
            ["ffmpeg", "-y", "-i", mp3_path, "-af", af, "-ac", "2", "-ar", str(SR), tmp_wav],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # Ensure exact slot fit without ever overlapping next cue
        sr_w, data_w = wavfile.read(tmp_wav)
        dur_w = len(data_w) / sr_w
        if dur_w > max_dur:
            speed = min(1.38, dur_w / max_dur)
            subprocess.run(
                ["ffmpeg", "-y", "-i", tmp_wav, "-af", f"atempo={speed:.4f}", "-ac", "2", "-ar", str(SR), out_wav],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            os.remove(tmp_wav)
            sr_w, data_w = wavfile.read(out_wav)
            dur_w = len(data_w) / sr_w
        else:
            os.replace(tmp_wav, out_wav)
        print(f"  {cid} ({char}): {dur_w:.2f}s (slot {start:.1f}s–{start+max_dur:.1f}s)")
        await asyncio.sleep(0.5)


def env_ad(length, atk_s=0.004, dec_curve=4.0):
    t = np.linspace(0, 1, length, endpoint=False)
    atk = max(1, int(atk_s * SR))
    e = np.exp(-dec_curve * t)
    if atk < length:
        e[:atk] *= np.linspace(0, 1, atk)
    return e


def add_stereo(buf, start_s, sig_l, sig_r=None, gain=1.0):
    if sig_r is None:
        sig_r = sig_l
    i0 = int(start_s * SR)
    if i0 >= buf.shape[0] or i0 + len(sig_l) <= 0:
        return
    src0 = max(0, -i0)
    dst0 = max(0, i0)
    length = min(len(sig_l) - src0, buf.shape[0] - dst0)
    if length <= 0:
        return
    buf[dst0 : dst0 + length, 0] += sig_l[src0 : src0 + length] * gain
    buf[dst0 : dst0 + length, 1] += sig_r[src0 : src0 + length] * gain


def make_dhol_hit(kind="boom", dur=0.55):
    """Physically inspired Punjabi dhol synthesis (bayan boom / tilli slap / roll)."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    rng = np.random.default_rng(42 if kind == "boom" else 99)
    if kind == "boom":
        # Deep resonant bayan pitch drop 135Hz -> 56Hz + shell resonance + warm attack click
        f = 56.0 + 95.0 * np.exp(-t * 28.0)
        phase = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(phase) * np.exp(-t * 6.8)
        overtone = 0.35 * np.sin(phase * 1.98) * np.exp(-t * 11.0)
        click = rng.normal(0, 1, n) * np.exp(-t * 90.0)
        b, a = signal.butter(2, 900 / (SR / 2), btype="low")
        click = signal.lfilter(b, a, click) * 0.45
        sig = np.tanh((body + overtone + click) * 1.4)
        return sig
    elif kind == "slap":
        # Crisp bright tilli stick slap ~240-600Hz + skin noise burst
        f = 195.0 + 180.0 * np.exp(-t * 45.0)
        phase = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(phase) * np.exp(-t * 16.0) * 0.65
        noise = rng.normal(0, 1, n) * np.exp(-t * 48.0)
        b, a = signal.butter(3, [700 / (SR / 2), 4200 / (SR / 2)], btype="band")
        snap = signal.lfilter(b, a, noise) * 0.9
        return np.tanh((body + snap) * 1.6)
    else:  # taiko/sub boom
        f = 34.0 + 78.0 * np.exp(-t * 18.0)
        phase = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(phase) * np.exp(-t * 3.1)
        sub = 0.65 * np.sin(2 * np.pi * 42 * t) * np.exp(-t * 2.2)
        air = rng.normal(0, 1, n) * np.exp(-t * 22.0)
        b, a = signal.butter(2, 480 / (SR / 2), btype="low")
        air = signal.lfilter(b, a, air) * 0.55
        return np.tanh((body + sub + air) * 1.7)


def make_braam(freq=73.42, dur=3.6, detune=0.008):
    """Massive theatrical brass 'BRAAM' horn chord (D2 + A2 + D3)."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig_l = np.zeros(n)
    sig_r = np.zeros(n)
    ratios = [0.5, 1.0, 1.498, 2.0]
    weights = [0.55, 0.95, 0.45, 0.35]
    for ratio, w in zip(ratios, weights):
        f0 = freq * ratio
        for d, pan in [(-detune * 1.4, -0.7), (-detune * 0.5, -0.25), (0.0, 0.0), (detune * 0.5, 0.25), (detune * 1.4, 0.7)]:
            f = f0 * (1.0 + d)
            # Soft sawtooth built from harmonics (no aliasing)
            voice = np.zeros(n)
            for k in range(1, 9):
                if k * f < 6500:
                    voice += (1.0 / k) * np.sin(2 * np.pi * k * f * t + k * 0.37)
            sig_l += voice * w * 0.14 * (1.0 - 0.35 * pan)
            sig_r += voice * w * 0.14 * (1.0 + 0.35 * pan)
    # Brass filter sweep envelope
    atk = int(0.08 * SR)
    env = np.exp(-t * 0.95)
    env[:atk] = np.linspace(0, 1, atk) ** 1.3
    b_lo, a_lo = signal.butter(3, 1450 / (SR / 2), btype="low")
    sig_l = np.tanh(signal.lfilter(b_lo, a_lo, sig_l) * env * 1.8)
    sig_r = np.tanh(signal.lfilter(b_lo, a_lo, sig_r) * env * 1.8)
    return sig_l, sig_r


def make_string_pad(freqs, dur, atk_s=0.8, rel_s=1.0, cutoff=1200):
    n = int(SR * dur)
    t = np.arange(n) / SR
    l = np.zeros(n)
    r = np.zeros(n)
    for idx, f in enumerate(freqs):
        # Gentle vibrato
        vib = 0.0025 * np.sin(2 * np.pi * (4.7 + 0.3 * idx) * t + idx)
        phase1 = 2 * np.pi * np.cumsum(f * (1.0 + vib - 0.003)) / SR
        phase2 = 2 * np.pi * np.cumsum(f * (1.0 + vib + 0.003)) / SR
        w1 = np.sin(phase1) + 0.38 * np.sin(2 * phase1) + 0.18 * np.sin(3 * phase1) + 0.08 * np.sin(4 * phase1)
        w2 = np.sin(phase2) + 0.38 * np.sin(2 * phase2) + 0.18 * np.sin(3 * phase2) + 0.08 * np.sin(4 * phase2)
        l += (0.75 * w1 + 0.25 * w2)
        r += (0.25 * w1 + 0.75 * w2)
    l /= max(1, len(freqs))
    r /= max(1, len(freqs))
    b, a = signal.butter(2, cutoff / (SR / 2), btype="low")
    l = signal.lfilter(b, a, l)
    r = signal.lfilter(b, a, r)
    env = np.ones(n)
    na = min(n // 2, int(atk_s * SR))
    nr = min(n // 2, int(rel_s * SR))
    if na > 0:
        env[:na] = np.linspace(0, 1, na) ** 1.5
    if nr > 0:
        env[-nr:] = np.linspace(1, 0, nr) ** 1.6
    return l * env, r * env


def make_piano_note(freq, dur=2.6):
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = (
        1.0 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 1.4)
        + 0.42 * np.sin(2 * np.pi * freq * 2.001 * t) * np.exp(-t * 2.5)
        + 0.18 * np.sin(2 * np.pi * freq * 3.003 * t) * np.exp(-t * 4.0)
        + 0.07 * np.sin(2 * np.pi * freq * 4.006 * t) * np.exp(-t * 6.0)
    )
    atk = int(0.006 * SR)
    sig[:atk] *= np.linspace(0, 1, atk)
    return sig


def make_riser(dur=3.5, f0=120, f1=2600):
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, n)
    # Time-varying harmonic sweep + rising filtered noise
    freq_sweep = f0 * ((f1 / f0) ** (t ** 1.6))
    tone = np.sin(2 * np.pi * np.cumsum(freq_sweep) / SR) * 0.25
    b1, a1 = signal.butter(2, [400 / (SR / 2), 6500 / (SR / 2)], btype="band")
    nw = signal.lfilter(b1, a1, noise) * 0.45
    env = (t ** 2.4)
    fade_out = int(0.04 * SR)
    env[-fade_out:] *= np.linspace(1, 0, fade_out)
    return (tone + nw) * env


def make_thunder(dur=5.0, seed=11):
    n = int(SR * dur)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, n)
    b, a = signal.butter(3, 180 / (SR / 2), btype="low")
    rumble = signal.lfilter(b, a, noise) * 2.5
    crack_env = np.exp(-t * 14.0) * 0.8 + np.exp(-np.maximum(0, t - 0.18) * 1.1) * 1.0
    crack_env[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    b2, a2 = signal.butter(2, [280 / (SR / 2), 2000 / (SR / 2)], btype="band")
    crack = signal.lfilter(b2, a2, noise) * np.exp(-t * 9.0) * 0.45
    sig = np.tanh((rumble * crack_env + crack) * 1.2)
    return sig


def make_explosion(dur=3.6):
    n = int(SR * dur)
    t = np.arange(n) / SR
    rng = np.random.default_rng(23)
    noise = rng.normal(0, 1, n)
    b_sub, a_sub = signal.butter(3, 130 / (SR / 2), btype="low")
    sub = signal.lfilter(b_sub, a_sub, noise) * 3.8 * np.exp(-t * 1.3)
    b_mid, a_mid = signal.butter(2, [150 / (SR / 2), 1800 / (SR / 2)], btype="band")
    roar = signal.lfilter(b_mid, a_mid, noise) * 1.5 * np.exp(-t * 2.2)
    punch = np.sin(2 * np.pi * np.cumsum(36 + 90 * np.exp(-t * 22)) / SR) * np.exp(-t * 3.2)
    sig = np.tanh((sub + roar + punch) * 1.5)
    sig[: int(0.008 * SR)] *= np.linspace(0, 1, int(0.008 * SR))
    return sig


def build_music_and_sfx():
    print("[2/4] Composing original 120s cinematic orchestral + Punjabi dhol score...")
    music = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    dhol_boom = make_dhol_hit("boom", 0.55)
    dhol_slap = make_dhol_hit("slap", 0.25)
    taiko = make_dhol_hit("taiko", 1.25)

    # D minor scale frequencies
    D1, A1, D2, F2, G2, A2, Bb2, C3, D3, E3, F3, G3, A3, Bb3, C4, D4, F4, A4 = (
        36.71, 55.00, 73.42, 87.31, 98.00, 110.00, 116.54, 130.81, 146.83,
        164.81, 174.61, 196.00, 220.00, 233.08, 261.63, 293.66, 349.23, 440.00,
    )

    # === BEAT 1: 00:00-00:10 Mysterious Punjab Opening ===
    l, r = make_string_pad([D1, D2, A2, F3], 11.0, atk_s=1.5, rel_s=1.5, cutoff=680)
    add_stereo(music, 0.0, l, r, gain=0.28)
    add_stereo(music, 0.0, taiko, taiko * 0.96, gain=0.52)
    # Eerie high harmonic drone shimmer
    l, r = make_string_pad([A3, D4], 9.5, atk_s=2.4, rel_s=2.0, cutoff=1500)
    add_stereo(music, 1.0, l, r, gain=0.075)
    add_stereo(music, 5.5, taiko, taiko, gain=0.38)

    # === BEAT 2: 00:10-00:22 Villain Introduction (Rudra Singh) ===
    l, r = make_string_pad([D1, D2, Bb2, F3], 12.6, atk_s=0.9, rel_s=1.2, cutoff=820)
    add_stereo(music, 10.0, l, r, gain=0.34)
    bl, br = make_braam(D2, 3.2)
    add_stereo(music, 10.0, bl, br, gain=0.36)
    bl, br = make_braam(Bb2 * 0.5, 2.8)
    add_stereo(music, 18.0, bl, br, gain=0.30)
    # Slow menacing bass pulse every 1.5s
    for bt in np.arange(10.0, 21.8, 1.5):
        add_stereo(music, bt, taiko, taiko, gain=0.30)
    add_stereo(sfx, 18.8, make_riser(3.1, 100, 1800), make_riser(3.1, 105, 1900), gain=0.22)

    # === BEAT 3: 00:22-00:35 Hero Entry (MASSIVE PUNJABI DHOL DROP AT 00:30!) ===
    l, r = make_string_pad([D1, A1, D2, A2], 8.2, atk_s=0.4, rel_s=0.8, cutoff=900)
    add_stereo(music, 22.0, l, r, gain=0.28)
    # Build tension into 00:30.0 drop
    add_stereo(sfx, 26.2, make_riser(3.7, 110, 3200), make_riser(3.7, 115, 3400), gain=0.34)
    for bt in [22.0, 24.0, 26.0, 27.5, 28.5, 29.2, 29.6]:
        add_stereo(music, bt, dhol_boom, dhol_boom, gain=0.45)

    # 00:30.0 HERO REVEAL DROP: Massive BRAAM + Taiko + Punjabi Dhol groove!
    bl, br = make_braam(D2, 4.2)
    add_stereo(music, 30.0, bl, br, gain=0.58)
    add_stereo(music, 30.0, taiko, taiko, gain=0.82)
    # Classic high-impact Punjabi Bhangra/Action Dhol pattern (00:30-00:35)
    beat = 60.0 / 120.0  # 0.5s
    dhol_steps = [
        (0.0, "boom", 0.78), (0.5, "slap", 0.55), (0.75, "boom", 0.52),
        (1.0, "slap", 0.65), (1.25, "slap", 0.45), (1.5, "boom", 0.75),
        (2.0, "boom", 0.80), (2.5, "slap", 0.60), (2.75, "boom", 0.55),
        (3.0, "slap", 0.72), (3.5, "boom", 0.76), (3.75, "slap", 0.50),
        (4.0, "boom", 0.86), (4.25, "slap", 0.55), (4.5, "taiko", 0.75),
    ]
    for off, kind, g in dhol_steps:
        hit = dhol_boom if kind == "boom" else (dhol_slap if kind == "slap" else taiko)
        pan_l, pan_r = (g, g * 0.82) if kind == "boom" else (g * 0.78, g)
        add_stereo(music, 30.0 + off * beat * 2.0, hit, hit, gain=0.56 * g)
    # Low driving string chord over hero drop
    l, r = make_string_pad([D2, A2, D3, F3], 5.2, atk_s=0.1, rel_s=0.8, cutoff=1900)
    add_stereo(music, 30.0, l, r, gain=0.34)

    # === BEAT 4: 00:35-00:48 Emotional Family Story ===
    l, r = make_string_pad([Bb2, F3, D4], 6.8, atk_s=1.0, rel_s=1.2, cutoff=1100)
    add_stereo(music, 35.0, l, r, gain=0.22)
    l, r = make_string_pad([G2, D3, Bb3], 6.8, atk_s=1.0, rel_s=1.2, cutoff=1050)
    add_stereo(music, 41.5, l, r, gain=0.23)
    # Sparse mournful cinema piano motif
    piano_seq = [
        (35.3, D4, 0.22), (36.8, F4, 0.18), (38.2, E3 * 2, 0.16), (39.7, D4, 0.20),
        (41.8, A3, 0.22), (43.3, Bb3, 0.20), (44.8, C4, 0.18), (46.2, D4, 0.22),
    ]
    for pt, pf, pg in piano_seq:
        pn = make_piano_note(pf, 2.8)
        add_stereo(music, pt, pn, pn * 0.92, gain=pg)
    add_stereo(sfx, 45.0, make_riser(2.9, 140, 2200), make_riser(2.9, 145, 2300), gain=0.26)

    # === BEAT 5: 00:48-01:02 Action Montage (128 BPM) ===
    beat5 = 60.0 / 128.0
    add_stereo(music, 48.0, taiko, taiko, gain=0.72)
    bl, br = make_braam(D2, 2.2)
    add_stereo(music, 48.0, bl, br, gain=0.40)
    t_cur = 48.0
    bar = 0
    while t_cur < 61.7:
        for step, kind, g in [
            (0.0, "boom", 0.65), (0.5, "slap", 0.42), (0.75, "boom", 0.48),
            (1.0, "slap", 0.52), (1.5, "boom", 0.60), (2.0, "boom", 0.68),
            (2.5, "slap", 0.45), (3.0, "slap", 0.58), (3.5, "boom", 0.62),
        ]:
            ts = t_cur + step * beat5
            if ts < 61.8:
                h = dhol_boom if kind == "boom" else dhol_slap
                add_stereo(music, ts, h, h * 0.9, gain=g * 0.58)
        # Driving low string ostinato (D2 / F2 / G2 / Bb2)
        root = [D2, D2, Bb2 * 0.5, C3 * 0.5][bar % 4]
        for s_off in np.arange(0, 4.0, 0.5):
            ts = t_cur + s_off * beat5
            if ts < 61.8:
                st = make_piano_note(root * 2, 0.35)
                add_stereo(music, ts, st, st, gain=0.14)
        t_cur += 4.0 * beat5
        bar += 1
    add_stereo(music, 52.5, taiko, taiko, gain=0.62)
    add_stereo(music, 57.5, taiko, taiko, gain=0.68)

    # === BEAT 6: 01:02-01:15 Hero & Villain Face-Off ===
    add_stereo(music, 62.0, taiko, taiko, gain=0.65)
    l, r = make_string_pad([D1, D2, A2, C3], 13.0, atk_s=0.6, rel_s=0.8, cutoff=760)
    add_stereo(music, 62.0, l, r, gain=0.30)
    # Ticking tension pulse + heartbeat sub-bass
    for tt in np.arange(62.5, 74.6, 0.75):
        add_stereo(music, tt, dhol_slap, dhol_slap, gain=0.14)
        if int((tt - 62.5) / 0.75) % 2 == 0:
            add_stereo(music, tt, dhol_boom, dhol_boom, gain=0.36)
    add_stereo(sfx, 71.5, make_riser(3.4, 95, 3400), make_riser(3.4, 100, 3600), gain=0.38)

    # === BEAT 7: 01:15-01:32 Mass Action Montage Climax (136 BPM!) ===
    beat7 = 60.0 / 136.0
    add_stereo(music, 75.0, taiko, taiko, gain=0.88)
    bl, br = make_braam(D2, 3.8)
    add_stereo(music, 75.0, bl, br, gain=0.60)
    bl, br = make_braam(F2, 3.0)
    add_stereo(music, 80.5, bl, br, gain=0.48)
    bl, br = make_braam(G2 * 0.5, 3.2)
    add_stereo(music, 86.0, bl, br, gain=0.56)

    l, r = make_string_pad([D2, A2, D3, F3, A3], 17.0, atk_s=0.25, rel_s=0.6, cutoff=2300)
    add_stereo(music, 75.0, l, r, gain=0.34)
    t_cur = 75.0
    while t_cur < 91.5:
        for step, kind, g in [
            (0.0, "taiko", 0.72), (0.0, "boom", 0.75), (0.5, "slap", 0.58),
            (0.75, "boom", 0.55), (1.0, "slap", 0.68), (1.25, "slap", 0.45),
            (1.5, "boom", 0.72), (2.0, "boom", 0.78), (2.25, "slap", 0.45),
            (2.5, "slap", 0.60), (2.75, "boom", 0.62), (3.0, "slap", 0.75),
            (3.25, "boom", 0.48), (3.5, "boom", 0.76), (3.75, "slap", 0.62),
        ]:
            ts = t_cur + step * beat7
            if ts < 91.7:
                h = taiko if kind == "taiko" else (dhol_boom if kind == "boom" else dhol_slap)
                add_stereo(music, ts, h, h * 0.92, gain=g * 0.54)
        t_cur += 4.0 * beat7

    # === BEAT 8: 01:32-01:45 Hero's Powerful Dialogue ===
    add_stereo(music, 92.0, taiko, taiko, gain=0.68)
    l, r = make_string_pad([D2, A2, F3, D4], 12.6, atk_s=0.5, rel_s=1.2, cutoff=1350)
    add_stereo(music, 92.0, l, r, gain=0.28)
    for bt in [94.5, 97.5, 100.5, 102.8]:
        add_stereo(music, bt, dhol_boom, dhol_boom, gain=0.38)

    # === BEAT 9: 01:45-01:47 SILENCE HOLD -> 01:47.0 MASSIVE FINAL IMPACT! ===
    # Hard tail fade right before 105.0s so silence hits like a sledgehammer
    sil_start = int(104.8 * SR)
    sil_fade = int(0.35 * SR)
    music[sil_start : sil_start + sil_fade] *= np.linspace(1, 0, sil_fade)[:, None]
    music[sil_start + sil_fade : int(107.0 * SR)] *= 0.0

    # Subtle sub heartbeat in the darkness at 105.6s
    add_stereo(music, 105.6, dhol_boom, dhol_boom, gain=0.24)

    # 107.0s (01:47.0): TITANIC TITLE REVEAL IMPACT!
    add_stereo(music, 107.0, taiko, taiko, gain=1.0)
    add_stereo(music, 107.0, dhol_boom, dhol_boom, gain=0.82)
    bl, br = make_braam(D2, 6.2)
    add_stereo(music, 107.0, bl, br, gain=0.72)
    l, r = make_string_pad([D2, A2, D3, F3, A3, D4], 8.5, atk_s=0.12, rel_s=4.0, cutoff=2100)
    add_stereo(music, 107.0, l, r, gain=0.40)

    # Coming soon second resonant hit at 115.0s (01:55.0)
    add_stereo(music, 115.0, taiko, taiko, gain=0.60)
    add_stereo(music, 115.0, dhol_boom, dhol_boom, gain=0.45)
    bl, br = make_braam(D2, 4.4)
    add_stereo(music, 115.0, bl, br, gain=0.32)

    # Final smooth fade-out ending cleanly at 120.000s
    fade_n = int(2.4 * SR)
    music[-fade_n:] *= np.linspace(1, 0, fade_n)[:, None] ** 1.6

    # Soft master limiting & stereo balance on BACKGROUND_MUSIC.wav
    peak = np.max(np.abs(music)) + 1e-9
    music_norm = np.tanh((music / peak) * 1.15) * 0.88
    bg_path = os.path.join(ROOT, "BACKGROUND_MUSIC.wav")
    wavfile.write(bg_path, SR, (music_norm * 32767).astype(np.int16))
    print(f"  Saved {bg_path} (peak {peak:.2f}, 120.000s 48kHz stereo)")

    # === SFX LAYER (Monsoon Rain Bed + Thunder + Controlled Blasts + Rotor) ===
    rng = np.random.default_rng(123)
    rain_raw_l = rng.normal(0, 1, N)
    rain_raw_r = rng.normal(0, 1, N)
    br_lo, ar_lo = signal.butter(2, [550 / (SR / 2), 6800 / (SR / 2)], btype="band")
    rain_l = signal.lfilter(br_lo, ar_lo, rain_raw_l)
    rain_r = signal.lfilter(br_lo, ar_lo, rain_raw_r)
    # Modulate rain envelope (quieter in Rudra office & silence hold, loud in storm shots)
    rain_env = np.full(N, 0.055)
    for a_s, b_s, lvl in [
        (0.0, 10.0, 0.085),
        (10.0, 14.0, 0.075),
        (14.0, 22.0, 0.025),
        (22.0, 35.0, 0.085),
        (35.0, 48.0, 0.032),
        (48.0, 75.0, 0.075),
        (75.0, 92.0, 0.095),
        (92.0, 104.8, 0.055),
        (104.8, 107.0, 0.008),
        (107.0, 120.0, 0.015),
    ]:
        rain_env[int(a_s * SR) : int(b_s * SR)] = lvl
    # Smooth rain envelope
    win = int(0.4 * SR)
    kernel = np.ones(win) / win
    rain_env = np.convolve(rain_env, kernel, mode="same")
    sfx[:, 0] += rain_l * rain_env
    sfx[:, 1] += rain_r * rain_env

    # Thunder cracks & rumbles
    for ts, seed, g in [(0.4, 11, 0.42), (10.3, 19, 0.48), (29.8, 29, 0.44), (62.2, 37, 0.46), (107.0, 41, 0.36)]:
        th = make_thunder(5.2, seed)
        add_stereo(sfx, ts, th, th * 0.9, gain=g)

    # Controlled explosion boom at S16 (01:15.0)
    exp = make_explosion(3.8)
    add_stereo(sfx, 75.0, exp, exp * 0.95, gain=0.62)

    # Subtle helicopter rotor thump during S17 (01:20.5-01:26.0)
    rt = np.arange(int(5.5 * SR)) / SR
    rotor_mod = 0.5 + 0.5 * np.sin(2 * np.pi * 11.5 * rt) ** 2
    r_noise = rng.normal(0, 1, len(rt))
    bh, ah = signal.butter(3, [45 / (SR / 2), 260 / (SR / 2)], btype="band")
    rotor = signal.lfilter(bh, ah, r_noise) * rotor_mod * np.sin(np.pi * rt / 5.5)
    add_stereo(sfx, 80.5, rotor, rotor * 0.85, gain=0.58)

    # Crisp whoosh/impact on cuts
    for ct in [5.5, 14.0, 22.0, 30.0, 48.0, 52.5, 57.5, 68.5, 86.0, 107.0, 115.0]:
        add_stereo(sfx, ct - 0.12, make_riser(0.28, 300, 1800), make_riser(0.28, 320, 1950), gain=0.22)

    return music_norm, sfx


def mix_master(music, sfx):
    print("[3/4] Mixing dialogues + ducked music + SFX into MASTER_MIX.wav...")
    dx = np.zeros((N, 2), dtype=np.float64)
    duck_mask = np.zeros(N, dtype=np.float64)

    for cid, char, start, max_dur, text, voice, rate, pitch in DIALOGUES:
        wav_path = os.path.join(MASTER_DIR, f"{cid}.wav")
        sr_w, data = wavfile.read(wav_path)
        sig = data.astype(np.float64) / 32768.0
        if sig.ndim == 1:
            sig = np.stack([sig, sig], axis=1)
        # Normalize each dialogue clip peaks cleanly
        pk = np.max(np.abs(sig)) + 1e-9
        sig = sig / pk * 0.86
        add_stereo(dx, start, sig[:, 0], sig[:, 1], gain=1.0)
        i0 = max(0, int((start - 0.15) * SR))
        i1 = min(N, int((start + len(sig) / SR + 0.25) * SR))
        duck_mask[i0:i1] = 1.0

    # Smooth sidechain ducking envelope (music drops to 38% during dialogue!)
    win = int(0.32 * SR)
    duck_smooth = np.convolve(duck_mask, np.ones(win) / win, mode="same")
    duck_gain = 1.0 - 0.62 * np.clip(duck_smooth, 0.0, 1.0)

    master = music * (0.76 * duck_gain[:, None]) + sfx * 0.72 + dx * 1.15
    # Master soft saturation & limiter
    pk_m = np.max(np.abs(master)) + 1e-9
    master = np.tanh((master / pk_m) * 1.18) * 0.94

    raw_mix = os.path.join(AUDIO_DIR, "master_pre_norm.wav")
    final_mix = os.path.join(AUDIO_DIR, "MASTER_MIX.wav")
    wavfile.write(raw_mix, SR, (master * 32767).astype(np.int16))

    # Broadcast/theatrical loudness normalization (-14 LUFS) via FFmpeg
    print("[4/4] Loudness normalizing MASTER_MIX.wav (-14 LUFS)...")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", raw_mix,
            "-af", "loudnorm=I=-14:TP=-1.2:LRA=11",
            "-ar", str(SR), "-ac", "2",
            final_mix,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    os.remove(raw_mix)
    print(f"  Saved {final_mix} (120.000s, 48kHz stereo, -14 LUFS)")


async def main():
    await synth_voices()
    music, sfx = build_music_and_sfx()
    mix_master(music, sfx)
    print("AUDIO PRODUCTION COMPLETE.")


if __name__ == "__main__":
    asyncio.run(main())
