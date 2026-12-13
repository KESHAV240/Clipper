# 🎬 Viral Clipper

Paste a YouTube link → get **5+ vertical (1080x1920, 9:16) clips** with word-by-word captions, a hook title, and a ready-to-post caption + hashtags. Made for YouTube Shorts, Instagram Reels and TikTok.

## How it works
- **Download** the video with `yt-dlp`
- **Transcribe** speech with `faster-whisper` (runs on your PC, free)
- **Pick viral moments** with an AI (Llama 3.3 70B via free Groq API)
- **Cut + crop to 9:16 + burn captions** with `ffmpeg`
- No AI key? It still works using a keyword-based backup picker

## Setup (one time)
1. Install **Python 3.10+** → https://www.python.org/downloads/ (tick "Add to PATH" on Windows)
2. Install **ffmpeg**
   - Windows: `winget install ffmpeg`
   - Mac: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
3. Get a free AI key at https://console.groq.com/keys
4. In this folder, run:
   ```
   python -m venv venv
   venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and paste your key in `LLM_API_KEY`

## Run
- Web app: `streamlit run app.py` → opens in your browser
- Or command line: `python run.py "https://youtu.be/VIDEO_ID" --clips 5`

Clips are saved in `outputs/<video_id>/` with `clips.csv` (titles, captions, hashtags).

## Options
- `--mode crop` fills the screen (best for single speaker)
- `--mode blur` keeps the full video with a blurred background (best for podcasts / 2 people)
- `WHISPER_MODEL` in `.env`: `tiny` (fastest) → `small` (default) → `medium` (most accurate)
- Use Ollama instead of Groq: set `LLM_BASE_URL=http://localhost:11434/v1`, `LLM_MODEL=llama3.1`, `LLM_API_KEY=ollama`

## Problems?
- **Download fails** → `pip install -U yt-dlp`; if YouTube asks to sign in, add `COOKIES_BROWSER=chrome` to `.env`
- **Slow** → use `WHISPER_MODEL=base`; a 1-hour video can take 10-30 min on CPU
- **"ffmpeg not found"** → reinstall ffmpeg and restart the terminal

## Earning money - please read
- Only clip videos you have **permission** to use. Reposting others' content without permission can cause copyright strikes and demonetization.
- Safe ways: clip for creators who run **clipping programs** (they pay per view), or clip your own / licensed / Creative Commons videos.
- Always check clips before posting. AI picks are good, not perfect.
