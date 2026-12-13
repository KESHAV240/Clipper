"""Step 3: pick the most viral moments.

Uses an LLM (Groq / OpenAI / Ollama - anything OpenAI-compatible).
If no API key is set or the AI fails, a simple keyword-based fallback is used,
so the app ALWAYS returns clips.
"""
import json
import os
import re
import time

HOOK_WORDS = {
    "secret", "never", "always", "mistake", "truth", "why", "how", "best", "worst",
    "biggest", "crazy", "insane", "shocking", "stop", "warning", "free", "money",
    "million", "billion", "nobody", "everyone", "actually", "lesson", "wrong",
    "focus", "hack", "rule", "fear", "success", "fail", "failure", "love", "hate",
}

PROMPT = """You are a viral short-form video editor (TikTok / Reels / YouTube Shorts).
Below is a transcript with timestamps in seconds, formatted like: [12.5] sentence.

Pick the {k} BEST moments that would go viral as standalone clips.
Rules:
- Each clip must be between {min_len} and {max_len} seconds long.
- It must start at the beginning of a sentence with a STRONG HOOK (bold claim, question, surprise, story start).
- It must end at the end of a sentence and make sense on its own (no context needed).
- Prefer emotion, strong opinions, surprising facts, useful tips, funny or dramatic moments.
- Clips must not overlap.
- "start" and "end" are seconds taken from the transcript timestamps.

Return ONLY valid JSON in this exact shape:
{{"clips":[{{"start":0.0,"end":0.0,"title":"catchy title under 60 chars","hook":"on-screen hook text, max 8 words","score":0-100,"reason":"why it will go viral","hashtags":["#shorts","#example"]}}]}}

TRANSCRIPT:
{transcript}
"""


# ---------- helpers ----------
def _chunks(segments, chunk_seconds=600):
    cur, start = [], None
    for s in segments:
        if start is None:
            start = s["start"]
        cur.append(s)
        if s["end"] - start >= chunk_seconds:
            yield cur
            cur, start = [], None
    if cur:
        yield cur


def _fmt(segs):
    return "\n".join(f"[{s['start']:.1f}] {s['text']}" for s in segs)


def _snap(clip, segments, min_len, max_len):
    """Snap start/end to real sentence boundaries and enforce length limits."""
    starts = [s for s in segments if s["start"] <= clip["start"] + 0.5]
    first = starts[-1] if starts else segments[0]
    start = first["start"]

    end, last_ok = None, None
    for s in segments:
        if s["end"] <= start:
            continue
        if s["end"] - start > max_len:
            break
        last_ok = s["end"]
        if s["end"] >= clip["end"] - 0.5 and s["end"] - start >= min_len:
            end = s["end"]
            break
    end = end or last_ok
    if end is None or end - start < min_len * 0.6:
        return None
    return {**clip, "start": round(start, 2), "end": round(end, 2)}


def _overlaps(a, b):
    return a["start"] < b["end"] and b["start"] < a["end"]


def _dedupe_top(clips, n):
    clips = sorted(clips, key=lambda c: c.get("score", 0), reverse=True)
    chosen = []
    for c in clips:
        if not any(_overlaps(c, o) for o in chosen):
            chosen.append(c)
        if len(chosen) == n:
            break
    return sorted(chosen, key=lambda c: c["start"])


# ---------- LLM ----------
def _llm_candidates(segments, n, min_len, max_len):
    from openai import OpenAI

    key = os.getenv("LLM_API_KEY")
    if not key:
        return []
    client = OpenAI(api_key=key, base_url=os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1"))
    model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")

    out = []
    for chunk in _chunks(segments):
        prompt = PROMPT.format(k=3, min_len=min_len, max_len=max_len, transcript=_fmt(chunk))
        for attempt in range(3):
            try:
                resp = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.4,
                    response_format={"type": "json_object"},
                )
                text = resp.choices[0].message.content
                data = json.loads(text[text.find("{"): text.rfind("}") + 1])
                out.extend(data.get("clips", []))
                break
            except Exception as e:  # rate limit / bad JSON -> wait and retry
                print(f"  AI retry {attempt + 1}/3: {e}")
                time.sleep(5 * (attempt + 1))
    return out


# ---------- fallback ----------
def _heuristic_candidates(segments, min_len, max_len):
    target = (min_len + max_len) / 2
    out = []
    for i, first in enumerate(segments):
        j, text = i, []
        while j < len(segments) and segments[j]["end"] - first["start"] <= target:
            text.append(segments[j]["text"])
            j += 1
        if j == i:
            continue
        end = segments[j - 1]["end"]
        if end - first["start"] < min_len:
            continue
        joined = " ".join(text).lower()
        words = re.findall(r"[a-z']+", joined)
        score = sum(w in HOOK_WORDS for w in words) * 4
        score += joined.count("?") * 3 + joined.count("!") * 2
        score += len(re.findall(r"\d+", joined)) * 2
        score += 6 if re.match(r"(why|how|what|stop|never|the )", first["text"].lower()) else 0
        score += min(len(words) / (end - first["start"]), 4) * 3  # fast, dense speech
        title = first["text"][:60]
        out.append({
            "start": first["start"], "end": end, "title": title,
            "hook": " ".join(first["text"].split()[:8]), "score": min(100, int(score * 3)),
            "reason": "Keyword / energy based pick (no AI key set).",
            "hashtags": ["#shorts", "#reels", "#viral"],
        })
    return out


# ---------- public ----------
def pick_clips(segments, n=5, min_len=25, max_len=60):
    candidates = []
    try:
        candidates = _llm_candidates(segments, n, min_len, max_len)
    except Exception as e:
        print(f"AI selection failed, using fallback: {e}")

    snapped = []
    for c in candidates:
        try:
            c["start"], c["end"] = float(c["start"]), float(c["end"])
            c.setdefault("score", 50)
            s = _snap(c, segments, min_len, max_len)
            if s:
                snapped.append(s)
        except (KeyError, ValueError, TypeError):
            continue

    chosen = _dedupe_top(snapped, n)

    if len(chosen) < n:  # top up with fallback picks
        fallback = _heuristic_candidates(segments, min_len, max_len)
        pool = chosen[:]
        for c in sorted(fallback, key=lambda c: c["score"], reverse=True):
            if not any(_overlaps(c, o) for o in pool):
                pool.append(c)
            if len(pool) == n:
                break
        chosen = sorted(pool, key=lambda c: c["start"])
    return chosen
