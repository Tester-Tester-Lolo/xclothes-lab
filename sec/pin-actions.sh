#!/usr/bin/env bash
# Pin every GitHub Action and container image in a workflow to a reference that cannot move.
# A tag like @v7 can be re-pointed by whoever controls that repo: that is how the tj-actions (2025)
# and Trivy (2026) attacks reached thousands of pipelines. A full commit SHA or image digest cannot.
# Usage: sec/pin-actions.sh .github/workflows/ci.yml      (needs: gh auth login, docker buildx)
set -euo pipefail
f="${1:?usage: $0 path/to/workflow.yml}"

# actions: "uses: owner/repo@v7" -> "uses: owner/repo@<40-character commit> # v7"
{ grep -oE 'uses: [A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[A-Za-z0-9_.-]+' "$f" || true; } | sort -u |
while read -r _ ref; do
  name="${ref%@*}"; tag="${ref##*@}"
  [[ "$tag" =~ ^[0-9a-f]{40}$ ]] && continue                  # already pinned
  repo="$(cut -d/ -f1-2 <<<"$name")"                          # sub-actions live in owner/repo
  sha="$(gh api "repos/$repo/commits/$tag" --jq .sha)"
  echo "action  $name@$tag  ->  $sha"
  sed -i -E "s#uses: ${name}@${tag}([[:space:]].*)?\$#uses: ${name}@${sha} \# ${tag}#" "$f"
done

# images: "image: name:tag" -> "image: name@sha256:... # tag"
{ grep -oE '^[[:space:]]*image: [^ #@]+:[^ #@]+[[:space:]]*$' "$f" || true; } | sed -E 's/^[[:space:]]*image: //; s/[[:space:]]*$//' | sort -u |
while read -r img; do
  name="${img%:*}"; tag="${img##*:}"
  digest="$(docker buildx imagetools inspect "$img" | awk '/^Digest:/ {print $2; exit}')"
  echo "image   $img  ->  $digest"
  sed -i -E "s#image: ${img}[[:space:]]*\$#image: ${name}@${digest} \# ${tag}#" "$f"
done
echo "done: every action and image in $f is pinned"
