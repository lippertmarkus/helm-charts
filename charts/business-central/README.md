# Microsoft Dynamics 365 Business Central

![Version: 29.2.0](https://img.shields.io/badge/Version-29.2.0-informational?style=flat-square)  ![Type: application](https://img.shields.io/badge/Type-application-informational?style=flat-square)  ![AppVersion: 29.2.59433.0](https://img.shields.io/badge/AppVersion-29.2.59433.0-informational?style=flat-square)

> Streamline your processes, make smarter decisions, and accelerate growth with Dynamics 365 Business Central — a comprehensive business management solution designed for small to medium-sized businesses.
>
> -- <cite>[Business Central Product Page](https://dynamics.microsoft.com/en-us/business-central/overview/)</cite>

This is an **unofficial** Helm chart for running Microsoft Dynamics 365 Business Central on Kubernetes.

## Prerequisites

- Kubernetes: `>=1.19.0-0`
- Helm 3 or Helm 4
- Windows nodes in your cluster (Windows Server 2019, 2022 or 2025)

## TL;DR;

If you use a managed Kubernetes cluster or your on-premises cluster supports `LoadBalancer` services, the easiest way to install is:
```
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm repo update
helm install my-release bc-helm-charts/business-central --set service.type=LoadBalancer --set image.tag=ltsc2022
```
Set `image.tag` to the Windows version of your nodes (`ltsc2019`, `ltsc2022` or `ltsc2025`, see [below](#choosing-the-image-tag-for-your-windows-nodes)). Follow the instructions displayed after the installation on how to get the external IP to access the Business Central web client.

> This chart was created by [Markus Lippert](https://github.com/lippertmarkus/helm-charts) and was distributed via `https://charts.lippertmarkus.com`, which is not available any more. It is now maintained and published at [scholtz/bc-helm-charts](https://github.com/scholtz/bc-helm-charts). See [Migrating from the lippertmarkus repository](#migrating-from-the-lippertmarkus-repository).

Have a look at the [common scenarios section](#common-scenarios) to quickly get familiar with the core possibilities of this chart.

## Introduction

This chart deploys Microsoft Dynamics 365 Business Central based on the [official container images from Microsoft](https://github.com/microsoft/nav-docker/). It aims to simplify deployment of Business Central within a cluster.

It supports using [Business Central artifacts](https://freddysblog.com/2020/06/25/changing-the-way-you-run-business-central-in-docker/) to set up the desired version on-demand as well as pre-built images. Further you can easily secure your passwords, use an external database, use custom scripts to override the default behavior, setup access via ingress or a load balancer and automatically download and publish AL extensions on startup.

## Installing the Chart

To install the chart with the release name `myrelease` and the default configuration (generic image for Windows Server 2019 nodes, latest Business Central on-premises release) use:
```
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm repo update
helm install myrelease bc-helm-charts/business-central
```

### Chart versions and Business Central versions

The version of the chart follows the version of Business Central: the chart version `<major>.<minor>.<patch>` contains the default values (`image.artifactUrl`) for Business Central `<major>.<minor>`. Without `--version` you get the latest Business Central version, with `--version` you choose the Business Central version:
```
helm install myrelease bc-helm-charts/business-central --version "28.7.x"   # Business Central 28.7
helm install myrelease bc-helm-charts/business-central --version "27.x"     # latest Business Central 27
helm search repo bc-helm-charts/business-central --versions                 # all available versions
```

The patch version is not related to Business Central. It is increased when Microsoft publishes a new build of that Business Central version or when the chart itself is improved. Improvements of the chart are released for all minor versions of the latest three major versions of Business Central, so `helm upgrade --version "28.7.x"` gets you the latest chart without changing the Business Central version.

If you use other artifacts than the default ones (e.g. a localization, sandbox artifacts or a pre-built image), set `image.artifactUrl` and `image.tag` yourself. The Business Central version is then independent of the chart version and you can simply use the latest chart.

### Verifying the chart

The chart packages are signed. To verify the [provenance](https://helm.sh/docs/topics/provenance/) on installation, import the public key and use `--verify`:
```
curl -fsSL https://scholtz.github.io/bc-helm-charts/helm/pgp-public-key.asc | gpg --dearmor > bc-helm-charts.gpg
helm install myrelease bc-helm-charts/business-central --verify --keyring bc-helm-charts.gpg
```

The default configuration only allows cluster-internal access to your Business Central instance (`ClusterIP` service). Follow the instructions displayed after the installation on how to use `kubectl port-forward` to gain access.

For external access you may want to use ingress, a load balancer or expose the service via your node ports by configuring `ingress.*` or `service.type`.

## Uninstalling the Chart

For uninstalling your release `myrelease` execute:
```
helm uninstall myrelease
```

This removes all resources from your cluster, except for the secret with the passwords (it is named like the release and can be deleted with `kubectl delete secret`) and volumes which were created for `volumes`, depending on the reclaim policy of your storage class.

## Migrating from the lippertmarkus repository

Existing releases which were installed from `https://charts.lippertmarkus.com` can be upgraded in place, values files of chart version 2.x continue to work:
```
helm repo remove lippertmarkus
helm repo add bc-helm-charts https://scholtz.github.io/bc-helm-charts/helm/
helm repo update
helm upgrade myrelease bc-helm-charts/business-central -f config.yml
```

The chart versions now follow the version of Business Central (e.g. `29.2.0`), so they are all newer than the previous chart versions 2.x. Things to be aware of when upgrading from 2.x:

- The **defaults** of `image.tag` and `image.artifactUrl` changed, as the previous ones are not available for download any more. If you did not set them yourself, the upgrade installs the Business Central version of the chart version you upgrade to (the latest one without `--version`). Use `--version` or set both values explicitly to control which version you get.
- The default artifacts are now the `onprem` artifacts instead of the `sandbox` ones, as sandbox artifacts are only available for a limited time.
- Kubernetes 1.19 or newer is required.
- The generated admin password is kept on upgrades.

## Common Scenarios

The next sections describe some common scenarios and the required configuration for them. While you can directly specify configuration parameters on `helm install` with `--set`, the next sections also show parts of configuration files which can be used on installation like:
```
helm install myrelease bc-helm-charts/business-central -f config.yml
```

You can find a detailed explanation of all the presented configuration options within the [configuration reference](#configuration).

### Accessing Business Central

There are four ways for accessing Business Central:

- The default configuration only allows **cluster-internal** access to your Business Central instance (`ClusterIP` service). Follow the instructions displayed after the installation on how to use `kubectl port-forward` to gain access.

- If you use a managed Kubernetes cluster or your on-premises cluster supports **`LoadBalancer`** services, the easiest way to set up external access is to set `service.type` to `LoadBalancer`. Follow the instructions displayed after the installation on how to get the external IP to access the Business Central web client.

- You can also access Business Central **via ports of the nodes** in your cluster by setting `service.type` to `NodePort`. Follow the instructions displayed after the installation on how to get the port to access the Business Central web client via your Nodes.

- Using **Ingress** is another option. If you already have an [ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/) deployed you can just enable the ingress option and define the hosts where the web client and web service endpoints should be accessible at:
```yaml
ingress:
  - name: web
    ingressClassName: nginx  # optional, uses the default ingress class otherwise
    hosts:
      - host: bc1.example.com
        path: /  # optional, use a sub path
        servicePort: web
      - host: dev.bc1.example.com
        servicePort: dev
    tls:  # optional
      - secretName: bc1-tls
        hosts:
          - bc1.example.com
```
You can define multiple ingress resources, e.g. if the endpoints need different annotations. Each one is named `<release name>-<name>`.

### Using artifacts and pre-built images

There are many versions of Business Central as well as monthly updates. Beyond there's a requirement for Windows Containers that the Windows version of the base image of a container must match the version of the host OS (when using process isolation).

Instead of providing images for each Business Central version on each Windows version, Microsoft [decided](https://freddysblog.com/2020/06/25/changing-the-way-you-run-business-central-in-docker/) to instead provide *generic images* for each Windows version as well as artifacts for installing Business Central onto those generic images. You can either use the artifact to create your own images based on the generic image or use the generic image directly and specify the artifacts which get downloaded and installed at startup.

To use the **generic image and artifacts**, set:
```yaml
image:
  repository: mcr.microsoft.com/businesscentral
  tag: ltsc2022
  artifactUrl: "https://bcartifacts-exdbf9fwegejdqak.b02.azurefd.net/onprem/29.2.59433.0/w1"
```

The artifact URL has the format `https://bcartifacts-exdbf9fwegejdqak.b02.azurefd.net/<type>/<version>/<country>` where the type is `onprem` or `sandbox` and the country is `w1` or a localization like `de`, `us` or `dk`. For getting the artifact URL of a specific version you can use the [BcContainerHelper PowerShell module](https://www.powershellgallery.com/packages/BcContainerHelper/) with the `Get-BcArtifactUrl` Cmdlet like described [here](https://freddysblog.com/2020/06/25/working-with-artifacts/). Note that the previously used host `bcartifacts.azureedge.net` was shut down by Microsoft, replace it with the host above in existing values files.

The default of `image.artifactUrl` are the on-premises artifacts (`w1`) of the Business Central version the chart version is made for, which is also the `appVersion` of the chart.

#### Choosing the image tag for your Windows nodes

The Windows version of the image has to match the Windows version of the nodes which run the Pod. For the generic image use one of the following tags, which are updated by Microsoft with the monthly Windows updates:

| Windows nodes | `image.tag` |
|---------------|-------------|
| Windows Server 2019 | `ltsc2019` (default) |
| Windows Server 2022 | `ltsc2022` |
| Windows Server 2025 | `ltsc2025` |

There's also [a list of all available tags](https://mcr.microsoft.com/v2/businesscentral/tags/list) with tags for specific Windows builds like `10.0.20348.6016`. Those are removed by Microsoft after some time, so prefer the tags above or copy the image to your own registry. If you have nodes with different Windows versions, add the version to the `nodeSelector`, e.g. `node.kubernetes.io/windows-build: "10.0.20348"`.

If you want to use **pre-built images** instead, just set your own image and remove the artifact URL:
```yaml
image:
  repository: myrepo/myimage
  tag: "29.2.59433.0-w1"
  artifactUrl: ""
```

You can build your own image with the `New-BcImage` Cmdlet of the BcContainerHelper PowerShell module like described [here](https://freddysblog.com/2020/06/25/working-with-artifacts/).

### Using external databases

When using a generic image and artifacts there's a demonstration database available. If you use your own pre-built images you could also add your own database to the image.

Instead of using those databases you can further use an external database:
```yaml
database:
  custom: true
  server: "myserver.database.windows.net"
  instance: ""  # use default SQL server instance
  name: "cronus"
  username: "sa"
  #password: ""  # insecure plaintext password, use encrypted password below is recommended
  securePassword: "76492d1116743f042..."

passwordKeySecretName: "mysecret"   # only needed with database.securePassword
```

Details on how to encrypt your password are explained in the next section.

### Setting a password

When you don't set a password, a random one will be generated for the admin user. This isn't secure but helps you getting started quickly. You can set a specific password by using one of the following:
```yaml
#password: ""  # insecure plaintext password, using encrypted password below is recommended
securePassword: "76492d1116743f042..."

passwordKeySecretName: "mysecret"  # only needed with securePassword
```

A generated password is stored in a secret named like the release and is kept when upgrading the release. If you deploy with a GitOps tool which renders the chart on its own (e.g. Argo CD), always set a password, as a new one is generated on every sync otherwise.

To create a new AES key, encrypt a password with it and store the key within a Kubernetes secret you can use the following PowerShell code:
```powershell
# Create a new key
$passwordKey = New-Object Byte[] 16
[Security.Cryptography.RNGCryptoServiceProvider]::Create().GetBytes($passwordKey)

# Store the key within a Kubernetes secret
kubectl create secret generic mysecret --from-literal=passwordKey=$passwordKey

# Encrypt our password with the key
$securePassword = ConvertFrom-SecureString -SecureString (Get-Credential).Password -Key $passwordKey
```

Within the chart configuration you now set `passwordKeySecretName` to the name of the secret you created and `securePassword` or `database.securePassword` to your encrypted password stored in `$securePassword`.

### Modifying default behavior

The official image of Business Central [allows modifying the default behavior](https://github.com/microsoft/nav-docker/blob/master/HOWTO.md#appendix-1--scripts) by adding custom script with the same filename as the original ones which are then called instead. You can easily add those scripts like in the following:
```yaml
customScripts:
  AdditionalSetup.ps1: |-
    if ($true) {
        Write-Host "This was created by Kubernetes."
    }
```

### Configuration via environment variables

There are [a lot of environment variables](https://github.com/microsoft/nav-docker/blob/master/generic/Run/SetupVariables.ps1) you can use for configuring the Business Central container. Some of them like the ones for using external databases, specifying (secure) passwords and artifacts are set through the exposed Helm configuration parameters described before for simplicity. You can set the other ones in `env`:

```yaml
env:
  username: admin
  HttpSite: "N"
  # ...
```

If the value of a variable should come from a secret or a config map, use `extraEnv` (or `envFrom`) with the usual Kubernetes syntax:
```yaml
extraEnv:
  - name: licensefile
    valueFrom:
      secretKeyRef:
        name: mylicense
        key: url
```

### Persisting data and mounting files

Without further configuration all data is lost when the Pod is recreated. With `volumes` you can create persistent volume claims (or use existing ones) and mount them into the container, e.g. for the database files. You can also mount a single key of a secret as a file, e.g. a license:
```yaml
volumes:
  - name: db
    storageClassName: managed-csi-premium
    accessModes:
      - ReadWriteOnce
    storageRequest: 12Gi
    mountPath: 'C:\DatabasesVol'
  - name: share
    existingClaim: myclaim
    mountPath: 'C:\share'
  - name: license
    secret: mylicenses
    secretKey: mylic-bc
    secretFileName: mylic.bclicense
    mountPath: 'C:\license'
```

For any other type of volume use `extraVolumes` and `extraVolumeMounts` with the usual Kubernetes syntax.

### DNS

Per default the Pod uses the public DNS server `8.8.8.8` instead of the DNS of the cluster (like in previous versions of the chart). If Business Central needs to resolve cluster-internal names, e.g. of a SQL Server running in the cluster, switch to the cluster DNS:
```yaml
dns:
  dnsPolicy: ""
  dnsConfig: null
```

### Automatically publishing AL extensions on startup (experimental)

If you deploy a Business Central environment you often also want to deploy an AL extension. To automate this as well you can use the publish option of the chart. The two default images are used to first download AL extensions from a NuGet feed and afterwards deploy them via the development endpoint.

To use this you need to configure which NuGet feed to use and which AL extensions should be downloaded:
```yaml
publish:
  enabled: true
  download:
    params:
      nugetLocation: "https://myorg.pkgs.visualstudio.com/myproj/_packaging/myfeed/nuget/v3/index.json"
      patSecretName: "mypat"
      dependencies:
        # This downloads two NuGet Packages Comp_AppName and Comp_AppName2 with the version 1.2.3.4
        - publisher: Comp
          name: AppName
          version: "1.2.3.4"
        - publisher: Comp
          name: AppName2
          version: "1.2.3.4"
```

For access to the NuGet feed you need to create a personal access token and store it within a Kubernetes secret referenced in `publish.download.params.patSecretName`:
```
kubectl create secret generic mypat --from-literal=pat=MwBEAE...
```

When using this, **make sure to include** `--wait --timeout=10m` in your `helm install` to make sure that the hook is executed after Business Central is up and healthy.

### Disabling access to endpoints

For some environments you may want to disable external access to some endpoints like the ones for development, OData or SOAP. Per default all endpoints can be accessed. By setting the port of specific endpoints to an empty string, you can disable the access:
```yaml
service:
  ports:
    # access to web client is still allowed (default configuration values)
    soap: ""  # disable SOAP
    odata: ""  # disable OData
    dev: ""  # disable development endpoint
    dl: ""  # disable file access endpoint
```

The snapshot debugger endpoint (`snap`) and SSH (`ssh`, exposed via an additional `LoadBalancer` service) are disabled per default and can be enabled by setting a port.

## Configuration Reference

The chart contains a [JSON schema](values.schema.json) for the values, so typos in the structure of your configuration are reported by `helm install`, `helm upgrade`, `helm lint` and `helm template`.

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| affinity | object | `{}` | Constrain which nodes the workload is eligible to be scheduled on, see [Kubernetes docs](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#node-affinity). |
| commonLabels | object | `{}` | Additional [labels](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels) to add to all resources created by the chart. |
| customScripts | object | `{}` | Add custom PowerShell scripts to the container. They can override the default scripts like described [here](https://github.com/microsoft/nav-docker/blob/master/HOWTO.md#appendix-1--scripts). |
| database.custom | bool | `false` | Enable to connect to an external SQL server with a Business Central database. |
| database.instance | string | `""` | SQL Server instance to connect to, e.g. `SQL2019`. Leave empty to use the default instance. |
| database.name | string | `""` | Name of the database to connect to, e.g. `cronus`. |
| database.password | string | `""` | **Insecure** clear-text password of the user to connect with. Consider using `database.securePassword` and `passwordKeySecretName` instead. |
| database.securePassword | string | `""` | AES-encrypted password of the user to connect with. Requires `passwordKeySecretName` to be set. See [here](#setting-a-password) on how this works. |
| database.server | string | `""` | SQL Server to connect to, e.g. `myserver.database.windows.net`. |
| database.username | string | `""` | User used to connect to the SQL database, e.g. `sa`. |
| dns.dnsConfig | object | `{"nameservers":["8.8.8.8"]}` | [DNS config](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/#pod-dns-config) of the Pod. |
| dns.dnsPolicy | string | `"None"` | [DNS policy](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/#pod-s-dns-policy) of the Pod. Set `dns.dnsPolicy` to `""` and `dns.dnsConfig` to `null` to use the DNS of the cluster, e.g. to resolve cluster-internal names. |
| env | object | *The three variables below are set per default* | Configure application via environment variables. See `values.yaml` for more options you can add. |
| env.Accept_eula | string | `"Y"` | Whether to accept (`Y`) or decline (`N`) the [EULA](https://go.microsoft.com/fwlink/?linkid=861843). |
| env.Accept_outdated | string | `"Y"` | Whether to allow running Business Central versions which are no longer the latest (`Y`) or not (`N`). |
| env.UseSSL | string | `"N"` | Whether to use SSL for the webclient (`Y`) or not (`N`). If set to `Y` generates a self-signed certificate per default. |
| envFrom | list | `[]` | Sources to populate environment variables from, see [Kubernetes docs](https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/#configure-all-key-value-pairs-in-a-configmap-as-container-environment-variables). |
| extraEnv | list | `[]` | Additional environment variables in the Kubernetes format, e.g. for values from secrets or config maps. E.g. `[{"name": "licensefile", "valueFrom": {"secretKeyRef": {"name": "mysecret", "key": "licenseUrl"}}}]` |
| extraVolumeMounts | list | `[]` | Additional volume mounts in the Kubernetes format to add to the Business Central container. |
| extraVolumes | list | `[]` | Additional volumes in the Kubernetes format to add to the Pod, e.g. `emptyDir`, `configMap` or CSI volumes. |
| fullnameOverride | string | `""` | Override the full name of the deployment, e.g. `myfullnameoverride`. |
| image.artifactUrl | string | `"https://bcartifacts-exdbf9fwegejdqak.b02.azurefd.net/onprem/29.2.59433.0/w1"` | URL of the Business Central artifacts to download and setup on startup. Use `""` if you use a pre-built image in `image.repository`. See [here](#using-artifacts-and-pre-built-images) for more information around the two options. The default depends on the version of the chart, which follows the version of Business Central. |
| image.pullPolicy | string | `"IfNotPresent"` | Whether to `Always` try pulling the image or only `IfNotPresent`. |
| image.repository | string | `"mcr.microsoft.com/businesscentral"` | Repository of the image to use. You can use a generic image and set `image.artifactUrl` or use a pre-built image and set `image.artifactUrl` to `""`. See [here](#using-artifacts-and-pre-built-images) for more information around the two options. |
| image.tag | string | `"ltsc2019"` | Tag of the image to use. It has to match the Windows version of your nodes: `ltsc2019`, `ltsc2022` or `ltsc2025` for the generic image. See [here](#choosing-the-image-tag-for-your-windows-nodes). |
| imagePullSecrets | list | `[]` | List with Kubernetes secrets for pulling images from private repositories. See [docs](https://kubernetes.io/docs/concepts/containers/images/#referring-to-an-imagepullsecrets-on-a-pod). |
| ingress | list | `[]` | Ingress resources to create. E.g. `[{"name": "myingname", "ingressClassName": "nginx", "annotations": {}, "hosts":[{"host": "bc1.example.com", "path": "/", "pathType": "Prefix", "servicePort": "web"}], "tls": [{"secretName": "example-tls", "hosts": ["bc1.example.com"]}]}]` |
| livenessProbe | object | `{"failureThreshold":5,"periodSeconds":5}` | Timing of the liveness probe which runs the health check script of the image. |
| nameOverride | string | `""` | Override the name of the Helm deployment which the chart name gets prefixed with, e.g. `myoverride-business-central`. |
| nodeSelector | object | *see below* | Use to select specific nodes to schedule the deployment to like described in the Kubernetes [docs](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#nodeselector). |
| nodeSelector."kubernetes.io/os" | string | `"windows"` | OS to schedule the deployment to. |
| password | string | `""` | **Insecure** clear-text password of the admin user. Leave empty for a random password. Consider using `securePassword` and `passwordKeySecretName` instead. |
| passwordKeySecretName | string | `""` | Name of the Kubernetes secret which contains the AES key within `passwordKey` for decrypting `securePassword` or `database.securePassword`. See [here](#setting-a-password) on how this works. |
| podAnnotations | object | `{}` | [Annotations](https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/) to add to the metadata of the Pods. |
| podSecurityContext | object | `{}` | Configure the [security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) of the Pod. |
| podSelectorLabels | object | `{}` | Additional [labels](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels) to add to the metadata of the Pods. |
| priorityClassName | string | `""` | Name of the [priority class](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/) of the Pod. |
| publish | object | *see below* | **EXPERIMENTAL**: Automatically download an AL app with `publish.download.image.*` and publish it with `publish.image.*` |
| publish.affinity | object | `{}` | Constrain which nodes the publish job is eligible to be scheduled on, see [Kubernetes docs](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#node-affinity). |
| publish.download.image.pullPolicy | string | `"Always"` | Whether to `Always` try pulling the image or only `IfNotPresent`. |
| publish.download.image.repository | string | `"lippertmarkus/al-nuget"` | Repository of the image to use for downloading AL app files. |
| publish.download.image.tag | string | `"latest"` | Tag of the image to use. |
| publish.download.params | object | *see below* | Parameters for downloading the AL app files. This is currently specific for `lippertmarkus/al-nuget`. |
| publish.download.params.dependencies | list | `[]` | AL app files to download from NuGet. This get's passed as JSON to the container. E.g. `[{"name":"AppName","publisher":"Comp","version":"1.2.3.4"}]` for downloading a package `Comp_AppName` with version `1.2.3.4` |
| publish.download.params.nugetLocation | string | `""` | URL of the NuGet feed to use, e.g. `https://myorg.pkgs.visualstudio.com/myproj/_packaging/myfeed/nuget/v3/index.json` |
| publish.download.params.patSecretName | string | `""` | Name of the Kubernetes secret with a `pat` field containing a personal access token for accessing the NuGet feed. |
| publish.enabled | bool | `false` | Whether to enable automatically downloading AL app files and publish them |
| publish.image.pullPolicy | string | `"Always"` | Whether to `Always` try pulling the image or only `IfNotPresent`. |
| publish.image.repository | string | `"lippertmarkus/bc-app-import"` | Repository of the image to use for importing AL app files. |
| publish.image.tag | string | `"latest"` | Tag of the image to use. |
| publish.nodeSelector | object | *see below* | Use to select specific nodes to schedule the publish job to like described in the Kubernetes [docs](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#nodeselector). |
| publish.nodeSelector."kubernetes.io/os" | string | `"linux"` | OS to schedule the publish job to. |
| publish.tolerations | list | `[]` | List with [tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) the publish job has. |
| readinessProbe | object | `{"failureThreshold":5,"periodSeconds":5}` | Timing of the readiness probe which runs the health check script of the image. |
| replicaCount | int | `1` | Number of replicas to deploy. |
| resources | object | `{}` | Limit [CPU](https://kubernetes.io/docs/tasks/configure-pod-container/assign-cpu-resource/#specify-a-cpu-request-and-a-cpu-limit) and [memory](https://kubernetes.io/docs/tasks/configure-pod-container/assign-memory-resource/#specify-a-memory-request-and-a-memory-limit) resources this workload can use. |
| securePassword | string | `""` | AES-encrypted password of the admin user. Requires `passwordKeySecretName` to be set. See [here](#setting-a-password) on how this works. |
| securityContext | object | `{}` | Configure the [security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) of the Container. |
| service.annotations | object | `{}` | Annotations to add to the service, e.g. for configuring a cloud load balancer. |
| service.externalTrafficPolicy | string | `""` | External traffic policy of the service (`Cluster` or `Local`). Uses the Kubernetes default if not set. |
| service.loadBalancerSourceRanges | list | `[]` | List of IP ranges which are allowed to access a service of type `LoadBalancer`. |
| service.ports.dev | int | `7049` | Port of the service to access the development endpoint. Set to `""` to disable access. |
| service.ports.dl | int | `8080` | Port of the service to access the files like the AL VS code extension via web. Set to `""` to disable access. |
| service.ports.odata | int | `7048` | Port of the service to access the OData webservice. Set to `""` to disable access. |
| service.ports.snap | string | `""` | Port of the service to access the snapshot debugger endpoint, e.g. `7083`. Leave empty to disable access. |
| service.ports.soap | int | `7047` | Port of the service to access the SOAP webservices. Set to `""` to disable access. |
| service.ports.ssh | string | `""` | Port of an additional service of type `LoadBalancer` to access the container via SSH. Leave empty to disable access. |
| service.ports.web | int | `80` | Port of the service to access the web client. Set to `""` to disable access. |
| service.ports.webtls | int | `443` | Port of the service to access the web client via TLS. Set to `""` to disable access. |
| service.type | string | `"ClusterIP"` | [Type of the service](https://kubernetes.io/docs/concepts/services-networking/service/#publishing-services-service-types) which exposes Business Central, e.g. `ClusterIP`, `LoadBalancer` or `NodePort`. |
| serviceAccount.annotations | object | `{}` | Annotations to add to the created service account, e.g. for workload identity. |
| serviceAccount.create | bool | `false` | Whether to create a [service account](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/). If disabled, `serviceAccount.name` or the `default` service account of the namespace is used. |
| serviceAccount.name | string | `""` | The name of the service account to use. If `serviceAccount.create` is enabled and no name is set, the name of the release is used. |
| startupProbe | object | `{"failureThreshold":60,"initialDelaySeconds":30,"periodSeconds":10,"timeoutSeconds":2}` | Timing of the startup probe which runs the health check script of the image. The default waits up to 10 minutes for Business Central to start, increase `failureThreshold` for slow nodes or big databases. |
| terminationGracePeriodSeconds | string | `nil` | Seconds to wait for the Pod to terminate gracefully. Uses the Kubernetes default if not set. |
| tolerations | list | `[]` | List with [tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) this workload has. |
| topologySpreadConstraints | list | `[]` | [Topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) of the Pod. |
| updateStrategy | string | `"Recreate"` | The strategy to use when updating pods. Either `Recreate` or `RollingUpdate` |
| volumes | list | `[]` | Volumes to create a PVC for and attach to the Pod. E.g. `[{"name": "db", "storageClassName": "managed-csi-premium", "accessModes": ["ReadWriteOnce"], "storageRequest": "12Gi", "mountPath": "C:/DatabasesVol"}]` |

## Source Code

* <https://github.com/scholtz/bc-helm-charts/tree/master/charts/business-central>
* <https://github.com/microsoft/nav-docker>
* <https://github.com/microsoft/BCApps>

## License

This chart is licensed under the [MIT license](https://github.com/scholtz/bc-helm-charts/blob/master/LICENSE). Business Central itself and its container images are subject to the license terms of Microsoft.
