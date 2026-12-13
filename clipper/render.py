"""Step 4: cut each clip, make it vertical 9:16 (1080x1920) and burn in captions."""
import re
import subprocess
from pathlib import Path

W, H = 1080, 1920


def _t(sec: float) -> str:
    sec = max(sec, 0)
    h, m = int(sec // 3600), int(sec % 3600 // 60)
    return f"{h}:{m:02d}:{sec % 60:05.2f}"


def _clean(word: str) -> str:
    return re.sub(r"[{}\\]", "", word).upper()


def _wrap(text: str, width: int = 20) -> str:
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    return "\\N".join(lines)


def make_ass(words, clip_start, clip_end, hook, path, show_hook=True):
    """Word-by-word captions (3 words at a time, active word in yellow) + hook text on top."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Arial,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,2,2,60,60,520,1
Style: Hook,Arial,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,3,4,0,8,70,70,260,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    ev = []
    if show_hook and hook:
        ev.append(f"Dialogue: 0,{_t(0)},{_t(min(3.5, clip_end - clip_start))},Hook,,0,0,0,,{_wrap(hook.upper(), 22)}")

    cw = [w for w in words if w["start"] >= clip_start - 0.05 and w["end"] <= clip_end + 0.3]
    for i in range(0, len(cw), 3):
        group = cw[i:i + 3]
        for k, w in enumerate(group):
            s = w["start"] - clip_start
            if k + 1 < len(group):
                e = group[k + 1]["start"] - clip_start
            else:
                e = w["end"] - clip_start + 0.25
                if i + 3 < len(cw):
                    e = min(e, cw[i + 3]["start"] - clip_start)
            parts = []
            for j, g in enumerate(group):
                txt = _clean(g["word"])
                parts.append(f"{{\\c&H0000FFFF&}}{txt}{{\\c&HFFFFFF&}}" if j == k else txt)
            ev.append(f"Dialogue: 1,{_t(s)},{_t(max(e, s + 0.05))},Cap,,0,0,0,,{' '.join(parts)}")

    Path(path).write_text(header + "\n".join(ev) + "\n", encoding="utf-8")


def render_clip(video, words, clip, out_dir, index, mode="crop", show_hook=True):
    """mode='crop'  -> fills the screen (centre crop)
       mode='blur'  -> whole video fitted in the middle with a blurred background"""
    out_dir = Path(out_dir)
    ass_name, mp4_name = f"clip_{index:02d}.ass", f"clip_{index:02d}.mp4"
    dur = clip["end"] - clip["start"]
    make_ass(words, clip["start"], clip["end"], clip.get("hook", ""), out_dir / ass_name, show_hook)

    if mode == "blur":
        vf = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5[b];"
            f"[fg]scale={W}:-2[f];"
            f"[b][f]overlay=(W-w)/2:(H-h)/2,subtitles={ass_name}[v]"
        )
        vargs = ["-filter_complex", vf, "-map", "[v]", "-map", "0:a?"]
    else:
        vf = f"crop='trunc(ih*9/16/2)*2':ih,scale={W}:{H}:flags=lanczos,subtitles={ass_name}"
        vargs = ["-vf", vf]

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{clip['start']:.2f}", "-i", str(Path(video).resolve()), "-t", f"{dur:.2f}",
        *vargs,
        "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", mp4_name,
    ]
    # run inside out_dir so the subtitle path needs no escaping
    subprocess.run(cmd, cwd=out_dir, check=True)
    return out_dir / mp4_name
