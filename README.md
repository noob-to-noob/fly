# What a fly sees

![What a fly sees](cover.jpg)

A short cartoon where every model, hair and sound is made by 797 lines of Python. Blender draws the picture.

[Watch the video](https://youtube.com/shorts/1eP3hIvKar4)

## What I asked

I wanted to know what a fly sees when you try to swat it.

## How to build

This one is not a web page. You need Python 3.13 and ffmpeg.

```bash
pip install -r requirements.txt
./build.sh
```

On two CPU cores it takes about an hour. Finished frames are kept in `r/`, so you can stop and continue.

| File | What is inside |
|---|---|
| `scene.py` | models, materials, light |
| `anim.py` | animation and cameras |
| `render.py` | frames, `--blend` saves Blender files |
| `comp.py` | captions, edit, the compound eye |
| `snd.py` | all the sound, the buzz is 15 sine waves |

Fonts in `fonts/` are under the SIL Open Font License.

> **Noob note #3.** No idea what to ask? Take a stupid question you really want answered.

---
**[More things a noob asked an AI to build](https://github.com/noob-to-noob)** · [The channel, AI, Noob to Noob](https://www.youtube.com/@AINoobToNoob) · [New to GitHub? Start here](https://github.com/noob-to-noob/start-here)
