#!/bin/sh
# Brings this host to origin/master and to this month's studies. A timer runs
# it. The state is recorded only after the start, so a deploy that fails is
# tried again on the next run.
set -eu

cd "$(dirname "$0")"
settings=$HOME/.config/clima-peru
state=$settings/deployed

git fetch -q origin master
CORPUS_MONTH=$(date -u +%Y-%m)
export CORPUS_MONTH
target="$(git rev-parse origin/master) $CORPUS_MONTH"
[ "$(cat "$state" 2>/dev/null || true)" = "$target" ] && exit 0

git reset -q --hard origin/master
docker compose --env-file "$settings/prod.env" up -d --build --wait

echo "$target" > "$state"
echo "deployed $target"
