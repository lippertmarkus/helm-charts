#!/usr/bin/env bash
# Packages, signs and publishes all chart versions which are not part of the Helm repository yet.
#
# The version of the chart follows the version of Business Central (chart 29.2.x contains the
# defaults for Business Central 29.2). scripts/prepare_releases.py decides which versions have
# to be released, this script packages, signs and publishes them.
#
# The Helm repository is a folder (helm/) of the gh-pages branch which is served by GitHub Pages.
# The chart packages, their provenance files, index.yaml, the public key for verifying the
# signatures and the Artifact Hub repository metadata are all stored there.
#
# Environment:
#   PAGES_DIR                  checkout of the gh-pages branch (required)
#   GPG_PRIVATE_KEY            ASCII armored private key to sign the packages with (required)
#   ALLOW_UNSIGNED=true        release without a signature if there is no private key (e.g. in a fork)
#   GPG_PASSPHRASE             passphrase of the private key
#   ARTIFACTHUB_REPOSITORY_ID  ID of the repository on Artifact Hub, only used when artifacthub-repo.yml
#                              does not exist in the repository (optional, for the verified publisher badge)
#   REFRESH_INDEX=true         regenerate index.yaml even if nothing is released (makes Artifact Hub process the repository again)
#   BC_ARTIFACT_TYPE, BC_ARTIFACT_COUNTRY, BC_MAJORS
#                              what to track, see scripts/prepare_releases.py (default onprem, w1, 3)
#   REPO_URL                   URL of the Helm repository (default is derived from the GitHub repository)
#   GH_TOKEN                   token for creating the GitHub releases
#   DRY_RUN=true               do not push and do not create GitHub releases
set -euo pipefail

: "${PAGES_DIR:?PAGES_DIR is required}"
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}"
owner="${GITHUB_REPOSITORY%%/*}"
repo="${GITHUB_REPOSITORY#*/}"
REPO_URL="${REPO_URL:-https://${owner}.github.io/${repo}/helm/}"
PUBLIC_KEY_FILE="pgp-public-key.asc"
METADATA_FILE="artifacthub-repo.yml"
CHART="charts/business-central"
DRY_RUN="${DRY_RUN:-false}"

out="$PAGES_DIR/helm"
dist="$(mktemp -d)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$out"

# --- signing -----------------------------------------------------------------------------
sign_args=()
if [ -n "${GPG_PRIVATE_KEY:-}" ]; then
  # Helm needs the key in the legacy keyring format, which is what dearmoring an export gives.
  printf '%s\n' "$GPG_PRIVATE_KEY" | gpg --batch --yes --dearmor --output "$work/secring.gpg"
  key_info="$(gpg --batch --show-keys --with-colons "$work/secring.gpg")"
  key_uid="$(awk -F: '$1 == "uid" { print $10; exit }' <<< "$key_info")"
  key_fpr="$(awk -F: '$1 == "fpr" { print $10; exit }' <<< "$key_info")"
  printf '%s' "${GPG_PASSPHRASE:-}" > "$work/passphrase"
  sign_args=(--sign --key "$key_uid" --keyring "$work/secring.gpg" --passphrase-file "$work/passphrase")
  echo "Signing with key $key_fpr"

  if [ ! -f "$PUBLIC_KEY_FILE" ]; then
    echo "::error::$PUBLIC_KEY_FILE is missing, users need it to verify the signatures"
    exit 1
  fi
  gpg --batch --yes --dearmor --output "$work/pubring.gpg" < "$PUBLIC_KEY_FILE"
elif [ "${ALLOW_UNSIGNED:-false}" = "true" ]; then
  echo "::warning::The secret GPG_PRIVATE_KEY is not set, the charts are published WITHOUT a signature. See docs/RELEASING.md."
else
  # A released chart version is never packaged again, so it would stay unsigned forever.
  echo "::error::The secret GPG_PRIVATE_KEY is not set. Set it up like described in docs/RELEASING.md (or set the repository variable ALLOW_UNSIGNED_RELEASE to true)."
  exit 1
fi

# --- plan --------------------------------------------------------------------------------
# One chart version per Business Central version, see scripts/prepare_releases.py
stage="$work/stage"
python3 scripts/prepare_releases.py --chart "$CHART" --pages-dir "$PAGES_DIR" --stage-dir "$stage" \
  --type "${BC_ARTIFACT_TYPE:-onprem}" --country "${BC_ARTIFACT_COUNTRY:-w1}" --majors "${BC_MAJORS:-3}" --update-source

# the README of every version is generated, as it contains the versions
if command -v helm-docs > /dev/null; then
  helm-docs --chart-search-root "$stage" > /dev/null
  helm-docs --chart-search-root charts > /dev/null
else
  echo "::notice::helm-docs is not installed, the README files are not regenerated"
fi

# master always shows the newest released version
if [ -n "$(git status --porcelain -- charts)" ] && [ "$DRY_RUN" != "true" ]; then
  git add charts
  git commit --quiet -m "Update chart to $(awk '$1 == "version:" { print $2 }' "$CHART/Chart.yaml") [skip ci]"
  git push origin HEAD:master
fi

# --- package -----------------------------------------------------------------------------
name="$(basename "$CHART")"
released=()
while IFS= read -r version; do
  [ -n "$version" ] || continue
  chart="$stage/charts/$version/$name"
  package="$name-$version.tgz"

  if [ -f "$out/$package" ]; then
    echo "::error::$name $version is already released"
    exit 1
  fi

  echo "::group::Packaging $name $version"
  helm lint "$chart"
  if [ ${#sign_args[@]} -gt 0 ]; then
    if ! grep -q "fingerprint: $key_fpr" "$chart/Chart.yaml"; then
      echo "::warning::The annotation artifacthub.io/signKey of $name does not contain the fingerprint $key_fpr of the signing key"
    fi
    helm package "$chart" --destination "$dist" "${sign_args[@]}"
    # make sure that users are able to verify the package with the published public key
    helm verify "$dist/$package" --keyring "$work/pubring.gpg"
  else
    helm package "$chart" --destination "$dist"
  fi
  echo "::endgroup::"

  cp "$dist/$package" "$out/"
  if [ -f "$dist/$package.prov" ]; then cp "$dist/$package.prov" "$out/"; fi
  released+=("$name-$version")
done < "$stage/plan.txt"

# remember what was released, so that the next run only releases what changed
if [ ${#released[@]} -gt 0 ]; then cp "$stage/versions.json" "$out/versions.json"; fi

# --- Helm repository ---------------------------------------------------------------------
# Only the new packages are indexed and merged into the existing index, so that the
# creation dates and digests of the versions which were released earlier are not touched.
# Artifact Hub only processes a repository again when its index.yaml changes. When the repository
# metadata changes without a release, the index is regenerated (new "generated" date, same entries),
# otherwise Artifact Hub would never read the new metadata.
metadata="$out/artifacthub-repo.yml"
metadata_new=""
# the metadata is kept in artifacthub-repo.yml on master, the variable ARTIFACTHUB_REPOSITORY_ID
# is only used when that file does not exist (e.g. in a fork)
if [ -f "$METADATA_FILE" ]; then
  metadata_new="$(cat "$METADATA_FILE")"
  if ! grep -Eq '^repositoryID: *[0-9a-f-]{36} *$' "$METADATA_FILE"; then
    echo "::error::$METADATA_FILE does not contain a valid repositoryID"
    exit 1
  fi
elif [ -n "${ARTIFACTHUB_REPOSITORY_ID:-}" ]; then
  metadata_new="$(printf '# Artifact Hub repository metadata, see https://artifacthub.io/docs/topics/repositories/\nrepositoryID: %s' "$ARTIFACTHUB_REPOSITORY_ID")"
fi
refresh_index=false
if [ -n "$metadata_new" ] && [ "$metadata_new" != "$(cat "$metadata" 2>/dev/null || true)" ]; then refresh_index=true; fi
if [ "${REFRESH_INDEX:-false}" = "true" ]; then refresh_index=true; fi

if [ ${#released[@]} -gt 0 ] || { [ "$refresh_index" = "true" ] && [ -f "$out/index.yaml" ]; }; then
  if [ -f "$out/index.yaml" ]; then
    helm repo index "$dist" --url "$REPO_URL" --merge "$out/index.yaml"
  else
    helm repo index "$dist" --url "$REPO_URL"
  fi
  cp "$dist/index.yaml" "$out/index.yaml"
fi

if [ -f "$PUBLIC_KEY_FILE" ]; then cp "$PUBLIC_KEY_FILE" "$out/$PUBLIC_KEY_FILE"; fi

# Artifact Hub reads this file from the repository URL, the ID proves the ownership (verified publisher)
if [ -n "$metadata_new" ]; then
  printf '%s\n' "$metadata_new" > "$metadata"
  # also at the root of the GitHub Pages site (https://<owner>.github.io/<repo>/artifacthub-repo.yml)
  printf '%s\n' "$metadata_new" > "$PAGES_DIR/artifacthub-repo.yml"
else
  echo "::notice::Neither $METADATA_FILE nor the variable ARTIFACTHUB_REPOSITORY_ID exists, the repository is not a verified publisher on Artifact Hub yet. See docs/RELEASING.md."
fi

# landing page of https://<owner>.github.io/<repo>/
cp README.md "$PAGES_DIR/README.md"

git -C "$PAGES_DIR" add --all
if git -C "$PAGES_DIR" diff --cached --quiet; then
  echo "The Helm repository is up to date"
else
  message="Update Helm repository"
  if [ ${#released[@]} -eq 1 ]; then message="Release ${released[0]}"; fi
  if [ ${#released[@]} -gt 1 ]; then message="Release ${#released[@]} chart versions (${released[0]} to ${released[-1]})"; fi
  git -C "$PAGES_DIR" commit --quiet -m "$message"
  if [ "$DRY_RUN" = "true" ]; then
    echo "Dry run, not pushing gh-pages"
  else
    git -C "$PAGES_DIR" push origin gh-pages
  fi
fi

# --- GitHub releases ---------------------------------------------------------------------
if [ "$DRY_RUN" != "true" ] && [ ${#released[@]} -gt 0 ]; then
  for release in "${released[@]}"; do
    files=("$dist/$release.tgz")
    if [ -f "$dist/$release.tgz.prov" ]; then files+=("$dist/$release.tgz.prov"); fi
    chart_name="${release%-*}"
    app_version="$(awk '$1 == "appVersion:" { print $2 }' "$stage/charts/${release##*-}/$chart_name/Chart.yaml")"
    notes="Helm chart \`$chart_name\` version \`${release##*-}\` with the default values for Business Central \`$app_version\`.

\`\`\`
helm repo add bc-helm-charts $REPO_URL
helm repo update
helm install my-release bc-helm-charts/$chart_name --version ${release##*-}
\`\`\`"
    if gh release view "$release" > /dev/null 2>&1; then
      echo "GitHub release $release already exists"
    else
      gh release create "$release" "${files[@]}" --title "$release" --notes "$notes" --target "$(git rev-parse HEAD)"
    fi
  done
fi

echo "Released: ${released[*]:-nothing}"
