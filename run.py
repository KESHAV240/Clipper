"""Command line version:  python run.py "https://youtu.be/VIDEO_ID" --clips 5"""
import argparse

from clipper.pipeline import run

p = argparse.ArgumentParser(description="Turn a YouTube video into viral Shorts/Reels clips")
p.add_argument("url")
p.add_argument("--clips", type=int, default=5, help="how many clips (default 5)")
p.add_argument("--mode", choices=["crop", "blur"], default="crop")
p.add_argument("--min", type=int, default=25, help="min clip seconds")
p.add_argument("--max", type=int, default=60, help="max clip seconds")
p.add_argument("--whisper", default=None, help="tiny/base/small/medium")
a = p.parse_args()

for r in run(a.url, a.clips, a.mode, a.min, a.max, a.whisper):
    print(f"\n[{r['score']}] {r['title']}\n  {r['file']}\n  {r['reason']}")
