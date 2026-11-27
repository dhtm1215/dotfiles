#!/bin/zsh
set -eu
HERE="${0:A:h}"
exec /usr/bin/open -e "$HERE/stocks.txt"
