"""
utils.py — Utility functions for SynthLyrics

- merge_audio()      : Combine melody + voice using FFmpeg
- ensure_dirs()      : Create directories if they don't exist
- generate_title()   : Generate a creative song title
- cleanup_old_files(): Delete old generated files
"""

import os
import re
import glob
import random
import logging
import subprocess
from datetime import datetime

logger = logging.getLogger(__name__)


# ── Directory helpers ──────────────────────────────────────

def ensure_dirs(*dirs):
    """Create directories if they don't exist."""
    for d in dirs:
        os.makedirs(d, exist_ok=True)
        logger.debug(f"Directory ready: {d}")


# ── Audio merging with FFmpeg ──────────────────────────────

def merge_audio(melody_path: str, voice_path: str, output_path: str, duration: int) -> str:
    """
    Merge melody (background music) and voice track using FFmpeg.
    
    Strategy:
    1. Loop/trim melody to match target duration
    2. Mix voice on top of melody (voice slightly louder)
    3. Fade out at the end
    4. Export as MP3 (192kbps)
    
    Args:
        melody_path : Path to generated melody WAV
        voice_path  : Path to synthesized voice WAV
        output_path : Path to save merged MP3
        duration    : Target duration in seconds
    
    Returns:
        output_path : Path to output file
    """
    _check_ffmpeg()

    logger.info(f"Merging audio: melody + voice → {output_path}")

    # Build FFmpeg command
    # -stream_loop -1 : Loop the melody if it's shorter than voice
    # amix            : Mix two audio streams
    # volume filter   : melody at 0.7, voice at 1.0
    # atrim/afade     : Trim and fade out
    
    fade_start = max(duration - 3, duration * 0.9)

    cmd = [
        "ffmpeg", "-y",                          # Overwrite output
        "-stream_loop", "-1",                    # Loop melody if needed
        "-i", melody_path,                       # Input 1: melody
        "-i", voice_path,                        # Input 2: voice
        "-filter_complex",
        (
            # Normalize melody and voice sample rates to 44100
            "[0:a]aresample=44100,volume=0.6,atrim=duration={dur}[melody];"
            "[1:a]aresample=44100,volume=1.1,atrim=duration={dur}[voice];"
            "[melody][voice]amix=inputs=2:duration=first:normalize=0,"
            "afade=type=out:start_time={fade}:duration=3"
            "[out]"
        ).format(dur=duration, fade=fade_start),
        "-map", "[out]",
        "-b:a", "192k",                          # MP3 bitrate
        "-codec:a", "libmp3lame",                # MP3 encoder
        output_path
    ]

    logger.info(f"FFmpeg command: {' '.join(cmd)}")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120  # 2 minute timeout
    )

    if result.returncode != 0:
        logger.error(f"FFmpeg stderr: {result.stderr}")
        # Fallback: just convert melody to MP3 without voice
        logger.warning("Voice merge failed, falling back to melody-only export...")
        _export_melody_only(melody_path, output_path, duration)
    else:
        logger.info("FFmpeg merge successful!")

    return output_path


def _export_melody_only(melody_path: str, output_path: str, duration: int) -> None:
    """Fallback: export just the melody as MP3 if voice merge fails."""
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-i", melody_path,
        "-t", str(duration),
        "-b:a", "192k",
        "-codec:a", "libmp3lame",
        output_path
    ]
    subprocess.run(cmd, capture_output=True, timeout=60)
    logger.info(f"Melody-only export saved: {output_path}")


def _check_ffmpeg():
    """Verify FFmpeg is installed and accessible."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            raise FileNotFoundError("FFmpeg returned error")
        logger.debug("FFmpeg is available")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        raise FileNotFoundError(
            "FFmpeg is not installed or not in PATH. "
            "Install it: sudo apt install ffmpeg"
        )


# ── Song title generator ───────────────────────────────────

MOOD_WORDS = {
    "happy":      ["Sunrise", "Golden", "Electric", "Shining", "Free"],
    "emotional":  ["Fading", "Echoes", "Midnight", "Broken", "Tears"],
    "aggressive": ["Burning", "Rising", "Unstoppable", "Fire", "Fury"],
    "calm":       ["Drifting", "Quiet", "Still", "Soft", "Distant"],
}

STYLE_WORDS = {
    "pop":       ["Dreams", "Heart", "Lights", "Anthem", "Radio"],
    "rap":       ["Bars", "Crown", "Zone", "Hustle", "Legacy"],
    "sad":       ["Rain", "Yesterday", "Goodbye", "Empty", "Ocean"],
    "romantic":  ["You", "Tonight", "Gravity", "Promise", "Soul"],
    "edm":       ["Pulse", "Drop", "Frequency", "Rush", "Wave"],
    "rock":      ["Thunder", "Flames", "Blood", "Revolution", "Edge"],
    "jazz":      ["Blue", "Smoke", "Quarter", "Velvet", "Lullaby"],
    "cinematic": ["Horizon", "Empire", "Legacy", "Odyssey", "Saga"],
}

CONNECTORS = ["of the", "in the", "beyond the", "and the", "meets the", "—"]

def generate_title(style: str, mood: str) -> str:
    """Generate a creative song title based on style and mood."""
    mood_word  = random.choice(MOOD_WORDS.get(mood, ["Unknown"]))
    style_word = random.choice(STYLE_WORDS.get(style, ["Song"]))
    connector  = random.choice(CONNECTORS)
    return f"{mood_word} {connector} {style_word}"


# ── File cleanup ───────────────────────────────────────────

def cleanup_old_files(directory: str, keep: int = 20) -> None:
    """
    Delete oldest MP3 files if total exceeds `keep`.
    Prevents disk from filling up during heavy usage.
    """
    mp3_files = sorted(glob.glob(os.path.join(directory, "*.mp3")))

    if len(mp3_files) > keep:
        to_delete = mp3_files[:len(mp3_files) - keep]
        for f in to_delete:
            try:
                os.remove(f)
                logger.info(f"Cleaned up old file: {os.path.basename(f)}")
            except OSError as e:
                logger.warning(f"Could not delete {f}: {e}")


# ── Format helpers ─────────────────────────────────────────

def format_duration(seconds: int) -> str:
    """Convert seconds to MM:SS string."""
    return f"{seconds // 60}:{seconds % 60:02d}"


def sanitize_filename(text: str, max_len: int = 40) -> str:
    """Convert text to a safe filename."""
    clean = re.sub(r'[^\w\s-]', '', text.lower())
    clean = re.sub(r'[\s]+', '_', clean)
    return clean[:max_len]
