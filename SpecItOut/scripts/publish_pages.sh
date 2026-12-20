#!/bin/sh
# Build the documentation site from the working tree and publish it to the forge's pages branch:
# with Zensical when requirements.txt names it (policy docs-sites), else with mkdocs gh-deploy.
#
#   scripts/publish-pages.sh [--if-changed] [extra mkdocs gh-deploy options]
#
# --if-changed skips the build when the pages branch was already built from the same site
# source (docs/, mkdocs.yml, requirements.txt). gh-deploy records the source commit in the
# pages commit message ("Deployed <sha> with MkDocs version ..."); that is what is compared.
# The SDD skills run it this way at the end of a batch of work.
#
# The forge decides the branch:
#   github         -> gh-pages  (GitHub Pages; `mkdocs gh-deploy` defaults)
#   gitea, forgejo -> pages     (git-pages accepts only refs/heads/pages, and only from a
#                                public repository; a push webhook on the repository tells
#                                git-pages to fetch it)
#
# The forge is read from, in order: $PAGES_FORGE; "forge" in .specitout/sdd.json in this
# checkout; the same file on the remote default branch (the implementation repository keeps
# its docs on a `docs` branch that has no sdd.json); the origin URL (github.com -> github).
#
# zensical is taken from $ZENSICAL, then .venv/bin/zensical, then PATH; mkdocs from $MKDOCS, then
# .venv/bin/mkdocs, then PATH.
set -eu

if_changed=0
if [ "${1:-}" = "--if-changed" ]; then
  if_changed=1
  shift
fi

cd "$(git rev-parse --show-toplevel)"
site_source="docs mkdocs.yml requirements.txt"
[ -f requirements.txt ] || { echo "publish-pages: requirements.txt is missing beside mkdocs.yml — every site names its Python dependencies there (policy docs-sites)" >&2; exit 2; }

forge_from_json() {
  python3 -c 'import json, sys; print(json.load(sys.stdin).get("forge", ""))' 2>/dev/null || true
}

forge="${PAGES_FORGE:-}"
if [ -z "$forge" ] && [ -f .specitout/sdd.json ]; then
  forge="$(forge_from_json < .specitout/sdd.json)"
fi
if [ -z "$forge" ]; then
  default_branch="$(git symbolic-ref -q --short refs/remotes/origin/HEAD || echo origin/main)"
  forge="$(git show "$default_branch:.specitout/sdd.json" 2>/dev/null | forge_from_json)"
fi
if [ -z "$forge" ]; then
  case "$(git remote get-url origin 2>/dev/null)" in
    *github.com[:/]*) forge=github ;;
  esac
fi

case "$forge" in
  github)         branch=gh-pages ;;
  gitea|forgejo)  branch=pages ;;
  "")
    echo "publish-pages: cannot tell which forge this is; set PAGES_FORGE=github|gitea" >&2
    exit 2 ;;
  *)
    echo "publish-pages: no pages-branch publishing for forge '$forge' (supported: github, gitea, forgejo)" >&2
    exit 2 ;;
esac

if [ "$if_changed" = 1 ]; then
  deployed=""
  if git fetch -q origin "refs/heads/$branch" 2>/dev/null; then
    deployed="$(git log -1 --format=%s FETCH_HEAD | sed -n 's/^Deployed \([0-9a-f]\{7,40\}\) with .*/\1/p')"
  fi
  # shellcheck disable=SC2086  # site_source is a list of paths
  if [ -n "$deployed" ] && git cat-file -e "$deployed^{commit}" 2>/dev/null \
     && git diff --quiet "$deployed" HEAD -- $site_source \
     && [ -z "$(git status --porcelain -- $site_source)" ]; then
    echo "publish-pages: $branch is up to date (built from $deployed); nothing to publish"
    exit 0
  fi
fi

# A site with a design tier renders mockitdown (R-LIFE-029 C4): say which package, before a missing tool fails.
mockitdown_hint() {
  grep -qi '^[[:space:]]*mockitdown' requirements.txt || return 0
  for py in .venv/bin/python python3; do
    command -v "$py" >/dev/null 2>&1 && "$py" -c 'import mockitdown' >/dev/null 2>&1 && return 0
  done
  echo "publish-pages: requirements.txt names mockitdown and this environment has no mockitdown package; install:" >&2
  echo "  mockitdown[markdown]>=0.5,<0.6   (or pip install -r requirements.txt)" >&2
}

if grep -q '^zensical' requirements.txt; then
  if [ -n "${ZENSICAL:-}" ]; then zensical="$ZENSICAL"
  elif [ -x .venv/bin/zensical ]; then zensical=.venv/bin/zensical
  elif command -v zensical >/dev/null 2>&1; then zensical=zensical
  else
    mockitdown_hint
    echo "publish-pages: zensical not found. Install it (Python 3.11+), e.g.:" >&2
    echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
    exit 2
  fi
  "$zensical" build --clean
  touch site/.nojekyll
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  # The built site as one parentless commit, written through a private index (the working tree is untouched).
  GIT_INDEX_FILE="$tmp/index" git --work-tree=site add -A .
  tree="$(GIT_INDEX_FILE="$tmp/index" git write-tree)"
  commit="$(git commit-tree "$tree" -m "Deployed $(git rev-parse --short HEAD) with Zensical")"
  echo "publish-pages: forge=$forge, branch=$branch (Zensical)"
  exec git push -f origin "$commit:refs/heads/$branch"
fi

if [ -n "${MKDOCS:-}" ]; then
  mkdocs="$MKDOCS"
elif [ -x .venv/bin/mkdocs ]; then
  mkdocs=.venv/bin/mkdocs
elif command -v mkdocs >/dev/null 2>&1; then
  mkdocs=mkdocs
else
  mockitdown_hint
  echo "publish-pages: mkdocs not found. Install it, e.g.:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 2
fi

# shellcheck disable=SC2086
if [ -n "$(git status --porcelain -- $site_source)" ]; then
  echo "publish-pages: warning: publishing uncommitted changes under docs/ or mkdocs.yml" >&2
fi

echo "publish-pages: forge=$forge, branch=$branch"
exec "$mkdocs" gh-deploy --force --remote-branch "$branch" "$@"
