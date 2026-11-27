# The Fire Chair — full code-drawn cartoon (1:45)

A legend told in 12 scenes. Every frame is drawn with pycairo (puppet characters with cel shading),
narration is offline Kokoro TTS (`bm_george`), music and SFX are synthesised with numpy.

| file | what |
|---|---|
| `script.py` | narration per scene |
| `tts.py` | voice-over + `timing.json` (scene starts, sentence times, lip-sync envelope) |
| `lib.py` / `chars.py` | drawing helpers, characters (Bertrand, Jacques, villagers, guard, tax collector, executioner), props |
| `film.py` | 12 scenes, cameras, night lighting, captions, grain → video |
| `audio.py` | per-scene BGM, SFX cues, ducking under the voice → `mix.wav` |

```bash
pip install pycairo numpy soundfile kokoro-onnx
# model files: kokoro-v1.0.int8.onnx + voices-v1.0.bin from github.com/thewh1teagle/kokoro-onnx releases
python3 tts.py kokoro-v1.0.int8.onnx voices-v1.0.bin build
python3 film.py build/timing.json build/video.mp4          # preview stills: film.py build/timing.json build/p 12.5 40
python3 audio.py build/timing.json build/vo.wav build/mix.wav
ffmpeg -i build/video.mp4 -i build/mix.wav -c:v libx264 -crf 25 -af loudnorm=I=-15:TP=-1.5 -c:a aac -b:a 192k -shortest the_fire_chair.mp4
```
