# The Fire Chair — comic-book version

Motion-comic render of `../fire_chair_full`: same scenes, narration and soundtrack, plus
posterized colour, halftone/Ben-Day dots, panel framing with slide-in transitions,
yellow narration boxes, speech bubbles / shout bursts, SFX lettering and speed lines.

```bash
cp fonts/*.ttf ~/.fonts/ && fc-cache -f        # Bangers + Comic Neue (SIL OFL)
python3 comic.py ../fire_chair_full/build/timing.json build/comic.mp4     # stills: add times after the output prefix
ffmpeg -i build/comic.mp4 -i ../fire_chair_full/build/mix.wav -c:v libx264 -crf 24 -af loudnorm=I=-15:TP=-1.5 -c:a aac -shortest the_fire_chair_comic.mp4
```
`comic_mock.py` makes the single static sample page (`sample_page.png`).
