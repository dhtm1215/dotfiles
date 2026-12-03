#!/usr/bin/env python3
"""Find files by name and prepare them for bulk upload."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unicodedata import normalize


UPLOAD_LIMIT = 500


def upload_batches(files):
    batches = [[]]
    names = [set()]
    for source in sorted(files):
        name = normalize("NFD", source.name).casefold()
        for batch, used in zip(batches, names):
            if len(batch) < UPLOAD_LIMIT and name not in used:
                batch.append(source)
                used.add(name)
                break
        else:
            batches.append([source])
            names.append({name})
    return batches


def copy_file(source, destination):
    try:
        # Never overwrite a file if the destination filesystem equates names.
        with destination.open("xb"):
            pass
    except OSError as error:
        return str(error)
    try:
        shutil.copy2(source, destination)
    except OSError as error:
        destination.unlink(missing_ok=True)
        return str(error)
    return None


def show_drag_window(batches):
    source = Path(__file__).with_name("fcollect-drag.swift")
    version = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    cache = Path.home() / "Library/Caches/fcollect"
    cache.mkdir(parents=True, exist_ok=True)
    binary = cache / f"fcollect-drag-{version}"
    if not binary.is_file():
        with tempfile.TemporaryDirectory(dir=cache) as build:
            output = Path(build) / binary.name
            subprocess.run(["/usr/bin/swiftc", str(source), "-o", str(output)], check=True)
            output.replace(binary)
    payload = [[str(path) for path in batch] for batch in batches]
    return subprocess.run([str(binary)], input=json.dumps(payload).encode()).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", default=".", type=Path)
    parser.add_argument("-n", "--name", help="literal substring of the filename")
    parser.add_argument("-e", "--ext", action="append", default=[], help="extension; repeat for more")
    parser.add_argument("-l", "--list", action="store_true", help="show matches without copying")
    parser.add_argument("--copy", action="store_true", help="copy matches to a temporary folder instead")
    parser.add_argument("--no-open", action="store_true", help="do not open the --copy output folder")
    args = parser.parse_args()
    extensions = [extension.removeprefix(".") for extension in args.ext]
    if not args.name and not extensions:
        parser.error("supply --name or --ext")
    if any(not extension for extension in extensions):
        parser.error("extensions must not be empty")
    root = args.folder.expanduser().absolute()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")

    fd = shutil.which("fd") or shutil.which("fdfind")
    if fd is None:
        parser.error("fd (or fdfind) is required")
    command = [
        fd, "--type", "file", "--hidden", "--no-ignore", "--show-errors",
        "--ignore-case", "--fixed-strings", "--absolute-path", "--print0",
        "--search-path", str(root),
    ]
    for extension in extensions:
        command.extend(("--extension", extension))
    result = subprocess.run([*command, "--", args.name or ""], capture_output=True)
    if result.stderr:
        sys.stderr.write(os.fsdecode(result.stderr))
    if result.returncode or result.stderr:
        return result.returncode or 1
    files = [Path(os.fsdecode(path)) for path in result.stdout.split(b"\0") if path]
    if args.list:
        for path in sorted(files):
            print(path)
        print(f"{len(files)} matches", file=sys.stderr)
        return 0
    if not files:
        print("No matching files.", file=sys.stderr)
        return 0

    batches = upload_batches(files)
    if not args.copy:
        if sys.platform != "darwin":
            parser.error("the drag window requires macOS; use --list or --copy")
        print(f"{len(files)} matches, {len(batches)} batch(es); opening the drag window.", file=sys.stderr)
        return show_drag_window(batches)

    folder = Path(tempfile.mkdtemp(prefix="fcollect-"))
    folders = []
    sources = []
    destinations = []
    for number, batch in enumerate(batches, start=1):
        target = folder
        if len(batches) > 1:
            target = folder / f"{number:03d}"
            target.mkdir()
        folders.append(target)
        sources.extend(batch)
        destinations.extend(target / source.name for source in batch)
    print(f"Copying {len(files)} files in {len(batches)} batch(es) to {folder}", file=sys.stderr, flush=True)
    failed = 0
    with ThreadPoolExecutor(max_workers=4) as workers:
        for source, error in zip(sources, workers.map(copy_file, sources, destinations)):
            if error is not None:
                failed += 1
                print(f"{source}: {error}", file=sys.stderr)
    if failed == len(files):
        for target in folders:
            if target != folder:
                target.rmdir()
        folder.rmdir()
        return 1
    print(f"Copied {len(files) - failed}; failed {failed}", file=sys.stderr)
    print(folder)
    if sys.platform == "darwin" and not args.no_open:
        subprocess.run(["open", str(folder)], check=False)
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
