#!/usr/bin/env bash
# scrub_env_history.sh — purge accidentally-committed secrets from git history.
#
# RUN THIS ONLY IF you discover .env, credentials/, or similar in `git log`.
# It rewrites history — destructive. After running, you MUST force-push and
# every collaborator must re-clone.
#
# Requires: git-filter-repo (https://github.com/newren/git-filter-repo)
#   pip install git-filter-repo
#
# Usage:
#   ./scripts/scrub_env_history.sh
#
# What it does:
#   1. Confirms git-filter-repo is installed
#   2. Removes .env, .env.*, credentials/, *.pem, *.key, service_account*.json
#      from EVERY commit in history
#   3. Garbage-collects the loose objects
#   4. Reminds you to force-push and rotate any leaked secrets

set -euo pipefail

if ! command -v git-filter-repo >/dev/null 2>&1; then
  echo "ERROR: git-filter-repo not installed."
  echo "  pip install git-filter-repo"
  exit 1
fi

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

echo "Repo: $REPO_ROOT"
echo "About to rewrite history — this is destructive. Ctrl-C to abort."
read -r -p "Type 'YES' to proceed: " confirm
[[ "$confirm" == "YES" ]] || { echo "Aborted."; exit 1; }

# Patterns to remove from ALL history.
PATHS_TO_REMOVE=(
  .env
  .env.local
  .env.development
  .env.staging
  .env.production
  credentials
  secrets
  service_account.json
  google-credentials.json
)

ARGS=()
for p in "${PATHS_TO_REMOVE[@]}"; do
  ARGS+=(--path "$p")
done

# --invert-paths => keep everything EXCEPT the matched paths.
git filter-repo --invert-paths "${ARGS[@]}" --force

# Also strip any *.pem / *.key blobs.
git filter-repo --invert-paths \
  --path-glob '*.pem' \
  --path-glob '*.key' \
  --path-glob '*.env.*' \
  --force

git reflog expire --expire=now --all
git gc --prune=now --aggressive

cat <<'EOF'

History rewritten. Next steps:
  1. ROTATE every secret that was ever in those files (treat as leaked).
  2. Re-add the GitHub remote if filter-repo dropped it:
       git remote add origin git@github.com:<you>/<repo>.git
  3. Force-push every branch and tag:
       git push --force --all
       git push --force --tags
  4. Notify collaborators — they must DELETE and re-clone.

EOF
