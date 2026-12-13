"""Step 1: download the YouTube video."""
import os
from pathlib import Path

import yt_dlp


def download(url: str, out_dir: str = "downloads"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    opts = {
        "format": "bv*[height<=1080]+ba/b[height<=1080]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(out / "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    browser = os.getenv("COOKIES_BROWSER")
    if browser:
        opts["cookiesfrombrowser"] = (browser,)

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        path = Path(ydl.prepare_filename(info)).with_suffix(".mp4")

    return path, info.get("title", "video"), info.get("id", path.stem)
