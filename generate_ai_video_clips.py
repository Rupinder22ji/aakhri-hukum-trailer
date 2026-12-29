#!/usr/bin/env python3
"""
AAKHRI HUKUM — Optional True AI Image-to-Video Upgrade Script (fal.ai)
----------------------------------------------------------------------
If you later supply a FAL_KEY environment variable (paid pay-per-second API),
run this script to replace the 2.5D animatic clips inside ALL_SCENE_CLIPS/ with
true generative AI image-to-video motion clips (Kling v3 Pro / Veo 3.1) using
the already-created HERO_REFERENCE.png, VILLAIN_REFERENCE.png, and keyframe
plates inside ALL_SCENE_CLIPS/plates/.

Usage:
  export FAL_KEY="your_fal_key"
  pip install fal-client requests
  python3 generate_ai_video_clips.py
"""
import os
import sys
import json
import urllib.request

ROOT = "/home/antigravity/AAKHRI_HUKUM_TRAILER"
PLATES = os.path.join(ROOT, "ALL_SCENE_CLIPS", "plates")
OUT_DIR = os.path.join(ROOT, "ALL_SCENE_CLIPS")

SHOT_PROMPTS = [
    ("S01_punjab_opening_mist.mp4", "plate_haveli_rain.png", 5,
     "Slow cinematic aerial drone push-in through thick drifting fog and heavy monsoon rain toward an abandoned brick Punjabi haveli gate at night, flickering amber streetlamp, photorealistic ARRI Alexa."),
    ("S03_rudra_tower_storm.mp4", "plate_tower_night.png", 5,
     "Slow low-angle cinematic tilt up a black glass skyscraper in Chandigarh during a heavy monsoon storm, distant lightning flashes illuminating clouds, traffic reflecting on wet asphalt."),
    ("S04_rudra_office_silhouette.mp4", "plate_rudra_office.png", 5,
     "Slow smooth lateral dolly glide inside a dark luxury penthouse office at night, rain sliding down floor-to-ceiling windows, Rudra Singh slowly swirls his crystal glass staring out at the glowing city."),
    ("S05_rudra_closeup_smirk.mp4", "plate_rudra_closeup.png", 5,
     "Dramatic slow push-in close-up of Rudra Singh in a black suit turning slightly toward the camera with a cold confident intimidating subtle smirk, soft rain bokeh behind him."),
    ("S06_suv_arrival_rain.mp4", "plate_suv_rain.png", 5,
     "Matte-black armored SUV slowly driving across a misty rain-drenched Punjab railway crossing at night, bright warm headlights slicing through diagonal pouring rain, splashing water."),
    ("S07_arjun_boots_splash.mp4", "plate_boots_splash.png", 5,
     "Ultra slow-motion low-angle tracking shot of black leather combat boots stepping heavily into a glowing rain puddle, water splashing upward dramatically against bright SUV headlights."),
    ("S08_arjun_hero_reveal.mp4", "comp_arjun_hero_reveal.png", 5,
     "Iconic Bollywood slow-motion hero close-up of Arjun Rathore in a black jacket standing in pouring night rain, hair and rain droplets glistening, intense calm gaze straight into camera, warm golden backlight flare."),
    ("S14_faceoff_split_wide.mp4", "comp_faceoff_split.png", 5,
     "High-tension dramatic cinematic face-off in pouring rain between Arjun Rathore on the left and Rudra Singh on the right, lightning flashing across the dividing mist, subtle camera push-in."),
    ("S16_climax_fire_stunt.mp4", "comp_arjun_climax_fire.png", 5,
     "Blockbuster slow-motion Bollywood action shot of Arjun Rathore standing steady as fiery orange sparks and rain swirl past him against glowing golden explosion haze."),
]


def main():
    if not os.environ.get("FAL_KEY"):
        print("ERROR: FAL_KEY is not set.")
        print("Get a key at https://fal.ai/dashboard/keys and run:")
        print('  export FAL_KEY="your_key" && python3 generate_ai_video_clips.py')
        sys.exit(1)

    try:
        import fal_client
    except ImportError:
        print("Install dependencies first: pip install fal-client requests")
        sys.exit(1)

    manifest = []
    for out_name, plate_name, dur, prompt in SHOT_PROMPTS:
        plate_path = os.path.join(PLATES, plate_name)
        print(f"Uploading {plate_name} -> generating {out_name}...")
        img_url = fal_client.upload_file(plate_path)
        result = fal_client.subscribe(
            "fal-ai/kling-video/v3/pro/image-to-video",
            arguments={
                "prompt": prompt,
                "start_image_url": img_url,
                "duration": str(dur),
                "aspect_ratio": "16:9",
            },
        )
        video_url = result["video"]["url"]
        out_path = os.path.join(OUT_DIR, out_name)
        urllib.request.urlretrieve(video_url, out_path)
        print(f"  Saved {out_path}")
        manifest.append({"clip": out_name, "source_plate": plate_name, "url": video_url})

    with open(os.path.join(ROOT, "ai_video_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print("Done! Re-run FFmpeg assembly to splice AI-generated motion clips into FINAL_TRAILER.mp4.")


if __name__ == "__main__":
    main()
