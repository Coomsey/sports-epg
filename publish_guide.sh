#!/usr/bin/env bash
# Publishes a finished build as the single "Update guide" commit on top of the code, in place of the previous one,
# so old copies of the guide do not pile up in the project's history. Code commits are never dropped: if one that
# was pushed after the last guide commit cannot be moved cleanly, the new guide is simply added on top.
set -u
DATA="epg.xml epg.xml.gz now.json channels.json art match_pictures.json show_pictures.json"
BOT="github-actions[bot]"
git config user.name "$BOT"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

start=$(git rev-parse HEAD)          # the commit this build ran on
last=""                              # the last guide commit, if it is still in the history
while read -r hash author; do
  [ "$author" = "$BOT" ] && { last=$hash; break; }
done < <(git log --format='%H %an' --fixed-strings --grep='Update guide')

git add -A $DATA || exit 1
git diff --cached --quiet && { echo "nothing new"; exit 0; }
tree=$(git write-tree)

base=$start
if [ -n "$last" ] && git rev-parse -q --verify "$last^" >/dev/null; then
  if [ "$last" = "$start" ]; then
    base=$(git rev-parse "$last^")
  else                               # code was pushed since: move those commits under the new guide commit
    work=$(mktemp -d)/w
    git worktree add -q --detach "$work" "$last^"
    if git -C "$work" cherry-pick --allow-empty "$last..$start" >/dev/null 2>&1; then
      base=$(git -C "$work" rev-parse HEAD)
    else
      echo "could not move the newer code commits; keeping the previous guide commit this time"
    fi
    git worktree remove --force "$work"
  fi
fi

branch=${GITHUB_REF_NAME:-main}
publish() {                          # $1: the commit to put the guide on
  new=$(git commit-tree "$tree" -p "$1" -m "Update guide")
  # only if nobody has pushed since this build started
  git push -q --force-with-lease="refs/heads/$branch:$start" origin "$new:refs/heads/$branch"
}
publish "$base" && { echo "published $new on $base"; exit 0; }
[ "$base" != "$start" ] && publish "$start" && { echo "published $new, previous guide commit kept"; exit 0; }
echo "someone pushed while the guide was building; the next build will publish"
exit 1
