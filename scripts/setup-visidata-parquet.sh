#!/usr/bin/env bash
set -euo pipefail

vd_python="$(brew --prefix visidata)/libexec/bin/python"
deps_dir="$("$vd_python" -c '
import os
from pathlib import Path
from visidata import vd

print(Path(os.environ.get("VD_DIR") or vd.options.visidata_dir).expanduser() / "plugins-deps")
')"

# VisiData adds plugins-deps to its import path at startup.
if "$vd_python" -c '
import sys
from pathlib import Path

deps = Path(sys.argv[1])
sys.path.extend((str(deps.parent), str(deps)))
import pyarrow.parquet
' "$deps_dir" >/dev/null 2>&1; then
  printf '[visidata] Parquet support already available\n'
  exit 0
fi

uv pip install --python "$vd_python" --target "$deps_dir" --only-binary :all: \
  --reinstall-package pyarrow pyarrow
