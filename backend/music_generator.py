"""
music_generator.py — Melody generation using Meta MusicGen (via HuggingFace)

Uses the 'facebook/musicgen-small' model for CPU-friendly generation.
Larger models (musicgen-medium, musicgen-large) produce better quality
but require more RAM and time.

Model sizes:
  - musicgen-small   : ~300MB, fastest,  ~1-2 min on CPU
  - musicgen-medium  : ~1.5GB, balanced, ~3-5 min on CPU
  - musicgen-large   : ~3.3GB, best,     ~8-10 min on CPU
"""

import os
import logging
import numpy as np

logger = logging.getLogger(__name__)

# Global model cache (loaded once, reused for subsequent requests)
_model = None
_processor = None

MODEL_ID = "facebook/musicgen-small"  # Change to musicgen-medium for better quality


def _load_model():
    """Load MusicGen model and processor (cached after first call)."""
    global _model, _processor

    if _model is not None:
        return _model, _processor

    logger.info(f"Loading MusicGen model: {MODEL_ID}")
    logger.info("This may take a few minutes on first run (downloading ~300MB)...")

    try:
        # Import here so the app can start even if transformers isn't installed
        from transformers import AutoProcessor, MusicgenForConditionalGeneration

        _processor = AutoProcessor.from_pretrained(MODEL_ID)
        _model     = MusicgenForConditionalGeneration.from_pretrained(MODEL_ID)
        _model.eval()  # Set to inference mode

        logger.info("MusicGen model loaded successfully!")
        return _model, _processor

    except ImportError:
        raise RuntimeError(
            "transformers library not installed. Run: pip install transformers"
        )
    except Exception as e:
        raise RuntimeError(f"Failed to load MusicGen model: {e}")


def generate_melody(prompt: str, duration: int, output_path: str) -> str:
    """
    Generate a melody from a text prompt using MusicGen.
    
    Args:
        prompt      : Descriptive text prompt for the music style/mood
        duration    : Target duration in seconds (30, 60, 120, 180)
        output_path : Path to save the generated WAV file
    
    Returns:
        output_path : Path to the generated WAV file
    
    Notes:
        - MusicGen generates audio at 32kHz sample rate
        - On CPU, generation takes ~1-3x real-time (30s song = ~1-2 min)
        - max_new_tokens controls length: ~50 tokens ≈ 1 second of audio
    """
    import torch
    import scipy.io.wavfile

    logger.info(f"Generating melody: '{prompt[:60]}...' ({duration}s)")

    model, processor = _load_model()

    # Process the text prompt
    inputs = processor(
        text=[prompt],
        padding=True,
        return_tensors="pt"
    )

    # Calculate tokens for desired duration
    # MusicGen uses ~50 tokens per second at 32kHz
    tokens_per_second = 50
    # Cap at 180 seconds for memory safety on CPU
    safe_duration = min(duration, 180)
    max_tokens    = tokens_per_second * safe_duration

    logger.info(f"Generating {safe_duration}s → {max_tokens} tokens (CPU, please wait...)")

    with torch.no_grad():
        audio_values = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=True,          # Sampling for more creative output
            guidance_scale=3.0,      # Higher = more adherent to prompt
            temperature=1.0,
        )

    # audio_values shape: (batch, channels, samples)
    audio_data   = audio_values[0, 0].numpy()     # First batch, first channel
    sample_rate  = model.config.audio_encoder.sampling_rate  # 32000 Hz

    # Normalize to int16 range for WAV output
    audio_int16 = (audio_data * 32767).astype(np.int16)

    # Save as WAV
    scipy.io.wavfile.write(output_path, sample_rate, audio_int16)
    logger.info(f"Melody saved to: {output_path} ({len(audio_int16)/sample_rate:.1f}s)")

    return output_path


def generate_melody_mock(prompt: str, duration: int, output_path: str) -> str:
    """
    Mock version for testing without GPU/large model.
    Generates a simple sine-wave melody as a placeholder.
    Use this when MusicGen is too slow on your hardware.
    """
    import scipy.io.wavfile

    logger.info(f"[MOCK] Generating placeholder melody ({duration}s)")

    sample_rate = 32000
    t           = np.linspace(0, duration, sample_rate * duration, endpoint=False)

    # Simple chord progression (C major: C-E-G-A)
    freqs    = [261.63, 329.63, 392.00, 440.00]
    audio    = np.zeros_like(t)
    seg_size = len(t) // len(freqs)

    for i, freq in enumerate(freqs):
        start = i * seg_size
        end   = start + seg_size
        audio[start:end] = 0.3 * np.sin(2 * np.pi * freq * t[start:end])
        # Add harmonics for richer sound
        audio[start:end] += 0.15 * np.sin(2 * np.pi * freq * 2 * t[start:end])
        audio[start:end] += 0.08 * np.sin(2 * np.pi * freq * 3 * t[start:end])

    # Fade in/out
    fade = int(sample_rate * 0.5)
    audio[:fade]  *= np.linspace(0, 1, fade)
    audio[-fade:] *= np.linspace(1, 0, fade)

    audio_int16 = (audio * 32767).astype(np.int16)
    scipy.io.wavfile.write(output_path, sample_rate, audio_int16)
    logger.info(f"[MOCK] Melody saved: {output_path}")

    return output_path
