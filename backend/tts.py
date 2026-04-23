"""
tts.py — Singing voice synthesis using Bark (by Suno AI)

Bark is a transformer-based TTS model that can produce singing-like speech.
It supports different speaker presets and can handle music notation.

Speaker presets for different styles:
  - v2/en_speaker_0 to v2/en_speaker_9  (English voices)
  - Use ♪ tags to hint at singing mode

Alternative: Coqui TTS (lighter, faster)
  pip install TTS
  from TTS.api import TTS
"""

import os
import logging
import numpy as np

logger = logging.getLogger(__name__)

# Global Bark model cache
_bark_loaded = False

# Map music styles to Bark voice presets
STYLE_TO_VOICE = {
    "pop":       "v2/en_speaker_6",   # Clear, bright voice
    "rap":       "v2/en_speaker_9",   # Deeper, rhythmic voice
    "sad":       "v2/en_speaker_4",   # Softer, emotional voice
    "romantic":  "v2/en_speaker_7",   # Warm, smooth voice
    "edm":       "v2/en_speaker_3",   # Energetic voice
    "rock":      "v2/en_speaker_2",   # Powerful voice
    "jazz":      "v2/en_speaker_5",   # Smooth jazz voice
    "cinematic": "v2/en_speaker_8",   # Epic, dramatic voice
}


def synthesize_voice(lyrics: str, style: str, output_path: str) -> str:
    """
    Convert lyrics to a singing-style voice using Bark TTS.
    
    Args:
        lyrics      : Song lyrics text
        style       : Music style (determines voice preset)
        output_path : Path to save the voice WAV file
    
    Returns:
        output_path : Path to saved audio
    
    Notes:
        - Bark generates at 24kHz sample rate
        - Long lyrics are split into segments (Bark works best with short inputs)
        - Add ♪ markers around lyrics to encourage singing mode
    """
    import scipy.io.wavfile

    try:
        from bark import SAMPLE_RATE, generate_audio, preload_models

        global _bark_loaded
        if not _bark_loaded:
            logger.info("Loading Bark TTS models (first run downloads ~1-2GB)...")
            # Set small models for faster CPU inference
            os.environ["SUNO_USE_SMALL_MODELS"] = "1"
            preload_models()
            _bark_loaded = True
            logger.info("Bark models loaded!")

        voice_preset = STYLE_TO_VOICE.get(style, "v2/en_speaker_6")
        logger.info(f"Using voice preset: {voice_preset}")

        # Prepare lyrics for Bark (add singing hints)
        prepared_lyrics = prepare_lyrics_for_bark(lyrics)

        # Split into segments (Bark works best with <~150 tokens)
        segments = split_lyrics(prepared_lyrics, max_chars=150)
        logger.info(f"Processing {len(segments)} lyric segments...")

        audio_segments = []
        sample_rate = SAMPLE_RATE  # 24000 Hz

        for i, segment in enumerate(segments):
            logger.info(f"Synthesizing segment {i+1}/{len(segments)}: {segment[:40]}...")
            audio = generate_audio(segment, history_prompt=voice_preset)
            audio_segments.append(audio)

        # Concatenate all segments with small silence gaps
        silence_gap = np.zeros(int(sample_rate * 0.2))  # 200ms gap
        full_audio  = np.concatenate(
            [seg for seg in audio_segments for seg in [seg, silence_gap]][:-1]
        )

        # Normalize
        if np.max(np.abs(full_audio)) > 0:
            full_audio = full_audio / np.max(np.abs(full_audio)) * 0.8

        audio_int16 = (full_audio * 32767).astype(np.int16)
        scipy.io.wavfile.write(output_path, sample_rate, audio_int16)
        logger.info(f"Voice saved: {output_path} ({len(audio_int16)/sample_rate:.1f}s)")

        return output_path

    except ImportError:
        logger.warning("Bark not installed. Using Coqui TTS fallback...")
        return synthesize_voice_coqui(lyrics, style, output_path)

    except Exception as e:
        logger.error(f"Bark TTS failed: {e}. Using mock voice...")
        return synthesize_voice_mock(lyrics, style, output_path)


def synthesize_voice_coqui(lyrics: str, style: str, output_path: str) -> str:
    """
    Alternative TTS using Coqui TTS (lighter than Bark).
    Install: pip install TTS
    """
    try:
        from TTS.api import TTS as CoquiTTS

        logger.info("Using Coqui TTS...")
        tts = CoquiTTS("tts_models/en/ljspeech/tacotron2-DDC")

        # Coqui doesn't support segment-level voice control,
        # so we use the entire lyrics as one piece
        clean_lyrics = lyrics.replace("♪", "").replace("\n", " ").strip()
        tts.tts_to_file(text=clean_lyrics, file_path=output_path)
        logger.info(f"Coqui voice saved: {output_path}")
        return output_path

    except ImportError:
        logger.warning("Coqui TTS not installed either. Using mock voice.")
        return synthesize_voice_mock(lyrics, style, output_path)

    except Exception as e:
        logger.error(f"Coqui TTS failed: {e}. Using mock voice.")
        return synthesize_voice_mock(lyrics, style, output_path)


def synthesize_voice_mock(lyrics: str, style: str, output_path: str) -> str:
    """
    Mock voice: generates a frequency-modulated tone to simulate speech cadence.
    Used when both Bark and Coqui are unavailable.
    """
    import scipy.io.wavfile

    logger.info("[MOCK] Generating placeholder voice track...")

    sample_rate = 24000
    # Generate based on lyric length
    word_count  = len(lyrics.split())
    duration    = min(max(word_count * 0.4, 10), 60)  # ~0.4s per word, cap at 60s

    t = np.linspace(0, duration, int(sample_rate * duration))

    # Simulate voice with AM-modulated carrier + formants
    carrier  = np.sin(2 * np.pi * 200 * t)    # Base voice frequency
    formant1 = np.sin(2 * np.pi * 800 * t)    # First formant
    formant2 = np.sin(2 * np.pi * 2400 * t)   # Second formant

    # Amplitude envelope to simulate syllables
    syllable_rate = 3.5  # syllables per second
    envelope = (np.sin(2 * np.pi * syllable_rate * t) + 1) / 2
    envelope = np.clip(envelope, 0.1, 1.0)

    audio = (0.5 * carrier + 0.3 * formant1 + 0.1 * formant2) * envelope * 0.4

    # Fade in/out
    fade_samples = int(sample_rate * 0.3)
    audio[:fade_samples]  *= np.linspace(0, 1, fade_samples)
    audio[-fade_samples:] *= np.linspace(1, 0, fade_samples)

    audio_int16 = (audio * 32767).astype(np.int16)
    scipy.io.wavfile.write(output_path, sample_rate, audio_int16)
    logger.info(f"[MOCK] Voice saved: {output_path}")

    return output_path


def prepare_lyrics_for_bark(lyrics: str) -> str:
    """
    Format lyrics for Bark's singing mode.
    Bark responds to ♪ markers and punctuation cues.
    """
    lines = [line.strip() for line in lyrics.strip().split('\n') if line.strip()]
    # Wrap each line with singing markers
    formatted = " ♪ ".join(lines)
    return f"♪ {formatted} ♪"


def split_lyrics(text: str, max_chars: int = 150) -> list:
    """
    Split long lyrics into segments suitable for Bark inference.
    Splits at punctuation or line breaks.
    """
    import re

    # First, try splitting by line breaks
    lines = [line.strip() for line in text.split('\n') if line.strip()]

    segments = []
    current  = ""

    for line in lines:
        if len(current) + len(line) + 1 < max_chars:
            current += " " + line if current else line
        else:
            if current:
                segments.append(current.strip())
            # If single line is too long, split by sentence
            if len(line) > max_chars:
                parts = re.split(r'[,;]', line)
                for part in parts:
                    part = part.strip()
                    if part:
                        segments.append(part)
            else:
                current = line

    if current:
        segments.append(current.strip())

    return segments if segments else [text[:max_chars]]
