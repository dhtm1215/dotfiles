#!/usr/bin/env python3
"""Open a snapshot of the macOS clipboard in a new iTerm VisiData session."""
import csv
import io
import itertools
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from finder_iterm.open_iterm import open_command


def clipboard_format(text):
    if text.lstrip().startswith(("{", "[")):
        try:
            json.loads(text)
            return "json"
        except (ValueError, RecursionError):
            pass

    # Inspect complete CSV records, including quoted fields containing newlines.
    for delimiter, filetype in (("\t", "tsv"), (",", "csv")):
        rows = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
        try:
            widths = [len(row) for row in itertools.islice((row for row in rows if row), 25)]
        except csv.Error:
            continue
        if filetype == "tsv" and any(width > 1 for width in widths):
            return "tsv"
        if filetype == "csv" and len(widths) > 1 and widths[0] > 1 and len(set(widths)) == 1:
            return "csv"
    return "txt"


def open_clipboard(text):
    if not text.strip():
        raise ValueError("클립보드에 복사한 텍스트가 없습니다.")
    vd = shutil.which("vd", path=os.pathsep.join((
        "/opt/homebrew/bin", "/usr/local/bin", os.environ.get("PATH", "")
    )))
    if vd is None:
        raise RuntimeError("VisiData를 찾지 못했습니다. brew install visidata로 설치하세요.")

    # Strip a UTF-8 BOM before parsing. mkstemp creates a private file.
    text = text.removeprefix("\ufeff")
    filetype = clipboard_format(text)
    fd, name = tempfile.mkstemp(prefix="clipboard-vd-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        if filetype == "tsv":
            # VisiData's TSV loader splits physical lines; use its CSV loader
            # with tabs so quoted multiline cells from spreadsheets stay intact.
            args = [vd, "-f", "csv", "--csv-delimiter=\t", "--header=0"]
        else:
            args = [vd, "-f", filetype]
        args.append("-")
        # Keep the snapshot only until the new tab has opened it.
        file = shlex.quote(name)
        command = f"exec 3< {file} && /bin/rm -f -- {file} && exec {shlex.join(args)} <&3 3<&-"
        return open_command("/bin/sh -c " + shlex.quote(command))
    except Exception:
        Path(name).unlink(missing_ok=True)
        raise


def main():
    clipboard = subprocess.check_output(
        ["/usr/bin/pbpaste"], env={**os.environ, "LANG": "en_US.UTF-8"}, timeout=10
    )
    print(open_clipboard(clipboard.decode("utf-8")))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
