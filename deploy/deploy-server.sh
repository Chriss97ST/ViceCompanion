#!/bin/sh
set -eu

IFS= read -r revision
case "$revision" in *[!0-9a-f]*|'') echo "Invalid revision." >&2; exit 1;; esac
if [ "${#revision}" -ne 40 ]; then
    echo "Invalid revision length." >&2
    exit 1
fi

cd /opt/vice-companion
exec 9>.git/vice-deploy.lock
if ! flock -n 9; then
    echo "Another deployment is in progress." >&2
    exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=normal)" ]; then
    echo "Working tree is not clean; deployment stopped." >&2
    exit 1
fi
git fetch --no-tags origin refs/heads/main
latest=$(git rev-parse FETCH_HEAD)
if [ "$revision" != "$latest" ]; then
    echo "Revision is not the current origin/main; deployment stopped." >&2
    exit 1
fi
git checkout --detach "$revision"
.venv/bin/python -m pip install -r requirements.txt
sudo -n /bin/systemctl restart vice-companion.service
/bin/systemctl is-active --quiet vice-companion.service
attempt=0
until curl --fail --silent --show-error --max-time 3 http://127.0.0.1:8022/api/entries > /dev/null; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 10 ]; then
        echo "Backend health check failed." >&2
        exit 1
    fi
    sleep 1
done
echo "Deployed revision $revision."
