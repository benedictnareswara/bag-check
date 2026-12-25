#!/usr/bin/env bash
# Keep one open GitHub issue per title.  issue.sh <title> <file with the text>
# An empty file closes it, new text updates it and notifies, the same text does nothing.
set -euo pipefail
title=$1 file=$2
number=$(gh issue list --state open --limit 100 --json number,title --jq "map(select(.title == \"$title\"))[0].number // empty")
if [[ ! -s $file ]]; then
  if [[ -n $number ]]; then gh issue close "$number" --comment "Fixed as of the latest update."; fi
elif [[ -z $number ]]; then
  gh issue create --title "$title" --body-file "$file" --assignee "$GITHUB_REPOSITORY_OWNER"
elif [[ $(gh issue view "$number" --json body --jq .body | tr -d '\r') != "$(cat "$file")" ]]; then
  gh issue edit "$number" --body-file "$file"
  gh issue comment "$number" --body "The list above has changed."
fi
