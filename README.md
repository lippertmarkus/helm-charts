# Business Central Helm Charts

[![Release Charts](https://github.com/scholtz/bc-helm-charts/actions/workflows/release.yaml/badge.svg)](https://github.com/scholtz/bc-helm-charts/actions/workflows/release.yaml)
[![Update Business Central](https://github.com/scholtz/bc-helm-charts/actions/workflows/update-business-central.yaml/badge.svg)](https://github.com/scholtz/bc-helm-charts/actions/workflows/update-business-central.yaml)
[![Artifact Hub](https://img.shields.io/endpoint?url=https://artifacthub.io/badge/repository/bc-helm-charts)](https://artifacthub.io/packages/search?repo=bc-helm-charts)

Helm charts for running [Microsoft Dynamics 365 Business Central](https://dynamics.microsoft.com/en-us/business-central/overview/) on Kubernetes clusters with Windows nodes.

## Usage

```bash
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm repo update
helm install my-release bc-helm-charts/business-central
```

Set `image.tag` to the Windows version of your nodes (`ltsc2019`, `ltsc2022` or `ltsc2025`), e.g. `--set image.tag=ltsc2022`.

## Charts

| Chart | Description |
|-------|-------------|
| [business-central](https://github.com/scholtz/bc-helm-charts/tree/master/charts/business-central) | An unofficial Helm chart for Microsoft Dynamics 365 Business Central on Kubernetes. See its [README](https://github.com/scholtz/bc-helm-charts/blob/master/charts/business-central/README.md) for all the configuration options and common scenarios. |

## Always up to date

A [scheduled workflow](https://github.com/scholtz/bc-helm-charts/blob/master/.github/workflows/update-business-central.yaml) checks every day whether Microsoft released a new version of Business Central. If so, the default of `image.artifactUrl` and the `appVersion` of the chart are updated and a new chart version is released automatically:

- a new Business Central update (e.g. 29.1 to 29.2) results in a new patch version of the chart
- a new Business Central major version (e.g. 29 to 30) results in a new minor version of the chart

Use `helm search repo bc-helm-charts/business-central --versions` to see which chart version ships which Business Central version. To stay on a specific Business Central version independently of the chart version, set `image.artifactUrl` in your values.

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

- Increase the `version` in `Chart.yaml` when changing a chart, every version is released automatically when merged to `master`.
- Document values with [helm-docs](https://github.com/norwoodj/helm-docs) comments in `values.yaml` and add them to `values.schema.json`. The `README.md` of the chart is generated from `README.md.gotmpl`, so change the template instead.
- How the release pipeline works and how it is set up is described in [docs/RELEASING.md](https://github.com/scholtz/bc-helm-charts/blob/master/docs/RELEASING.md).

## Disclaimer

This is a community project which is not affiliated with or supported by Microsoft. Running Business Central requires accepting the license terms of Microsoft and a valid license for anything else than evaluation.

## License

[MIT](https://github.com/scholtz/bc-helm-charts/blob/master/LICENSE)
