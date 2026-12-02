#!/usr/bin/env python3
"""Generate HOWBOXLAB English VO directly via Google AI Studio (Gemini TTS).

Uses `/Users/kudarindo/.gemini/antigravity/scratch/howboxlab-ep01/.env` (akun podcast)
and locked `voice_profile.json` (Speaker: Rami, Temperature: 1.0).

Usage:
  /Users/kudarindo/.gemini/antigravity/scratch/scaledigest/.venv-tts/bin/python \
    /Users/kudarindo/.gemini/antigravity/scratch/howboxlab-ep01/audio/generate_vo.py \
    --text script.txt --out audio/vo.wav
"""
import argparse
import json
import os
import wave
from google import genai
from google.genai import types

AUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(AUDIO_DIR)
ENV_PATH = os.path.join(PROJ_DIR, ".env")
PROFILE_PATH = os.path.join(PROJ_DIR, "voice_profile.json")


def load_api_key():
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s.startswith("GEMINI_API_KEY="):
                    val = s.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    raise RuntimeError(f"GEMINI_API_KEY kosong! Isi dulu di {ENV_PATH}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True, help="Path to plain-text English script")
    ap.add_argument("--out", default=os.path.join(AUDIO_DIR, "vo.wav"))
    args = ap.parse_args()

    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        prof = json.load(f)
    with open(args.text, "r", encoding="utf-8") as f:
        script_text = f.read().strip()

    client = genai.Client(api_key=load_api_key(), http_options={"api_version": "v1beta"})
    prompt = f"{prof['voice_style']}\n\nTranscript:\n{script_text}"

    resp = client.models.generate_content(
        model=prof["model"],
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=float(prof.get("temperature", 1.0)),
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=prof["speaker"]
                    )
                )
            ),
        ),
    )

    audio_bytes = resp.candidates[0].content.parts[0].inline_data.data
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with wave.open(args.out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(audio_bytes)
    dur = len(audio_bytes) / (2 * 24000.0)
    print(f"Generated {args.out} ({dur:.2f}s, speaker={prof['speaker']}, temp={prof['temperature']})")


if __name__ == "__main__":
    main()
