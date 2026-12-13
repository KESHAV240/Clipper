"""Glue: link -> download -> transcribe -> pick -> render -> save info."""
import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from .downloader import download
from .render import render_clip
from .selector import pick_clips
from .transcribe import transcribe

load_dotenv()


def run(url, n_clips=5, mode="crop", min_len=25, max_len=60,
        whisper_model=None, out_root="outputs", progress=print):
    whisper_model = whisper_model or os.getenv("WHISPER_MODEL", "small")

    progress("1/4 Downloading video...")
    video, title, vid = download(url)

    progress(f"2/4 Transcribing speech (model: {whisper_model})... first run downloads the model")
    tr = transcribe(video, whisper_model)
    if not tr["segments"]:
        raise RuntimeError("No speech found in this video - try a video with talking.")

    progress("3/4 Finding the most viral moments...")
    clips = pick_clips(tr["segments"], n_clips, min_len, max_len)

    out_dir = Path(out_root) / vid
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for i, c in enumerate(clips, 1):
        progress(f"4/4 Rendering clip {i}/{len(clips)}...")
        f = render_clip(video, tr["words"], c, out_dir, i, mode)
        tags = " ".join(c.get("hashtags") or ["#shorts", "#reels"])
        results.append({
            "file": str(f), "title": c.get("title", f"Clip {i}"), "hook": c.get("hook", ""),
            "score": c.get("score", 0), "reason": c.get("reason", ""),
            "start": c["start"], "end": c["end"],
            "caption": f"{c.get('title', '')}\n\n{tags}",
        })

    (out_dir / "clips.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    with open(out_dir / "clips.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    progress(f"Done! {len(results)} clips saved in {out_dir}")
    return results
