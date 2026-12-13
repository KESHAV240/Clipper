"""Web UI:  streamlit run app.py"""
from pathlib import Path

import streamlit as st

from clipper.pipeline import run

st.set_page_config(page_title="Viral Clipper", page_icon="🎬", layout="wide")
st.title("🎬 Viral Clipper")
st.caption("Paste a YouTube link -> get vertical (9:16) clips with captions, ready for Shorts & Reels.")

url = st.text_input("YouTube link", placeholder="https://www.youtube.com/watch?v=...")
c1, c2, c3, c4 = st.columns(4)
n = c1.slider("Number of clips", 5, 10, 5)
mode = c2.selectbox("Video style", ["crop", "blur"], help="crop = fills the screen. blur = full video with blurred background.")
max_len = c3.slider("Max clip length (sec)", 30, 90, 60)
wm = c4.selectbox("Speech model", ["tiny", "base", "small", "medium"], index=2)

if st.button("Make clips", type="primary", disabled=not url):
    with st.status("Working...", expanded=True) as status:
        try:
            results = run(url, n, mode, 25, max_len, wm, progress=st.write)
            status.update(label="Done!", state="complete")
            st.session_state["results"] = results
        except Exception as e:
            status.update(label="Something went wrong", state="error")
            st.error(str(e))

for r in st.session_state.get("results", []):
    with st.container(border=True):
        left, right = st.columns([1, 2])
        left.video(r["file"])
        right.subheader(f"{r['title']}  ·  score {r['score']}")
        right.write(f"**Why it works:** {r['reason']}")
        right.write(f"**Length:** {r['end'] - r['start']:.0f}s")
        right.text_area("Caption to post", r["caption"], key=r["file"], height=110)
        right.download_button("⬇️ Download clip", Path(r["file"]).read_bytes(),
                              file_name=Path(r["file"]).name, mime="video/mp4", key="d" + r["file"])
