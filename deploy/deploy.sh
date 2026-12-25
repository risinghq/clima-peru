#!/bin/sh
# Brings this host to origin/master. A timer runs it. The commit is recorded
# only after the start, so a deploy that fails is tried again on the next run.
set -eu

cd "$(dirname "$0")"
settings=$HOME/.config/clima-peru
state=$settings/deployed

git fetch -q origin master
target=$(git rev-parse origin/master)
[ "$(cat "$state" 2>/dev/null || true)" = "$target" ] && exit 0

git reset -q --hard origin/master
docker compose --env-file "$settings/prod.env" up -d --build --wait

echo "$target" > "$state"
echo "deployed $target"
