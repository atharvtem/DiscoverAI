#!/bin/sh
"$(dirname "$0")/run.sh" "$@"
digest_status=$?
if [ "$digest_status" -ne 0 ] && [ -t 0 ]; then
    printf 'Press Return to close this window. '
    read -r answer
fi
exit "$digest_status"
