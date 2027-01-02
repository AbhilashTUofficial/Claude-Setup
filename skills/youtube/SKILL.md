---
name: youtube
description: "Opens a terminal window with a YouTube download tool, where the user sees the formats (audio + video, audio only, video only, with sizes) and downloads the one they choose. Use on /youtube {link}, when the user pastes a YouTube link on its own, or asks to download, save or convert a YouTube video, Short or its audio. Accepts --audio-only, --video-only and a resolution such as --720 or --1080. Not for summarising or answering questions about a video."
---

# youtube

Open the tool in its own terminal window. The user chooses and downloads
there; you only open it.

```
python "<this skill's folder>/scripts/yt.py" --window '<link>' [options]
```

Pass on only the link and options the user gave. With no link, leave it out:
the window asks for one.

| User gives | Window does |
|---|---|
| Only a link | lists the formats and asks which one |
| `--audio-only` | saves an MP3 (`--format m4a`, `opus`, `flac` or `wav` for another type) |
| `--720`, `--1080` ... | saves an MP4 with sound |
| `--video-only` | saves video without sound; a resolution can be added |
| `--id 251` or `--id 303+251` | saves that format, or joins video and audio |
| `--out "<folder>"` | saves there instead of `~/Music` or `~/Videos` |

Then say in one line that the window is open, and stop. Don't wait for it, and
don't run the download yourself. On macOS and Linux the script prints a command
instead of opening a window; give that to the user.

## If the user reports a problem

- Missing yt-dlp or ffmpeg: give the install command the script prints.
- "Sign in", 403 or missing formats: suggest `winget upgrade yt-dlp.yt-dlp`, or
  the package manager used on that machine, then trying again.
- Private, members-only, paid, age-restricted or DRM-protected video: say the
  tool can't download it. Do not suggest cookies, logins or other workarounds.

YouTube's terms don't allow downloading without permission. Mention it if the
user asks whether it is allowed.
