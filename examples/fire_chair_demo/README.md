# The Fire Chair — code-drawn cartoon demo

15s 1280x720 demo: every frame drawn with pycairo, BGM and SFX synthesised with numpy (no AI or stock assets).

```bash
pip install pycairo numpy
python3 audio.py mix.wav
python3 anim.py video.mp4            # or: python3 anim.py prev/p 2.0 7.5  (preview stills)
ffmpeg -i video.mp4 -i mix.wav -c:v copy -af "loudnorm=I=-15:TP=-1.5:LRA=11" -c:a aac -b:a 192k -shortest fire_chair_demo.mp4
```
