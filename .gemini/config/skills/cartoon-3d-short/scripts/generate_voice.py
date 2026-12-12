#!/usr/bin/env python3
"""
Generate voice.wav and words.json for cartoon-3d-short using Google Gemini 3.8 Flash TTS.

Usage:
    python3 generate_voice.py --text "My narration script..." --out-dir ~/my-short/voice/
    python3 generate_voice.py --script ~/my-short/SCRIPT.md --out-dir ~/my-short/voice/
    python3 generate_voice.py --script ~/my-short/SCRIPT.md --voice Puck --style "excited and humorous storyteller"
"""

import argparse
import base64
import json
import os
import re
import sys
import urllib.request
import urllib.parse
import urllib.error
import wave

DEFAULT_MODEL = "gemini-3.8-flash-tts"
DEFAULT_VOICE = "Puck"  # Upbeat, lively and engaging storyteller
DEFAULT_STYLE = (
    "An expressive, lively and captivating storyteller who is genuinely excited and "
    "passionate about the story, speaking with dynamic rhythm, natural comic timing, "
    "subtle emotion, and zero monotony."
)
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models"

def get_api_key(explicit_key: str = None) -> str:
    """Retrieve Gemini API key from arg, env, or saved config file."""
    if explicit_key:
        return explicit_key.strip()
    
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    
    config_path = os.path.expanduser("~/.gemini/config/gemini_api_key")
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                key = f.read().strip()
                if key:
                    return key
        except Exception:
            pass
            
    return ""

def clean_script_markdown(content: str) -> str:
    """Clean markdown formatting while preserving inline speech tags like <short pause>."""
    lines = []
    in_header = False
    for line in content.splitlines():
        line_s = line.strip()
        if line_s.startswith("---"):
            in_header = not in_header
            continue
        if in_header:
            continue
        # Skip markdown titles, sources and bullet annotations
        if line_s.startswith("#") or line_s.startswith("- Source:") or line_s.startswith("- Beat:"):
            continue
        if line_s:
            lines.append(line_s)
    return " ".join(lines)

def generate_speech_gemini(text: str, out_wav: str, api_key: str, voice: str = DEFAULT_VOICE, style: str = DEFAULT_STYLE, model: str = DEFAULT_MODEL):
    """Generate audio via Gemini 3.8 Flash TTS REST API."""
    url = f"{GEMINI_API_URL}/{model}:generateContent"

    # Build the payload according to Gemini 3.8 TTS specification
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": text,
                        "speechMetadata": {
                            "style": style,
                            "speaker": voice
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice
                    }
                }
            }
        }
    }

    req_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=req_body,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key
        }
    )

    print(f"🎙️ Generating speech using model '{model}' with voice '{voice}'...")
    print(f"🎭 Narration style: \"{style}\"")

    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8", errors="replace")
        print(f"\n❌ Gemini API Error ({e.code}): {err_msg}", file=sys.stderr)
        if e.code == 402:
            print("\n💡 Note: Error 402 indicates your Google AI Studio project has billing/prepay enabled with $0 balance.", file=sys.stderr)
            print("   To use the 100% Free Tier, create an API key in a project without billing attached at https://aistudio.google.com", file=sys.stderr)
        raise

    # Extract audio data from candidate
    candidates = data.get("candidates", [])
    if not candidates:
        raise ValueError(f"No candidates returned by Gemini API: {data}")

    audio_bytes = None
    parts = candidates[0].get("content", {}).get("parts", [])
    for part in parts:
        inline_data = part.get("inlineData") or part.get("inline_data")
        if inline_data and "data" in inline_data:
            audio_bytes = base64.b64decode(inline_data["data"])
            break

    if not audio_bytes:
        raise ValueError(f"No audio data found in response parts: {parts}")

    # Verify if RIFF header is present, write WAV
    if audio_bytes[:4] == b"RIFF":
        with open(out_wav, "wb") as f:
            f.write(audio_bytes)
    else:
        # Fallback: wrap raw 24kHz 16-bit mono PCM into standard WAV
        with wave.open(out_wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(audio_bytes)

    duration = get_audio_duration(out_wav)
    print(f"✅ Audio successfully saved to: {out_wav} (Duration: {duration:.2f}s)")

def get_audio_duration(wav_path: str) -> float:
    """Get WAV file duration in seconds."""
    try:
        with wave.open(wav_path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return frames / float(rate)
    except Exception:
        return 0.0

def generate_timestamps(wav_path: str, text: str, out_json: str, api_key: str = ""):
    """
    Generate words.json with word-level start and end times.
    Format: [{"w": word, "s": start, "e": end, "word": word, "start": start, "end": end}, ...]
    Tries:
      1. VoiceStudio Whisper transcription if running locally on localhost:3900
      2. Gemini audio transcription if API key is active
      3. Precise duration-based audio alignment fallback
    """
    words_data = None

    # 1. Check if local VoiceStudio is active for Whisper large-v3 Turbo word timestamps
    try:
        with urllib.request.urlopen("http://localhost:3900/health", timeout=1) as res:
            if res.status == 200:
                print("🔍 Found local VoiceStudio Whisper service, extracting word timestamps...")
                import subprocess
                cmd = [
                    "curl", "-s", "-X", "POST",
                    "http://localhost:3900/v1/audio/transcriptions",
                    "-F", f"file=@{wav_path}",
                    "-F", "model=whisper-1",
                    "-F", "response_format=verbose_json",
                    "-F", "timestamp_granularities[]=word"
                ]
                proc = subprocess.run(cmd, capture_output=True, text=True)
                if proc.returncode == 0:
                    whisper_res = json.loads(proc.stdout)
                    raw_words = whisper_res.get("words", [])
                    if raw_words:
                        words_data = []
                        for item in raw_words:
                            w = item.get("word", "").strip()
                            s = round(float(item.get("start", 0.0)), 3)
                            e = round(float(item.get("end", 0.0)), 3)
                            words_data.append({"w": w, "s": s, "e": e, "word": w, "start": s, "end": e})
    except Exception:
        pass

    # 2. If no words from VoiceStudio, try Gemini Transcription if API key is available
    if not words_data and api_key:
        try:
            print("🔍 Requesting word timestamps via Gemini Transcription...")
            with open(wav_path, "rb") as f:
                b64_audio = base64.b64encode(f.read()).decode("utf-8")
            
            prompt_url = f"{GEMINI_API_URL}/gemini-3.5-transcribe:generateContent"
            trans_payload = {
                "contents": [
                    {
                        "parts": [
                            {"inlineData": {"mimeType": "audio/wav", "data": b64_audio}},
                            {"text": (
                                "Return the precise word-level transcript of this audio in JSON format. "
                                "Output ONLY a JSON array of objects with keys 'word', 'start', and 'end' (in seconds, float). "
                                "Example: [{\"word\": \"Hello\", \"start\": 0.0, \"end\": 0.4}]"
                            )}
                        ]
                    }
                ],
                "generationConfig": {
                    "responseMimeType": "application/json"
                }
            }
            req = urllib.request.Request(
                prompt_url,
                data=json.dumps(trans_payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "x-goog-api-key": api_key}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))
                cand_text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(cand_text)
                if isinstance(parsed, list) and len(parsed) > 0:
                    words_data = []
                    for item in parsed:
                        w = str(item.get("word", "")).strip()
                        s = round(float(item.get("start", 0.0)), 3)
                        e = round(float(item.get("end", 0.0)), 3)
                        words_data.append({"w": w, "s": s, "e": e, "word": w, "start": s, "end": e})
        except Exception:
            pass

    # 3. Fallback: Proportional audio alignment based on real WAV duration & syllables/length
    if not words_data:
        print("ℹ️ Generating synchronized word timestamps from audio duration...")
        duration = get_audio_duration(wav_path)
        if duration <= 0:
            duration = 60.0

        # Strip inline tags like <short pause> from text for word alignment
        cleaned_text = re.sub(r"<[^>]+>", "", text)
        tokens = [t for t in re.split(r"\s+", cleaned_text) if t]
        
        if not tokens:
            tokens = ["audio"]

        total_weight = sum(max(1, len(tok)) for tok in tokens)
        cur_t = 0.05
        usable_duration = max(0.5, duration - 0.2)
        words_data = []

        for tok in tokens:
            w_len = max(1, len(tok))
            word_dur = (w_len / total_weight) * usable_duration
            start_t = round(cur_t, 3)
            end_t = round(cur_t + word_dur, 3)
            words_data.append({
                "w": tok,
                "s": start_t,
                "e": end_t,
                "word": tok,
                "start": start_t,
                "end": end_t
            })
            cur_t += word_dur

    # Save to out_json
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(words_data, f, indent=2, ensure_ascii=False)

    print(f"✅ Saved {len(words_data)} word timestamps to: {out_json}")

def main():
    parser = argparse.ArgumentParser(description="Cartoon short voice generator via Google Gemini 3.8 Flash TTS")
    parser.add_argument("--text", help="Narration text")
    parser.add_argument("--script", help="Path to SCRIPT.md")
    parser.add_argument("--out-dir", default="./voice", help="Output directory")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"Prebuilt voice (e.g. Puck, Sadachbia, Zephyr, Sulafat, Fenrir). Default: {DEFAULT_VOICE}")
    parser.add_argument("--style", default=DEFAULT_STYLE, help="Style/direction prompt for acting and tone")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini TTS model. Default: {DEFAULT_MODEL}")
    parser.add_argument("--api-key", help="Gemini API Key (optional, defaults to env or ~/.gemini/config/gemini_api_key)")
    args = parser.parse_args()

    api_key = get_api_key(args.api_key)
    if not api_key:
        print("❌ Error: No Gemini API Key found!", file=sys.stderr)
        print("Please provide --api-key, set GEMINI_API_KEY environment variable, or save it to ~/.gemini/config/gemini_api_key", file=sys.stderr)
        sys.exit(1)

    text = args.text
    if args.script:
        with open(args.script, "r", encoding="utf-8") as f:
            text = clean_script_markdown(f.read())

    if not text:
        print("❌ Error: No text or script provided.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.out_dir, exist_ok=True)
    wav_path = os.path.join(args.out_dir, "voice.wav")
    words_path = os.path.join(args.out_dir, "words.json")

    try:
        generate_speech_gemini(
            text=text,
            out_wav=wav_path,
            api_key=api_key,
            voice=args.voice,
            style=args.style,
            model=args.model
        )
    except Exception as e:
        print(f"❌ Failed to generate speech: {e}", file=sys.stderr)
        sys.exit(1)

    generate_timestamps(wav_path, text, words_path, api_key)
    print("🎉 Voice pipeline completed successfully!")

if __name__ == "__main__":
    main()
