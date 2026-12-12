#!/usr/bin/env python3
"""Update the chart to the latest Business Central release.

Looks up the latest Business Central version in the artifact index published by
Microsoft and, if it is newer than the `appVersion` of the chart, updates

  * `image.artifactUrl` in values.yaml
  * `appVersion`, `version` and the `artifacthub.io/changes` annotation in Chart.yaml

The files are edited as text so that comments (used for generating the README)
and formatting are kept. Only the Python standard library is used.

The chart version gets a patch bump for a new Business Central update and a
minor bump for a new Business Central major version.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

ARTIFACT_HOST = "https://bcartifacts-exdbf9fwegejdqak.b02.azurefd.net"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+$")


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def http(url, method="GET"):
    request = urllib.request.Request(url, method=method, headers={"User-Agent": "bc-helm-charts-updater"})
    return urllib.request.urlopen(request, timeout=60)


def latest_version(artifact_type, country, major=None):
    """Return the highest version listed in the artifact index of Microsoft."""
    url = f"{ARTIFACT_HOST}/{artifact_type}/indexes/{country}.json"
    with http(url) as response:
        index = json.load(response)
    versions = [entry["Version"] for entry in index if VERSION_RE.match(entry.get("Version", ""))]
    if major is not None:
        versions = [v for v in versions if version_key(v)[0] == major]
    if not versions:
        raise SystemExit(f"No versions found in {url}")
    # the index is not sorted by version, so do not rely on its order
    return max(versions, key=version_key)


def artifact_exists(url):
    try:
        with http(url, method="HEAD") as response:
            return response.status == 200
    except urllib.error.URLError:
        return False


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return file.read()


def write(path, content):
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(content)


def substitute(pattern, replacement, text, path):
    """Replace exactly one occurrence, fail loudly if the file layout changed."""
    result, count = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"Could not find {pattern!r} in {path}")
    return result


def field(pattern, text, path):
    match = re.search(pattern, text, flags=re.MULTILINE)
    if not match:
        raise SystemExit(f"Could not find {pattern!r} in {path}")
    return match.group(1).strip().strip("\"'")


def bump(chart_version, new_major):
    major, minor, patch = (int(part) for part in chart_version.split("-")[0].split("+")[0].split("."))
    if new_major:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def set_output(**outputs):
    for name, value in outputs.items():
        print(f"{name}={value}")
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as file:
            for name, value in outputs.items():
                file.write(f"{name}={value}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chart", default="charts/business-central", help="path of the chart")
    parser.add_argument("--type", default="onprem", choices=["onprem", "sandbox"], help="artifact type to track")
    parser.add_argument("--country", default="w1", help="localization of the default artifacts")
    parser.add_argument("--major", type=int, help="only consider versions of this Business Central major version")
    parser.add_argument("--bc-version", help="use this version instead of looking up the latest one")
    parser.add_argument("--dry-run", action="store_true", help="do not change any files")
    args = parser.parse_args()

    chart_path = os.path.join(args.chart, "Chart.yaml")
    values_path = os.path.join(args.chart, "values.yaml")
    chart = read(chart_path)
    values = read(values_path)

    current = field(r"^appVersion:\s*(\S+)\s*$", chart, chart_path)
    chart_version = field(r"^version:\s*(\S+)\s*$", chart, chart_path)
    latest = args.bc_version or latest_version(args.type, args.country, args.major)
    if not VERSION_RE.match(latest):
        raise SystemExit(f"Unexpected version format: {latest}")

    print(f"Chart {chart_version} currently ships Business Central {current}, latest {args.type} release is {latest}")
    if not VERSION_RE.match(current) or version_key(latest) <= version_key(current):
        if not VERSION_RE.match(current):
            raise SystemExit(f"Unexpected appVersion in {chart_path}: {current}")
        print("Nothing to do.")
        set_output(updated="false", bc_version=current, chart_version=chart_version)
        return 0

    artifact_url = f"{ARTIFACT_HOST}/{args.type}/{latest}/{args.country}"
    if not artifact_exists(artifact_url):
        # the index can be ahead of the artifacts, try again with the next run
        print(f"::warning::Artifacts for {latest} are not available yet at {artifact_url}")
        set_output(updated="false", bc_version=current, chart_version=chart_version)
        return 0

    new_major = version_key(latest)[0] != version_key(current)[0]
    new_chart_version = bump(chart_version, new_major)

    values = substitute(r"^(  artifactUrl:\s*).*$", rf"\g<1>{artifact_url}", values, values_path)
    chart = substitute(r"^(version:\s*).*$", rf"\g<1>{new_chart_version}", chart, chart_path)
    chart = substitute(r"^(appVersion:\s*).*$", rf"\g<1>{latest}", chart, chart_path)
    newline = "\r\n" if "\r\n" in chart else "\n"
    changes = newline.join(
        [
            "  artifacthub.io/changes: |",
            "    - kind: changed",
            f"      description: Default Business Central version updated from {current} to {latest}",
        ]
    )
    # replace the whole block scalar of the annotation (all lines indented deeper than the key)
    chart = substitute(
        r"^  artifacthub\.io/changes: \|[^\S\r\n]*(?:\r?\n    [^\r\n]*)*",
        changes.replace("\\", "\\\\"),
        chart,
        chart_path,
    )

    print(f"Updating Business Central {current} -> {latest}, chart {chart_version} -> {new_chart_version}")
    if args.dry_run:
        print("Dry run, not writing any files.")
        set_output(updated="false", bc_version=latest, chart_version=new_chart_version)
        return 0

    write(values_path, values)
    write(chart_path, chart)
    set_output(updated="true", bc_version=latest, chart_version=new_chart_version, previous_bc_version=current)
    return 0


if __name__ == "__main__":
    sys.exit(main())
