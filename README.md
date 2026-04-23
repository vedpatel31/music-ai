# 🎵 SynthLyrics — AI Music Generator

Turn your lyrics into full songs using Meta MusicGen + Bark TTS + FFmpeg.

---

## 📋 System Requirements

- OS: Kali Linux / Ubuntu / Debian (or any Linux)
- Python: 3.10 or 3.11
- RAM: Minimum 8GB (16GB recommended for MusicGen)
- Disk: ~5GB free (for AI models)
- GPU: Optional (works on CPU, just slower)

---

## 🛠️ Installation (Kali Linux)

### Step 1 — Update system & install system dependencies

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv ffmpeg git curl
```

Verify FFmpeg:
```bash
ffmpeg -version
# Should show version info — if not: sudo apt install ffmpeg
```

### Step 2 — Clone the project (or use existing folder)

```bash
cd ~
# If you downloaded the zip:
unzip music-ai.zip
cd music-ai

# OR if using git:
git clone https://github.com/your-repo/music-ai.git
cd music-ai
```

### Step 3 — Create Python virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
# You should see (venv) in your terminal prompt
```

### Step 4 — Install PyTorch (CPU version first)

```bash
pip install torch==2.2.2 torchaudio==2.2.2 --index-url https://download.pytorch.org/whl/cpu
```

> **GPU users (NVIDIA):** Replace with:
> ```bash
> pip install torch==2.2.2 torchaudio==2.2.2 --index-url https://download.pytorch.org/whl/cu118
> ```

### Step 5 — Install Python dependencies

```bash
pip install flask flask-cors transformers accelerate scipy numpy soundfile python-dotenv
```

### Step 6 — Install Bark TTS

```bash
pip install git+https://github.com/suno-ai/bark.git
```

> ⚠️ If Bark installation fails, the app will automatically fall back to Coqui TTS or a mock voice.
> To install Coqui TTS instead:
> ```bash
> pip install TTS
> ```

### Step 7 — Create required directories

```bash
mkdir -p output/generated_music models/musicgen models/tts
```

---

## 🚀 Running the Application

### Terminal 1 — Start the backend

```bash
cd ~/music-ai
source venv/bin/activate
cd backend
python app.py
```

You should see:
```
Starting SynthLyrics backend on http://localhost:5000
 * Running on http://0.0.0.0:5000
```

### Terminal 2 — Open the frontend

```bash
# Option A: Open directly in browser (simplest)
xdg-open ~/music-ai/frontend/index.html

# Option B: Serve with Python HTTP server (avoids CORS issues)
cd ~/music-ai/frontend
python3 -m http.server 3000
# Then open: http://localhost:3000
```

---

## 🎮 Usage

1. Open `http://localhost:3000` in your browser
2. Type or paste your song lyrics
3. Select Music Style (Pop, Rap, EDM, etc.)
4. Choose Mood (Happy, Emotional, Aggressive, Calm)
5. Pick Duration (30s, 1min, 2min, 3min)
6. Click **Generate Song**
7. Wait for AI pipeline to complete (~2-10 minutes on CPU)
8. Play in browser + Download MP3

---

## ⏱️ Expected Generation Times (CPU)

| Duration | MusicGen-Small | MusicGen-Medium |
|----------|---------------|-----------------|
| 30s      | ~1-2 min      | ~3-4 min        |
| 60s      | ~2-4 min      | ~6-8 min        |
| 2min     | ~5-8 min      | ~12-15 min      |
| 3min     | ~8-12 min     | ~18-25 min      |

> **Tip:** Use `musicgen-small` for fast iteration, switch to `musicgen-medium` for final quality.

---

## 🔧 Configuration

### Switch to better model quality

In `backend/music_generator.py`, line 28:
```python
MODEL_ID = "facebook/musicgen-small"   # Fast, ~300MB
# Change to:
MODEL_ID = "facebook/musicgen-medium"  # Better, ~1.5GB
```

### Use mock mode (no AI, for UI testing)

In `backend/app.py`, replace the imports with:
```python
from music_generator import generate_melody_mock as generate_melody
from tts import synthesize_voice_mock as synthesize_voice
```

This skips AI generation and produces placeholder audio instantly.

---

## 📁 Project Structure

```
music-ai/
│
├── frontend/
│   ├── index.html       ← UI layout
│   ├── style.css        ← Styling (dark neon theme)
│   └── script.js        ← API calls, UI interactions
│
├── backend/
│   ├── app.py           ← Flask API server
│   ├── music_generator.py ← MusicGen integration
│   ├── tts.py           ← Bark/Coqui TTS integration
│   └── utils.py         ← FFmpeg merge, utilities
│
├── models/              ← Auto-downloaded AI models
│   ├── musicgen/
│   └── tts/
│
├── output/
│   └── generated_music/ ← Generated MP3 files
│
├── requirements.txt
└── README.md
```

---

## 🔌 API Reference

### POST /generate-music

Generate a song from lyrics.

**Request body (JSON):**
```json
{
  "lyrics":   "Standing on the rooftop, staring at the sky...",
  "style":    "pop",
  "mood":     "happy",
  "duration": 60
}
```

**Response:**
```json
{
  "audio_url": "/audio/song_1714900000_abc123.mp3",
  "filename":  "song_1714900000_abc123.mp3",
  "title":     "Golden of the Dreams",
  "style":     "pop",
  "mood":      "happy",
  "duration":  60,
  "song_id":   "1714900000_abc123"
}
```

### GET /audio/<filename>
Download a specific generated audio file.

### GET /songs
List all generated songs.

### GET /health
Health check endpoint.

---

## 🐛 Troubleshooting

### "FFmpeg not found"
```bash
sudo apt install ffmpeg
ffmpeg -version  # verify
```

### "Out of memory" during MusicGen
```bash
# Switch to smaller model in music_generator.py:
MODEL_ID = "facebook/musicgen-small"
# Or use mock mode for testing
```

### "Bark download failed" 
```bash
# Install Coqui TTS instead:
pip install TTS
# The app will auto-detect and use it
```

### Port 5000 already in use
```bash
# Kill the process using port 5000:
fuser -k 5000/tcp
python app.py
```

### Slow generation on CPU
- Use `musicgen-small` (default)
- Reduce duration (30s or 60s)
- Close other heavy applications
- Consider renting a GPU (Google Colab free tier works)

---

## 🧪 Testing Without AI

Run a quick test to check all components:

```bash
cd backend
python3 -c "
from utils import generate_title, ensure_dirs, format_duration
print('Title:', generate_title('pop', 'happy'))
print('Duration:', format_duration(90))
print('All utils working!')
"
```

---

## 📦 Tech Stack

| Component | Technology |
|-----------|-----------|
| Frontend  | HTML5 + CSS3 + Vanilla JS |
| Backend   | Python + Flask |
| Melody AI | Meta MusicGen (HuggingFace) |
| Voice AI  | Bark TTS (Suno AI) or Coqui TTS |
| Merge     | FFmpeg |
| Output    | MP3 (192kbps) |

---

## 🎯 AI Pipeline Flow

```
Lyrics Input
     ↓
Build Music Prompt (style + mood + lyrics keywords)
     ↓
MusicGen → melody.wav (background music)
     ↓
Bark TTS → voice.wav (singing voice from lyrics)
     ↓
FFmpeg amix → merge voice over melody
     ↓
FFmpeg encode → song.mp3
     ↓
Browser Player + Download
```

---

Made with ♥ using open-source AI models.
