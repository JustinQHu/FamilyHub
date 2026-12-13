#!/usr/bin/env bash
set -euo pipefail

if gh api "repos/$GH_REPO/releases/tags/$APP_VERSION" > /dev/null 2> "$RUNNER_TEMP/release-error"; then
  echo "Release $APP_VERSION already exists; skipping."
  exit 0
elif ! grep -Fq 'HTTP 404' "$RUNNER_TEMP/release-error"; then
  cat "$RUNNER_TEMP/release-error" >&2
  exit 1
fi

if git show-ref --verify --quiet "refs/tags/$APP_VERSION"; then
  tagged=$(git rev-list -n 1 "refs/tags/$APP_VERSION")
  if [[ "$tagged" != "$DEPLOY_SHA" ]]; then
    echo "Tag $APP_VERSION points to a different commit; refusing to create a release." >&2
    exit 1
  fi
else
  git tag "$APP_VERSION" "$DEPLOY_SHA"
  git push origin "refs/tags/$APP_VERSION"
fi

remote=$(gh api "repos/$GH_REPO/commits/$APP_VERSION" --jq .sha)
if [[ "$remote" != "$DEPLOY_SHA" ]]; then
  echo "Remote tag $APP_VERSION does not point to the deployed commit." >&2
  exit 1
fi
gh release create "$APP_VERSION" --verify-tag --title "$APP_VERSION" --generate-notes
