#!/bin/sh
# Start the HR chat: install its packages into hr-chat/.venv when they're missing or requirements.txt has
# changed, read the settings in hr-chat/.env, and serve the portal. Options pass through to app.py, such as
# hr-chat/run.sh --model gpt-5 --port 8090.
set -e
here=$(cd "$(dirname "$0")" && pwd)

if [ ! -x "$here/.venv/bin/python" ]; then
    python3 -m venv "$here/.venv"
fi
if [ ! -f "$here/.venv/installed" ] || [ "$here/requirements.txt" -nt "$here/.venv/installed" ]; then
    echo "Installing the HR chat's packages..."
    "$here/.venv/bin/pip" install --quiet --disable-pip-version-check -r "$here/requirements.txt"
    touch "$here/.venv/installed"
fi

if [ -f "$here/.env" ]; then
    set -a
    . "$here/.env"
    set +a
fi
exec "$here/.venv/bin/python" "$here/app.py" "$@"
