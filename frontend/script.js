// ── SynthLyrics Frontend Script ── //

const API_BASE = 'http://localhost:5000';

// ── State ──
let selectedMood = 'happy';
let selectedDuration = 30;

// ── Character counter ──
const lyricsTA = document.getElementById('lyrics');
const charCount = document.getElementById('charCount');
lyricsTA.addEventListener('input', () => {
  charCount.textContent = lyricsTA.value.length;
});

// ── Mood selector ──
document.querySelectorAll('.mood-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.mood-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedMood = btn.dataset.mood;
  });
});

// ── Duration selector ──
document.querySelectorAll('.dur-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.dur-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedDuration = parseInt(btn.dataset.sec);
  });
});

// ── Pipeline steps simulation ──
const PIPELINE_STEPS = [
  { id: 'step-lyrics',  label: '📝 Processing lyrics',                   duration: 1200 },
  { id: 'step-melody',  label: '🎹 Generating melody (MusicGen)',         duration: null  }, // real wait
  { id: 'step-voice',   label: '🎤 Synthesizing singing voice (Bark TTS)', duration: null },
  { id: 'step-merge',   label: '🔀 Merging audio tracks (FFmpeg)',         duration: 1500 },
  { id: 'step-export',  label: '📦 Exporting final MP3',                  duration: 800  },
];

function setStepActive(stepId) {
  PIPELINE_STEPS.forEach(s => {
    const el = document.getElementById(s.id);
    if (!el) return;
    if (s.id === stepId) {
      el.className = 'pipe-step active';
    } else if (PIPELINE_STEPS.indexOf(s) < PIPELINE_STEPS.findIndex(s2 => s2.id === stepId)) {
      el.className = 'pipe-step done';
    } else {
      el.className = 'pipe-step';
    }
  });
}

function setAllDone() {
  PIPELINE_STEPS.forEach(s => {
    const el = document.getElementById(s.id);
    if (el) el.className = 'pipe-step done';
  });
}

function setProgress(pct) {
  document.getElementById('progressFill').style.width = pct + '%';
}

function setStatus(msg) {
  document.getElementById('loadingStatus').textContent = msg;
}

// ── Generate ──
async function generateMusic() {
  const lyrics = lyricsTA.value.trim();
  if (!lyrics) {
    showError('Please enter some lyrics first! ✍️');
    return;
  }

  const style = document.getElementById('style').value;
  const btn = document.getElementById('generateBtn');

  // UI transition
  btn.disabled = true;
  hideAll();
  document.getElementById('loadingPanel').style.display = 'flex';

  // Reset pipeline UI
  PIPELINE_STEPS.forEach(s => {
    const el = document.getElementById(s.id);
    if (el) el.className = 'pipe-step';
  });
  setProgress(0);

  try {
    // Animate first step immediately
    setStepActive('step-lyrics');
    setStatus('Processing lyrics and building prompt...');
    setProgress(10);
    await delay(1000);

    setStepActive('step-melody');
    setStatus('Generating melody with Meta MusicGen...');
    setProgress(25);

    // Actual API call
    const response = await fetch(`${API_BASE}/generate-music`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        lyrics,
        style,
        mood: selectedMood,
        duration: selectedDuration
      })
    });

    setProgress(65);
    setStepActive('step-voice');
    setStatus('Synthesizing singing voice with Bark TTS...');
    await delay(800);

    setProgress(80);
    setStepActive('step-merge');
    setStatus('Merging audio with FFmpeg...');
    await delay(600);

    setProgress(95);
    setStepActive('step-export');
    setStatus('Exporting your song...');
    await delay(400);

    if (!response.ok) {
      const err = await response.json().catch(() => ({ error: 'Server error' }));
      throw new Error(err.error || `HTTP ${response.status}`);
    }

    const data = await response.json();
    setAllDone();
    setProgress(100);
    await delay(400);

    showOutput(data, style, selectedMood, selectedDuration);

  } catch (err) {
    console.error(err);
    // If backend not running, show a demo mode
    if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
      showDemoMode(style, selectedMood, selectedDuration);
    } else {
      showError(err.message || 'Generation failed. Check backend is running.');
    }
  } finally {
    btn.disabled = false;
  }
}

// ── Output display ──
function showOutput(data, style, mood, duration) {
  hideAll();
  const panel = document.getElementById('outputPanel');
  panel.style.display = 'block';

  const audioUrl = `${API_BASE}${data.audio_url}`;
  const player = document.getElementById('audioPlayer');
  player.src = audioUrl;
  player.onplay = () => document.getElementById('vinyl').classList.add('spinning');
  player.onpause = () => document.getElementById('vinyl').classList.remove('spinning');
  player.onended = () => document.getElementById('vinyl').classList.remove('spinning');

  document.getElementById('downloadBtn').href = audioUrl;
  document.getElementById('downloadBtn').download = data.filename || 'song.mp3';

  const styleMap = {
    pop: 'Pop', rap: 'Rap / Hip-Hop', sad: 'Sad / Indie',
    romantic: 'Romantic / R&B', edm: 'EDM', rock: 'Rock',
    jazz: 'Jazz', cinematic: 'Cinematic'
  };
  const moodMap = { happy: 'Happy', emotional: 'Emotional', aggressive: 'Aggressive', calm: 'Calm' };
  const durStr = duration >= 60 ? `${Math.floor(duration/60)} min ${duration%60?duration%60+'s':''}` : `${duration}s`;

  document.getElementById('trackTitle').textContent = data.title || 'AI Generated Song';
  document.getElementById('trackSub').textContent = `${styleMap[style] || style} • ${moodMap[mood] || mood}`;
  document.getElementById('outputMeta').textContent = `Duration: ${durStr}`;
}

// ── Demo mode (when backend not running) ──
function showDemoMode(style, mood, duration) {
  hideAll();
  const panel = document.getElementById('outputPanel');
  panel.style.display = 'block';

  // Use a royalty-free demo sound (sine wave data URI or silence)
  const demoAudio = generateSilentAudio(duration);
  const player = document.getElementById('audioPlayer');
  player.src = demoAudio;
  player.onplay = () => document.getElementById('vinyl').classList.add('spinning');
  player.onpause = () => document.getElementById('vinyl').classList.remove('spinning');

  const styleMap = {
    pop: 'Pop', rap: 'Rap / Hip-Hop', sad: 'Sad / Indie',
    romantic: 'Romantic / R&B', edm: 'EDM', rock: 'Rock',
    jazz: 'Jazz', cinematic: 'Cinematic'
  };
  const moodMap = { happy: 'Happy', emotional: 'Emotional', aggressive: 'Aggressive', calm: 'Calm' };
  const durStr = duration >= 60 ? `${Math.floor(duration/60)}m ${duration%60?duration%60+'s':''}` : `${duration}s`;

  document.getElementById('trackTitle').textContent = '🔌 Demo Mode — Start Backend';
  document.getElementById('trackSub').textContent = `${styleMap[style] || style} • ${moodMap[mood] || mood} • ${durStr}`;
  document.getElementById('outputMeta').textContent = 'Backend offline — showing UI demo';
  document.getElementById('downloadBtn').href = '#';
  document.getElementById('downloadBtn').style.opacity = '0.5';

  // Add warning
  const note = document.createElement('p');
  note.style.cssText = 'font-family: var(--font-mono); font-size: 0.72rem; color: #f59e0b; text-align: center;';
  note.textContent = '⚠ Backend not running. Start Flask server: cd backend && python app.py';
  document.querySelector('.player-card').appendChild(note);
}

// Generate a short WAV silence for demo
function generateSilentAudio(durationSecs) {
  const sampleRate = 8000;
  const numSamples = Math.min(sampleRate * durationSecs, sampleRate * 5); // max 5s for demo
  const buffer = new ArrayBuffer(44 + numSamples * 2);
  const view = new DataView(buffer);
  // WAV header
  const writeStr = (offset, str) => str.split('').forEach((c, i) => view.setUint8(offset + i, c.charCodeAt(0)));
  writeStr(0, 'RIFF'); view.setUint32(4, 36 + numSamples * 2, true);
  writeStr(8, 'WAVE'); writeStr(12, 'fmt ');
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true); view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  writeStr(36, 'data'); view.setUint32(40, numSamples * 2, true);
  // Silent samples
  for (let i = 0; i < numSamples; i++) view.setInt16(44 + i * 2, 0, true);
  const blob = new Blob([buffer], { type: 'audio/wav' });
  return URL.createObjectURL(blob);
}

// ── Helpers ──
function showError(msg) {
  hideAll();
  const panel = document.getElementById('errorPanel');
  panel.style.display = 'flex';
  document.getElementById('errorMsg').textContent = msg;
}

function resetUI() {
  hideAll();
  document.getElementById('generateBtn').disabled = false;
  setProgress(0);
  PIPELINE_STEPS.forEach(s => {
    const el = document.getElementById(s.id);
    if (el) el.className = 'pipe-step';
  });
  // Remove any demo warnings
  document.querySelectorAll('.player-card > p').forEach(p => p.remove());
}

function hideAll() {
  ['loadingPanel', 'outputPanel', 'errorPanel'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = 'none';
  });
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)); }

// ── Keyboard shortcut: Ctrl+Enter to generate ──
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') generateMusic();
});
