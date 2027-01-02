#!/usr/bin/env python3
"""List or download the formats of one YouTube video, using yt-dlp and ffmpeg."""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

INSTALL = {
    "yt-dlp": "winget install yt-dlp.yt-dlp   (macOS: brew install yt-dlp)",
    "ffmpeg": "winget install yt-dlp.FFmpeg   (macOS: brew install ffmpeg)",
}


def video_id(url):
    """The 11-character ID of a YouTube link, or None. Playlists alone have none."""
    u = urlparse(url if "://" in url else "https://" + url)
    host = (u.hostname or "").lower()
    parts = [p for p in u.path.split("/") if p]
    found = None
    if u.scheme not in ("http", "https"):
        return None
    if host == "youtu.be":
        found = parts[0] if parts else None
    elif host == "youtube.com" or host.endswith(".youtube.com"):
        if parts[:1] == ["watch"]:
            found = parse_qs(u.query).get("v", [None])[0]
        elif len(parts) > 1 and parts[0] in ("shorts", "live", "embed"):
            found = parts[1]
    return found if found and re.fullmatch(r"[\w-]{11}", found) else None


def has_video(f):
    return f.get("vcodec") not in (None, "none")


def has_audio(f):
    return f.get("acodec") not in (None, "none")


def res(f):
    """720 for 1280x720, and also for an upright 720x1280 Short."""
    return min(f.get("width") or 10**6, f.get("height") or 0)


def size(f):
    return f.get("filesize") or f.get("filesize_approx")


def codec(name):
    for prefix, label in (("avc", "H.264"), ("vp9", "VP9"), ("vp09", "VP9"), ("av01", "AV1"),
                          ("mp4a", "AAC"), ("opus", "Opus"), ("ac-3", "AC-3"), ("ec-3", "E-AC-3")):
        if (name or "").lower().startswith(prefix):
            return label
    return name or "?"


def split(info):
    """(video-only, audio-only, combined) formats; playlist streams only if nothing else exists."""
    usable = [f for f in info.get("formats") or []
              if (has_video(f) or has_audio(f)) and not f.get("has_drm")]
    usable = [f for f in usable if "m3u8" not in (f.get("protocol") or "")] or usable
    return ([f for f in usable if has_video(f) and not has_audio(f)],
            [f for f in usable if has_audio(f) and not has_video(f)],
            [f for f in usable if has_audio(f) and has_video(f)])


def best_audio(audio, aac=False):
    """Original language, normal loudness, stereo, then quality."""
    return max(audio, default=None, key=lambda f: (
        f.get("language_preference") or -1,
        "-drc" not in f["format_id"],
        (f.get("audio_channels") or 2) <= 2,
        aac and codec(f["acodec"]) == "AAC",
        f.get("quality") or 0,
        f.get("abr") or 0))


def best_video(video, want=None):
    """Nearest resolution not above `want` (else the smallest), in the most playable codec."""
    if not video:
        return None
    sizes = {res(f) for f in video}
    fits = [s for s in sizes if want is None or s <= want]
    target = max(fits) if fits else min(sizes)
    order = {"H.264": 2, "VP9": 1}
    return max((f for f in video if res(f) == target), key=lambda f: (
        order.get(codec(f["vcodec"]), 0), f.get("fps") or 0, f.get("tbr") or 0))


def mb(n):
    if not n:
        return "size unknown"
    return f"{n / 1e9:.2f} GB" if n >= 1e9 else f"{n / 1e6:.1f} MB"


def total(*formats):
    sizes = [size(f) for f in formats]
    return sum(sizes) if all(sizes) else None


def label(f):
    fps = round(f.get("fps") or 0)
    return f"{res(f)}p" + (str(fps) if fps > 30 else "")


def clean(text):
    return "".join(c if c.isprintable() else " " for c in text or "")


def show(info):
    video, audio, combined = split(info)
    secs = int(info.get("duration") or 0)
    print(f"{clean(info.get('title'))}\n{clean(info.get('uploader'))}, "
          f"{secs // 3600}:{secs // 60 % 60:02}:{secs % 60:02}")
    sound = best_audio(audio, aac=True)

    print("\nAUDIO + VIDEO (MP4)")
    if video and sound:
        for r in sorted({res(f) for f in video}, reverse=True):
            v = best_video(video, r)
            print(f"  --{r:<6}{label(v):<9}{codec(v['vcodec']):<7}{mb(total(v, sound))}")
    else:
        for f in combined:
            print(f"  --id {f['format_id']:<5}{label(f):<9}{codec(f['vcodec']):<7}{mb(size(f))}")

    print("\nAUDIO ONLY")
    if best_audio(audio):
        print(f"  --audio-only   MP3 192k       about {mb(secs * 24000)}")
    for f in sorted(audio, key=lambda f: -(f.get("abr") or 0)):
        if "-drc" in f["format_id"] or not f.get("abr"):
            continue
        extra = " surround" if (f.get("audio_channels") or 2) > 2 else ""
        lang = f" {f['language']}" if len({a.get("language") for a in audio}) > 1 and f.get("language") else ""
        print(f"  --id {f['format_id']:<10}{f['ext']:<5}{codec(f['acodec']):<7}"
              f"{round(f['abr'])}k  {mb(size(f))}{extra}{lang}")

    print("\nVIDEO ONLY (no sound)")
    for f in sorted(video, key=lambda f: (-res(f), codec(f["vcodec"]), -(f.get("fps") or 0))):
        print(f"  --id {f['format_id']:<10}{label(f):<9}{f['ext']:<5}{codec(f['vcodec']):<7}{mb(size(f))}")


def choose(info, a):
    """(yt-dlp format string, extra arguments, file name ending, is audio, note)"""
    video, audio, combined = split(info)
    if a.id:
        by_id = {f["format_id"]: f for f in video + audio + combined}
        picked = a.id.split("+")
        missing = [i for i in picked if i not in by_id]
        if missing:
            sys.exit(f"No format {missing[0]} for this video. Run without options to see the list.")
        only_audio = not any(has_video(by_id[i]) for i in picked)
        extra = ["--merge-output-format", "mp4/mkv"] if len(picked) > 1 else []
        return a.id, extra, " " + a.id, only_audio, ""
    if a.audio_only:
        f = best_audio(audio, aac=a.format == "m4a") or next(iter(combined), None)
        if not f:
            sys.exit("This video has no downloadable audio.")
        extra = ["-x", "--audio-format", a.format]
        if a.format in ("mp3", "m4a", "opus"):
            extra += ["--audio-quality", "192K"]
        return f["format_id"], extra, "", True, ""
    v, sound = best_video(video, a.height), best_audio(audio, aac=True)
    if a.video_only or sound:
        pick = [v] if a.video_only else [v, sound]
    else:
        v = best_video(combined, a.height)
        pick = [v]
    if not v:
        sys.exit("This video has no matching downloadable format.")
    note = f"{a.height}p is not available; using {res(v)}p." if a.height and res(v) != a.height else ""
    ending = f" {label(v)}" + (" no sound" if a.video_only else "")
    return "+".join(f["format_id"] for f in pick), ["--merge-output-format", "mp4"], ending, False, note


def run(args, **kw):
    return subprocess.run(["yt-dlp", "--ignore-config", "--no-playlist", "--color", "never",
                           "--encoding", "utf-8", *args], encoding="utf-8", errors="replace", **kw)


def parse(argv):
    # Turn --720 into --height=720, so any resolution works.
    argv = [re.sub(r"^--(\d{3,4})p?$", r"--height=\1", arg) for arg in argv]
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                epilog="Any resolution works as an option: --480, --720, --1080 ...")
    p.add_argument("url", nargs="?")
    p.add_argument("--window", action="store_true", help="open a new terminal window and run there")
    p.add_argument("--stay", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--audio-only", action="store_true")
    p.add_argument("--video-only", action="store_true")
    p.add_argument("--height", type=int, metavar="N", help="same as --N")
    p.add_argument("--id", help="format ID from the list, or VIDEO+AUDIO")
    p.add_argument("--format", choices=["mp3", "m4a", "opus", "flac", "wav"],
                   help="audio format for --audio-only (default mp3)")
    p.add_argument("--out", help="folder to save in")
    a = p.parse_args(argv)
    if a.audio_only and (a.video_only or a.height):
        p.error("--audio-only cannot be combined with a resolution or --video-only")
    if a.id and (a.audio_only or a.video_only or a.height):
        p.error("--id cannot be combined with other choices")
    if a.id and not re.fullmatch(r"[\w-]+(\+[\w-]+)?", a.id):
        p.error("--id looks like 251 or 303+251")
    if a.format and not a.audio_only:
        p.error("--format needs --audio-only")
    a.format = a.format or "mp3"
    a.chosen = bool(a.audio_only or a.video_only or a.height or a.id)
    return a


def answer_to_args(answer, info):
    """What the user typed at the prompt, as options: 720, audio, 251, or the options themselves."""
    words = answer.split()
    if len(words) != 1 or words[0].startswith("-"):
        return words
    word = words[0].lower()
    if word in ("audio", "mp3"):
        return ["--audio-only"]
    height = re.fullmatch(r"(\d{3,4})p?", word)
    if height and int(height[1]) in {res(f) for f in info.get("formats") or [] if has_video(f)}:
        return [f"--height={height[1]}"]
    return [f"--id={words[0]}"]


def download(info, raw, a):
    fmt, extra, ending, is_audio, note = choose(info, a)
    if note:
        print(note)
    folder = Path(a.out).expanduser() if a.out else Path.home() / ("Music" if is_audio else "Videos")
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        # Reuse the details already fetched, so YouTube is asked only once.
        saved, result = Path(tmp, "info.json"), Path(tmp, "path.txt")
        saved.write_text(raw, encoding="utf-8")
        done = run(["--load-info-json", str(saved), "-f", fmt, *extra, "--no-overwrites", "--quiet",
                    "--progress" if sys.stdout.isatty() else "--no-progress",
                    "--print-to-file", "after_move:filepath", str(result),
                    "-P", str(folder), "-o", f"%(title).150B [%(id)s]{ending}.%(ext)s"])
        lines = result.read_text(encoding="utf-8").splitlines() if result.is_file() else []
    path = Path(lines[-1]) if lines else None
    if done.returncode or not path or not path.is_file():
        sys.exit("Download failed (see the message above).")
    print(f"Saved: {path}\nSize: {mb(path.stat().st_size)}")


def open_window(a, argv):
    """Run this script again in a terminal window of its own."""
    args = [x for x in argv if x not in ("--window", a.url)]
    if a.url:
        args.insert(0, f"https://www.youtube.com/watch?v={video_id(a.url)}")
    if os.name != "nt":
        print("Run this in a terminal:\n" + shlex.join(["python3", os.path.abspath(__file__), *args]))
        return
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--stay", *args],
                     cwd=Path.home(), creationflags=subprocess.CREATE_NEW_CONSOLE)
    print("Opened a terminal window.")


def work(a, argv):
    asking = sys.stdin.isatty() and sys.stdout.isatty()
    if not a.url and asking and not a.window:
        a.url = input("Paste a YouTube link: ").strip()
    if (a.url or not a.window) and not video_id(a.url or ""):
        sys.exit("That is not a link to one YouTube video.")
    for tool, how in INSTALL.items():
        if not shutil.which(tool):
            sys.exit(f"{tool} is not installed. Install it with: {how}")
    if a.window:
        return open_window(a, argv)

    print("Asking YouTube for the formats...", file=sys.stderr)
    got = run(["-J", "--no-warnings", "--", f"https://www.youtube.com/watch?v={video_id(a.url)}"],
              stdout=subprocess.PIPE)
    if got.returncode or not got.stdout.strip():
        sys.exit("YouTube did not return this video (see the message above).")
    info = json.loads(got.stdout)
    if info.get("is_live") or info.get("live_status") == "is_upcoming":
        sys.exit("This is a live or upcoming stream. Try again after it ends.")
    if a.chosen:
        return download(info, got.stdout, a)
    show(info)
    while asking:
        answer = input("\nType 720, audio, an ID such as 251, or an option from the list.\n"
                       "Press Enter to finish: ").strip()
        if not answer:
            return
        try:
            choice = parse(answer_to_args(answer, info))
            choice.out = choice.out or a.out
            if choice.chosen:
                download(info, got.stdout, choice)
        except SystemExit as e:  # a wrong choice should not close the window
            if isinstance(e.code, str):
                print(e.code)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    a = parse(sys.argv[1:])
    try:
        work(a, sys.argv[1:])
    except SystemExit as e:
        if not a.stay:
            raise
        print(e.code)
        a.chosen = True
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped.")
    if a.stay and a.chosen:
        input("\nPress Enter to close.")


if __name__ == "__main__":
    main()
