#!/bin/sh
APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
if [ -x "$APP_DIR/.venv/bin/python" ]; then
    exec env -u WAYLAND_DISPLAY "$APP_DIR/.venv/bin/python" "$APP_DIR/main.py" "$@"
fi
exec env -u WAYLAND_DISPLAY /usr/bin/python3 "$APP_DIR/main.py" "$@"
