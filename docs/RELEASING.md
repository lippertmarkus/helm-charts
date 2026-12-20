# Releasing and repository setup

This document is for maintainers of this repository (or of a fork). It describes how the charts get released and the one-time setup which is needed for it.

## How it works

The version of the chart follows the version of Business Central. There is one line of chart versions per Business Central minor version: chart `29.2.x` contains the default values for Business Central 29.2, chart `28.7.x` the ones for 28.7. The chart source on `master` is the same for all of them, only `version`, `appVersion`, `image.artifactUrl` and the change log are set per version when releasing.

| Workflow | Trigger | What it does |
|----------|---------|--------------|
| [Lint and Test Charts](../.github/workflows/lint-test.yaml) | pull requests | `ct lint`, renders the chart with every file in `charts/*/ci/` using Helm 3 and Helm 4, validates the manifests with kubeconform and does a complete dry run of the release with a throwaway signing key. |
| [Release Charts](../.github/workflows/release.yaml) | daily, push to `master`, manually | Runs [`scripts/release.sh`](../scripts/release.sh), which releases all chart versions which are missing. |

### What gets released

[`scripts/prepare_releases.py`](../scripts/prepare_releases.py) reads the artifact index of Microsoft (`https://bcartifacts-exdbf9fwegejdqak.b02.azurefd.net/onprem/indexes/w1.json`) and maintains all minor versions of the latest three major versions of Business Central (the current one and two back). For each of them it compares the latest build and a digest of the chart source with what was released last (stored in `helm/versions.json` of the Helm repository). A new chart version is released if

- the Business Central version is new: chart `<major>.<minor>.0`
- Microsoft published a new build of the Business Central version: next patch version
- the chart source on `master` changed (anything in the chart folder except `README.md` and `ci/`): next patch version for **every** maintained Business Central version

So a merged change of the chart results in about 30 new chart versions. Describe the change in the annotation `artifacthub.io/changes` of `Chart.yaml`, it is shown as change log on Artifact Hub. `version` and `appVersion` in `Chart.yaml` and `image.artifactUrl` in `values.yaml` on `master` are set by the pipeline to the newest version, do not change them manually.

Chart versions of Business Central versions which are not maintained any more stay in the Helm repository, they just do not get new patch versions.

The following optional repository variables (Settings > Secrets and variables > Actions > Variables) change what is tracked:

| Variable | Default | Description |
|----------|---------|-------------|
| `BC_MAJORS` | `3` | Number of Business Central major versions to maintain |
| `BC_ARTIFACT_TYPE` | `onprem` | `onprem` or `sandbox` |
| `BC_ARTIFACT_COUNTRY` | `w1` | Localization of the default artifacts, e.g. `de` |

On-premises artifacts are used because there is about one per month and they stay available, while there are several sandbox builds every day which are removed after a while. The `image.tag` is the same for all versions, `ltsc2019` always is the latest generic image.

### What gets published

The Helm repository is the folder `helm/` of the `gh-pages` branch, served by GitHub Pages at `https://scholtz.github.io/bc-helm-charts/helm/`. It contains:

- `index.yaml`, the index of the Helm repository
- `<chart>-<version>.tgz` and `<chart>-<version>.tgz.prov`, the chart packages and their signatures
- `versions.json`, what was released for which Business Central version (used by the pipeline)
- `pgp-public-key.asc`, the public key to verify the signatures with
- `artifacthub-repo.yml`, the metadata which makes the repository a verified publisher on Artifact Hub (also published at the root of the site, `https://scholtz.github.io/bc-helm-charts/artifacthub-repo.yml`)

Additionally a GitHub release named `<chart>-<version>` with the package attached is created for every chart version.

### Removing a released version

Delete its `.tgz` and `.tgz.prov` from `helm/` of the `gh-pages` branch, remove its entry from `helm/index.yaml` and delete the GitHub release and tag. Keep `versions.json`, otherwise the version is released again.

## One-time setup

### 1. Workflow permissions

Settings > Actions > General > Workflow permissions has to be "Read and write permissions", as the workflows push to `master` and `gh-pages` and create releases. If `master` is protected, the `github-actions[bot]` needs to be allowed to push.

### 2. GitHub Pages

After the first run of the release workflow created the `gh-pages` branch: Settings > Pages > Build and deployment > Source "Deploy from a branch", branch `gh-pages`, folder `/ (root)`.

Verify with:

```bash
curl -fsSL https://scholtz.github.io/bc-helm-charts/helm/index.yaml
```

### 3. Signing key

The packages are signed with a PGP key ([Helm provenance](https://helm.sh/docs/topics/provenance/)). The release workflow fails without the secrets below, because a chart version which was released unsigned can not be signed afterwards. In a fork you can set the repository variable `ALLOW_UNSIGNED_RELEASE` to `true` to release unsigned packages.

Create a key (RSA, as it is supported by all Helm versions) which is only used for this repository:

```bash
export GNUPGHOME="$(mktemp -d)"
gpg --batch --passphrase 'CHOOSE-A-PASSPHRASE' --quick-generate-key "bc-helm-charts <scholtz@users.noreply.github.com>" rsa4096 sign never
gpg --armor --export > pgp-public-key.asc
gpg --batch --pinentry-mode loopback --passphrase 'CHOOSE-A-PASSPHRASE' --armor --export-secret-keys > private-key.asc
gpg --list-keys --with-colons | awk -F: '$1 == "fpr" { print $10; exit }'   # the fingerprint
```

Then:

1. Add the repository secrets `GPG_PRIVATE_KEY` (content of `private-key.asc`) and `GPG_PASSPHRASE`, e.g. with `gh secret set GPG_PRIVATE_KEY < private-key.asc` and `gh secret set GPG_PASSPHRASE`.
2. Store `private-key.asc` and the passphrase somewhere safe (password manager) and delete the file. Never commit it.
3. Commit `pgp-public-key.asc` to the root of the repository. The release fails if the packages can not be verified with this key.
4. Add the fingerprint to the annotations of `charts/business-central/Chart.yaml`, so that Artifact Hub is able to show how to verify the chart:

   ```yaml
   annotations:
     artifacthub.io/signKey: |
       fingerprint: <FINGERPRINT>
       url: https://scholtz.github.io/bc-helm-charts/helm/pgp-public-key.asc
   ```

Only chart versions which are released after this are signed.

Verify with:

```bash
curl -fsSL https://scholtz.github.io/bc-helm-charts/helm/pgp-public-key.asc | gpg --dearmor > bc-helm-charts.gpg
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm pull bc-helm-charts/business-central --verify --keyring bc-helm-charts.gpg
```

### 4. Artifact Hub

1. Sign in at <https://artifacthub.io>, open the Control Panel and choose "Add repository".
2. Kind "Helm charts", name `bc-helm-charts`, URL `https://scholtz.github.io/bc-helm-charts/helm/`.
3. After the repository was added, copy its ID from the control panel ("ID" on the card of the repository).
4. Put it into `artifacthub-repo.yml` in the root of this repository (`repositoryID: <ID>`) and merge it to `master`. The "Release Charts" workflow publishes the file to the Helm repository. In a fork without that file the repository variable `ARTIFACTHUB_REPOSITORY_ID` is used instead.
5. With the next processing of the repository by Artifact Hub (takes up to 30 minutes) it is marked as **verified publisher**.

What Artifact Hub shows comes from the chart:

| Shown on Artifact Hub | Source |
|-----------------------|--------|
| Verified publisher | `artifacthub-repo.yml` in the Helm repository with the matching `repositoryID` (source: `artifacthub-repo.yml` on `master`) |
| Signed | the `.prov` file next to the package, and the annotation `artifacthub.io/signKey` |
| Values schema | `values.schema.json` of the chart |
| Links to this repository | `home`, `sources` and the annotation `artifacthub.io/links` in `Chart.yaml` |
| Changes | the annotation `artifacthub.io/changes` in `Chart.yaml` (replaced by the pipeline for releases caused by a new Business Central version) |
| README | `README.md` of the chart |

## Running things locally

```bash
# what would be released? (writes the charts to release to ./stage)
git worktree add ../gh-pages origin/gh-pages
python3 scripts/prepare_releases.py --pages-dir ../gh-pages --stage-dir ./stage

# regenerate the README of the chart
helm-docs --chart-search-root charts

# lint and render
helm lint --strict charts/business-central
for f in charts/business-central/ci/*-values.yaml; do helm template my-release charts/business-central -f "$f" > /dev/null; done
```
