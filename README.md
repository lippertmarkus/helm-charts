# Business Central Helm Charts

[![Release Charts](https://github.com/scholtz/bc-helm-charts/actions/workflows/release.yaml/badge.svg)](https://github.com/scholtz/bc-helm-charts/actions/workflows/release.yaml)
[![Artifact Hub](https://img.shields.io/endpoint?url=https://artifacthub.io/badge/repository/bc-helm-charts)](https://artifacthub.io/packages/search?repo=bc-helm-charts)

Helm charts for running [Microsoft Dynamics 365 Business Central](https://dynamics.microsoft.com/en-us/business-central/overview/) on Kubernetes clusters with Windows nodes.

## Usage

```bash
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm repo update
helm install my-release bc-helm-charts/business-central
```

Set `image.tag` to the Windows version of your nodes (`ltsc2019`, `ltsc2022` or `ltsc2025`), e.g. `--set image.tag=ltsc2022`.

## Versions

The version of the chart follows the version of Business Central. The chart version `<major>.<minor>.<patch>` contains the default values for Business Central `<major>.<minor>`:

| You want | Install with |
|----------|--------------|
| the latest Business Central | `helm install my-release bc-helm-charts/business-central` |
| Business Central 28.7 | `helm install my-release bc-helm-charts/business-central --version "28.7.x"` |
| the latest Business Central 27 | `helm install my-release bc-helm-charts/business-central --version "27.x"` |

The patch version is not related to Business Central. It is increased when Microsoft publishes a new build of that Business Central version or when the chart itself is improved. `helm search repo bc-helm-charts/business-central --versions` lists all chart versions with the exact Business Central version (`APP VERSION`) they install.

## Charts

| Chart | Description |
|-------|-------------|
| [business-central](https://github.com/scholtz/bc-helm-charts/tree/master/charts/business-central) | An unofficial Helm chart for Microsoft Dynamics 365 Business Central on Kubernetes. See its [README](https://github.com/scholtz/bc-helm-charts/blob/master/charts/business-central/README.md) for all the configuration options and common scenarios. |

## Always up to date

A [workflow](https://github.com/scholtz/bc-helm-charts/blob/master/.github/workflows/release.yaml) checks every day which Business Central versions Microsoft published and releases the chart versions automatically:

- a new Business Central version (e.g. 29.3 or 30.0) results in a new chart version (`29.3.0` or `30.0.0`)
- a new build of an existing Business Central version results in a new patch version (e.g. `28.7.1`)
- an improvement of the chart is released as a new patch version for **every** minor version of the latest three major versions of Business Central, so you get fixes of the chart without having to change the Business Central version

Chart versions of older Business Central versions stay available, but do not get updates any more.

## Signed charts

The chart packages are signed, you can verify their integrity and origin with the [public key](https://scholtz.github.io/bc-helm-charts/helm/pgp-public-key.asc):

```bash
curl -fsSL https://scholtz.github.io/bc-helm-charts/helm/pgp-public-key.asc | gpg --dearmor > bc-helm-charts.gpg
helm pull bc-helm-charts/business-central --verify --keyring bc-helm-charts.gpg
```

## Migrating from `charts.lippertmarkus.com`

The chart was created by [Markus Lippert](https://github.com/lippertmarkus/helm-charts) and was published at `https://charts.lippertmarkus.com`, which is not available any more. This repository continues it. Existing releases can be upgraded in place and existing values files continue to work:

```bash
helm repo remove lippertmarkus
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm repo update
helm upgrade my-release bc-helm-charts/business-central -f my-values.yaml
```

Have a look at the [migration notes](https://github.com/scholtz/bc-helm-charts/blob/master/charts/business-central/README.md#migrating-from-the-lippertmarkus-repository) before upgrading, as the default Business Central version changed.

## Contributing

[Issues](https://github.com/scholtz/bc-helm-charts/issues) and pull requests are welcome, whether it is a question, a bug report or an improvement of the charts or the documentation. Pull requests are linted with [chart-testing](https://github.com/helm/chart-testing) and the charts are rendered and validated with Helm 3 and Helm 4. As Business Central needs Windows nodes, the charts are not installed into a cluster by the pipeline.

- Do not change `version` and `appVersion` in `Chart.yaml`, they are set by the release pipeline. Describe your change in the annotation `artifacthub.io/changes` instead. When merged to `master`, the change is released automatically for all maintained Business Central versions.
- Document values with [helm-docs](https://github.com/norwoodj/helm-docs) comments in `values.yaml` and add them to `values.schema.json`. The `README.md` of the chart is generated from `README.md.gotmpl`, so change the template instead.
- How the release pipeline works and how it is set up is described in [docs/RELEASING.md](https://github.com/scholtz/bc-helm-charts/blob/master/docs/RELEASING.md).

## Disclaimer

This is a community project which is not affiliated with or supported by Microsoft. Running Business Central requires accepting the license terms of Microsoft and a valid license for anything else than evaluation.

## License

[MIT](https://github.com/scholtz/bc-helm-charts/blob/master/LICENSE)
