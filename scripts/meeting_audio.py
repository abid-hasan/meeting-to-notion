#!/usr/bin/env python3
"""Helper for the meeting-to-notion skill.

prep : pick recordings and make copies small enough for the Chrome and Drive uploads.
       Video stays video and audio stays audio.
page : turn the AI Studio markdown into the Notion page body and put it on the clipboard.

Source recordings are only ever read, never changed.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SOURCE = Path.home() / "Documents" / "Two Screen Record"
AUDIO = {".mp3", ".m4a"}
VIDEO = {".mp4", ".mov"}
MIME = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".mp4": "video/mp4", ".mov": "video/quicktime"}
# The Drive connector took 6.27 MB and refused 8.5 MB. The Chrome upload tool stops at 10 MB.
MAX_BYTES = 6_200_000
BITRATE = 48_000
PART_SECONDS = 17 * 60  # 17 min at 48 kbps is about 6.1 MB
# One frame per second is all Gemini samples from a video, and 720p keeps screen text readable.
VIDEO_FILTER = (
    "fps=1,scale='if(gt(iw,ih),-2,min(720,trunc(iw/2)*2))'"
    ":'if(gt(iw,ih),min(720,trunc(ih/2)*2),-2)'"
)


def fail(message):
    sys.exit(f"ERROR: {message}")


def recordings(extensions):
    files = [p for p in SOURCE.iterdir() if p.is_file() and p.suffix.lower() in extensions]
    return sorted(files, key=lambda p: p.stat().st_mtime)


def pick(args):
    if args.last:
        files = recordings(AUDIO | VIDEO)[-args.last:]
        if len(files) < args.last:
            fail(f"only {len(files)} recordings in {SOURCE}")
        return files
    chosen = []
    for name in args.names:
        matches = [p for p in recordings(AUDIO | VIDEO) if name.lower() in p.name.lower()]
        exact = [p for p in matches if name.lower() in (p.name.lower(), p.stem.lower())]
        matches = exact or matches
        if len(matches) != 1:
            found = ", ".join(p.name for p in matches) or "nothing"
            fail(f"'{name}' must match exactly one file, found: {found}")
        if matches[0] not in chosen:
            chosen.append(matches[0])
    return sorted(chosen, key=lambda p: p.stat().st_mtime)


def check_finished(path):
    before = path.stat().st_size
    if time.time() - path.stat().st_mtime < 60:
        time.sleep(3)
    if before == 0 or path.stat().st_size != before:
        fail(f"{path.name} is still being recorded or is empty")


def duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(result.stdout.strip())
    except ValueError:
        fail(f"cannot read the length of {path.name}: {result.stderr.strip()}")


def recorded_at(path):
    match = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})-(\d{2})", path.name)
    if match:
        return datetime.strptime(match.group(0), "%Y-%m-%d_%H-%M-%S")
    return datetime.fromtimestamp(path.stat().st_mtime)


def describe(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return {
        "name": path.name,
        "path": str(path),
        "bytes": path.stat().st_size,
        "mime": MIME.get(path.suffix.lower(), "application/octet-stream"),
        "file_reference": f"sha256:{digest.hexdigest()}:{path}",
    }


def video_copies(path, out):
    small = out / f"{path.stem}.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(path), "-vf", VIDEO_FILTER,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-g", "30",
        "-c:a", "aac", "-ac", "1", "-b:a", str(BITRATE), str(small),
    ], check=True)
    if small.stat().st_size <= MAX_BYTES:
        return [small]
    # Cut the small copy without re-encoding. Parts of equal length differ in size, so retry with more.
    seconds = duration(small)
    first = math.ceil(small.stat().st_size / MAX_BYTES)
    for parts in range(first, first + 20):
        for old in out.glob(f"{path.stem}_part*.mp4"):
            old.unlink()
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(small), "-c", "copy", "-map", "0",
            "-f", "segment", "-segment_time", f"{seconds / parts:.3f}", "-segment_start_number", "1",
            "-reset_timestamps", "1", str(out / f"{path.stem}_part%02d.mp4"),
        ], check=True)
        targets = sorted(out.glob(f"{path.stem}_part*.mp4"))
        if all(p.stat().st_size <= MAX_BYTES for p in targets):
            small.unlink()
            return targets
    fail(f"could not split {path.name} below the upload limit")


def small_copies(path, seconds, out):
    if path.stat().st_size <= MAX_BYTES:
        target = out / path.name
        shutil.copyfile(path, target)
        return [target]
    if path.suffix.lower() in VIDEO:
        return video_copies(path, out)
    parts = max(1, math.ceil(seconds / PART_SECONDS))
    length = seconds / parts
    targets = []
    for index in range(parts):
        suffix = f"_part{index + 1}" if parts > 1 else ""
        target = out / f"{path.stem}{suffix}.mp3"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", f"{index * length:.3f}", "-i", str(path)]
        if index < parts - 1:
            command += ["-t", f"{length:.3f}"]
        command += ["-vn", "-ac", "1", "-b:a", str(BITRATE), str(target)]
        subprocess.run(command, check=True)
        if target.stat().st_size > MAX_BYTES:
            fail(f"{target.name} is still over the upload limit")
        targets.append(target)
    return targets


def prep(args):
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            fail(f"{tool} is not installed")
    if not SOURCE.is_dir():
        fail(f"folder not found: {SOURCE}")
    out = Path(args.out).expanduser().resolve()
    if out == SOURCE.resolve() or SOURCE.resolve() in out.parents:
        fail("--out must be outside the recordings folder")
    out.mkdir(parents=True, exist_ok=True)

    result = []
    for path in pick(args):
        check_finished(path)
        seconds = duration(path)
        when = recorded_at(path)
        copies = [describe(p) for p in small_copies(path, seconds, out)]
        result.append({
            "name": path.name,
            "recorded": when.strftime("%Y-%m-%d %H:%M"),
            "title_date": f"{when.day} {when.strftime('%b %Y')}",
            "minutes": round(seconds / 60, 1),
            "is_video": path.suffix.lower() in VIDEO,
            "files": copies,
        })
    print(json.dumps(result, ensure_ascii=False, indent=2))


def page(args):
    text = Path(args.md).read_text(encoding="utf-8").strip()
    fenced = re.search(r"^```[a-zA-Z]*[ \t]*\n(.*)\n```", text, re.S | re.M)
    if fenced:
        text = fenced.group(1).strip()
    headings = len(re.findall(r"^## ", text, re.M))
    todos = len(re.findall(r"^\s*- \[[ xX]\] ", text, re.M))
    if not headings or not todos:
        fail(f"this does not look like the finished notes (H2: {headings}, checkboxes: {todos})")

    many = len(args.link) > 1
    links = [
        f"[Meeting recording{f' {i}' if many else ''} (Google Drive)]({url})"
        for i, url in enumerate(args.link, 1)
    ]
    body = "\n\n".join(links) + "\n\n" + text + "\n"
    Path(args.out).write_text(body, encoding="utf-8")
    # Without a UTF-8 locale pbcopy garbles Bangla.
    subprocess.run(
        ["pbcopy"], input=body.encode("utf-8"), check=True,
        env={**os.environ, "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8"},
    )
    print(json.dumps({
        "headings": headings,
        "checkboxes": todos,
        "characters": len(body),
        "last_line": text.splitlines()[-1][:120],
        "saved": args.out,
        "clipboard": True,
    }, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    prep_parser = commands.add_parser("prep")
    which = prep_parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--last", type=int, choices=range(1, 11), metavar="N")
    which.add_argument("--names", nargs="+", metavar="NAME")
    prep_parser.add_argument("--out", required=True)
    prep_parser.set_defaults(run=prep)

    page_parser = commands.add_parser("page")
    page_parser.add_argument("--md", required=True)
    page_parser.add_argument("--link", nargs="+", required=True)
    page_parser.add_argument("--out", required=True)
    page_parser.set_defaults(run=page)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
