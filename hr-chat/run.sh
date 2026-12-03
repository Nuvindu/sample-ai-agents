#!/bin/sh
# Start the HR chat: install its packages into hr-chat/.venv when they're missing or requirements.txt has
# changed, read the settings in hr-chat/.env, and serve the portal. Options pass through to app.py, such as
# hr-chat/run.sh --search agentic --port 8091.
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
    while IFS='=' read -r name value || [ -n "$name" ]; do
        name=${name#export }
        case "$name" in '' | \#*) continue ;; esac
        value=${value%\"}; value=${value#\"}; value=${value%\'}; value=${value#\'}
        # A setting already in the environment wins, and an empty one in .env sets nothing.
        if [ -z "$(printenv "$name")" ] && [ -n "$value" ]; then
            export "$name=$value"
        fi
    done < "$here/.env"
fi
exec "$here/.venv/bin/python" "$here/app.py" "$@"
