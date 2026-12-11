#!/bin/sh
cd "$(dirname "$0")" || exit 1
for interpreter in .venv/bin/python python3; do
    if "$interpreter" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
        exec "$interpreter" -m stuck_candidates --open-summary "$@"
    fi
done
echo "Install Python 3.11 or newer, then open this launcher again." >&2
exit 1
