"""Step 2: speech -> text with word-level timestamps (faster-whisper, runs locally)."""
import json
from pathlib import Path


def transcribe(video_path, model_size: str = "small"):
    video_path = Path(video_path)
    cache = video_path.with_suffix(".transcript.json")
    if cache.exists():  # don't redo work for the same video
        return json.loads(cache.read_text(encoding="utf-8"))

    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="auto", compute_type="int8")
    segments, info = model.transcribe(
        str(video_path), word_timestamps=True, vad_filter=True
    )

    segs, words = [], []
    for s in segments:
        segs.append({"start": s.start, "end": s.end, "text": s.text.strip()})
        for w in s.words or []:
            words.append({"word": w.word.strip(), "start": w.start, "end": w.end})

    data = {"language": info.language, "segments": segs, "words": words}
    cache.write_text(json.dumps(data), encoding="utf-8")
    return data
