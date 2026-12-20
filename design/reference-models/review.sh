#!/bin/sh
# Backwards-compatible entry point inside jobdesk.
set -eu
exec uv run --no-project --python 3.13 python "$(dirname "$0")/review.py" --stage all "$@"
