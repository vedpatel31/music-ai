"""
SynthLyrics — Flask Backend
Main entry point: API routes and CORS setup.
"""

import os
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from music_generator import generate_melody
from tts import synthesize_voice
from utils import merge_audio, ensure_dirs, generate_title, cleanup_old_files

# ── Setup ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Allow cross-origin requests from the frontend
CORS(app, resources={r"/*": {"origins": "*"}})

# Output directory for generated songs
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output", "generated_music")
ensure_dirs(OUTPUT_DIR)


# ── Routes ─────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    """Simple health check endpoint."""
    return jsonify({"status": "ok", "message": "SynthLyrics backend running"})


@app.route("/generate-music", methods=["POST"])
def generate_music():
    """
    Main generation endpoint.
    
    Accepts JSON body:
      - lyrics   (str)  : Song lyrics
      - style    (str)  : Music style (pop, rap, edm, etc.)
      - mood     (str)  : Mood (happy, calm, etc.)
      - duration (int)  : Target duration in seconds (30, 60, 120, 180)
    
    Returns JSON:
      - audio_url (str) : URL to download generated audio
      - filename  (str) : Output filename
      - title     (str) : Generated song title
      - duration  (int) : Actual duration
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON body provided"}), 400

        # ── Validate inputs ──
        lyrics   = data.get("lyrics", "").strip()
        style    = data.get("style",  "pop").strip()
        mood     = data.get("mood",   "happy").strip()
        duration = int(data.get("duration", 30))

        if not lyrics:
            return jsonify({"error": "Lyrics cannot be empty"}), 400
        if duration not in [30, 60, 120, 180]:
            return jsonify({"error": "Duration must be 30, 60, 120, or 180 seconds"}), 400

        logger.info(f"[GENERATE] style={style} mood={mood} duration={duration}s")
        logger.info(f"[LYRICS] {lyrics[:80]}...")

        # ── Unique output filenames ──
        import uuid, time
        song_id     = f"{int(time.time())}_{uuid.uuid4().hex[:6]}"
        melody_path = os.path.join(OUTPUT_DIR, f"melody_{song_id}.wav")
        voice_path  = os.path.join(OUTPUT_DIR, f"voice_{song_id}.wav")
        final_path  = os.path.join(OUTPUT_DIR, f"song_{song_id}.mp3")

        # ── STEP 1: Generate melody ──
        logger.info("[STEP 1] Generating melody with MusicGen...")
        prompt = build_music_prompt(style, mood, lyrics)
        generate_melody(
            prompt=prompt,
            duration=duration,
            output_path=melody_path
        )
        logger.info(f"[STEP 1] Melody saved: {melody_path}")

        # ── STEP 2: Synthesize singing voice ──
        logger.info("[STEP 2] Synthesizing voice with Bark TTS...")
        synthesize_voice(
            lyrics=lyrics,
            style=style,
            output_path=voice_path
        )
        logger.info(f"[STEP 2] Voice saved: {voice_path}")

        # ── STEP 3: Merge audio ──
        logger.info("[STEP 3] Merging audio with FFmpeg...")
        merge_audio(
            melody_path=melody_path,
            voice_path=voice_path,
            output_path=final_path,
            duration=duration
        )
        logger.info(f"[STEP 3] Final song: {final_path}")

        # ── Cleanup temp files ──
        for tmp in [melody_path, voice_path]:
            if os.path.exists(tmp):
                os.remove(tmp)

        # ── Cleanup old files (keep last 20) ──
        cleanup_old_files(OUTPUT_DIR, keep=20)

        # ── Build response ──
        filename = os.path.basename(final_path)
        title    = generate_title(style, mood)

        return jsonify({
            "audio_url": f"/audio/{filename}",
            "filename":  filename,
            "title":     title,
            "style":     style,
            "mood":      mood,
            "duration":  duration,
            "song_id":   song_id
        })

    except FileNotFoundError as e:
        logger.error(f"[ERROR] Missing dependency: {e}")
        return jsonify({"error": f"Missing tool: {str(e)}. Make sure FFmpeg is installed."}), 500

    except RuntimeError as e:
        logger.error(f"[ERROR] Runtime: {e}")
        return jsonify({"error": str(e)}), 500

    except Exception as e:
        logger.exception(f"[ERROR] Unexpected: {e}")
        return jsonify({"error": f"Internal error: {str(e)}"}), 500


@app.route("/audio/<filename>")
def serve_audio(filename):
    """Serve generated audio files for playback and download."""
    try:
        return send_from_directory(
            OUTPUT_DIR,
            filename,
            as_attachment=False,
            mimetype="audio/mpeg"
        )
    except FileNotFoundError:
        return jsonify({"error": "Audio file not found"}), 404


@app.route("/songs")
def list_songs():
    """List all generated songs."""
    songs = []
    for f in sorted(os.listdir(OUTPUT_DIR), reverse=True):
        if f.endswith(".mp3"):
            path = os.path.join(OUTPUT_DIR, f)
            songs.append({
                "filename": f,
                "url": f"/audio/{f}",
                "size_kb": round(os.path.getsize(path) / 1024, 1)
            })
    return jsonify({"songs": songs, "count": len(songs)})


# ── Helpers ──────────────────────────────────────────────

def build_music_prompt(style: str, mood: str, lyrics: str) -> str:
    """
    Build a descriptive text prompt for MusicGen based on style, mood, and lyrics context.
    MusicGen responds well to descriptive natural language prompts.
    """
    style_desc = {
        "pop":       "upbeat pop music with catchy melody, modern production",
        "rap":       "hip-hop beat with heavy bass, trap drums, 808s",
        "sad":       "melancholic indie folk, soft piano, emotional strings",
        "romantic":  "romantic R&B, smooth rhythm, warm synths, soulful",
        "edm":       "electronic dance music, energetic synths, four-on-the-floor beat, drop",
        "rock":      "electric guitar riffs, powerful drums, driving rock anthem",
        "jazz":      "jazz piano, upright bass, brush drums, smooth and sophisticated",
        "cinematic": "epic orchestral, sweeping strings, powerful brass, cinematic score",
    }.get(style, "instrumental music")

    mood_desc = {
        "happy":      "joyful, uplifting, bright",
        "emotional":  "heartfelt, moving, deeply emotional",
        "aggressive": "powerful, intense, high energy",
        "calm":       "peaceful, relaxing, serene",
    }.get(mood, "expressive")

    # Extract a few key words from lyrics to influence the music
    keywords = " ".join(lyrics.split()[:10])

    return f"{style_desc}, {mood_desc}, inspired by lyrics: {keywords}"


if __name__ == "__main__":
    logger.info("Starting SynthLyrics backend on http://localhost:5000")
    logger.info("Frontend: open frontend/index.html in a browser")
    app.run(host="0.0.0.0", port=5000, debug=True)
