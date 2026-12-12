#!/usr/bin/env python3
"""Plan and stage the chart versions which have to be released.

The version of the chart follows the version of Business Central:

    chart 29.2.x  ->  default values for Business Central 29.2
    chart 28.7.x  ->  default values for Business Central 28.7

There is one "line" of chart versions per Business Central minor version
(<major>.<minor>). All lines of the latest Business Central major versions
(--majors, default 3: the current one and two back) are maintained. The patch
version is a counter per line which is increased whenever

  * Microsoft publishes a new build of that Business Central minor version, or
  * the chart itself (templates, values, schema, ...) changes on master.

The chart source on master is the same for all lines, only `version`,
`appVersion`, `image.artifactUrl` and the change log differ. This script
compares what should be released with what was released already
(helm/versions.json in the Helm repository) and writes a copy of the chart
for every version which has to be released into the staging directory.
scripts/release.sh packages, signs and publishes them.

Only the Python standard library is used.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request

ARTIFACT_HOST = "https://bcartifacts-exdbf9fwegejdqak.b02.azurefd.net"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+$")
STATE_FILE = "versions.json"
# not part of the chart package or generated, so changes there do not need a release
DIGEST_EXCLUDES = ("README.md", "ci/")


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def http(url, method="GET"):
    request = urllib.request.Request(url, method=method, headers={"User-Agent": "bc-helm-charts"})
    return urllib.request.urlopen(request, timeout=60)


def business_central_lines(artifact_type, country, majors):
    """Return {"<major>.<minor>": "<latest full version>"} for the latest major versions."""
    url = f"{ARTIFACT_HOST}/{artifact_type}/indexes/{country}.json"
    with http(url) as response:
        index = json.load(response)
    versions = [entry["Version"] for entry in index if VERSION_RE.match(entry.get("Version", ""))]
    if not versions:
        raise SystemExit(f"No versions found in {url}")
    tracked = sorted({version_key(v)[0] for v in versions}, reverse=True)[:majors]
    lines = {}
    for version in versions:
        key = version_key(version)
        if key[0] not in tracked:
            continue
        line = f"{key[0]}.{key[1]}"
        # the index is not sorted by version, so do not rely on its order
        if line not in lines or key > version_key(lines[line]):
            lines[line] = version
    return lines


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
    result, count = re.subn(pattern, lambda _: replacement, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"Could not find {pattern!r} in {path}")
    return result


VERSION_LINE = r"^version:[^\r\n]*"
APP_VERSION_LINE = r"^appVersion:[^\r\n]*"
ARTIFACT_URL_LINE = r"^  artifactUrl:[^\r\n]*"
CHANGES_BLOCK = r"^  artifacthub\.io/changes: \|[^\S\r\n]*(?:\r?\n    [^\r\n]*)*"


def set_versions(chart_dir, chart_version, bc_version, artifact_url, changes=None):
    """Set the fields of the chart which are specific for a version."""
    chart_path = os.path.join(chart_dir, "Chart.yaml")
    values_path = os.path.join(chart_dir, "values.yaml")
    chart = read(chart_path)
    values = read(values_path)
    before = (chart, values)
    chart = substitute(VERSION_LINE, f"version: {chart_version}", chart, chart_path)
    chart = substitute(APP_VERSION_LINE, f"appVersion: {bc_version}", chart, chart_path)
    if changes:
        newline = "\r\n" if "\r\n" in chart else "\n"
        block = ["  artifacthub.io/changes: |"]
        for change in changes:
            block += ["    - kind: changed", f"      description: {change}"]
        chart = substitute(CHANGES_BLOCK, newline.join(block), chart, chart_path)
    values = substitute(ARTIFACT_URL_LINE, f"  artifactUrl: {artifact_url}", values, values_path)
    if (chart, values) != before:
        write(chart_path, chart)
        write(values_path, values)
        return True
    return False


def source_digest(chart_dir):
    """Digest of everything in the chart which is the same for all versions."""
    digest = hashlib.sha256()
    for root, dirs, files in os.walk(chart_dir):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(root, name)
            relative = os.path.relpath(path, chart_dir).replace(os.sep, "/")
            if any(relative == e or (e.endswith("/") and relative.startswith(e)) for e in DIGEST_EXCLUDES):
                continue
            with open(path, "rb") as file:
                content = file.read().replace(b"\r\n", b"\n")
            if relative == "Chart.yaml":
                content = re.sub(rb"(?m)^(version|appVersion):[^\n]*", rb"\1:", content)
            elif relative == "values.yaml":
                content = re.sub(rb"(?m)^  artifactUrl:[^\n]*", b"  artifactUrl:", content)
            digest.update(relative.encode() + b"\0" + content + b"\0")
    return digest.hexdigest()


def released_patches(helm_dir, chart_name):
    """Return {"<major>.<minor>": highest released patch} from the packages in the Helm repository."""
    patches = {}
    pattern = re.compile(rf"^{re.escape(chart_name)}-(\d+\.\d+)\.(\d+)\.tgz$")
    if os.path.isdir(helm_dir):
        for name in os.listdir(helm_dir):
            match = pattern.match(name)
            if match:
                patches[match.group(1)] = max(patches.get(match.group(1), -1), int(match.group(2)))
    return patches


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chart", default="charts/business-central", help="path of the chart")
    parser.add_argument("--pages-dir", required=True, help="checkout of the gh-pages branch")
    parser.add_argument("--stage-dir", required=True, help="directory to write the charts to release to")
    parser.add_argument("--type", default="onprem", choices=["onprem", "sandbox"], help="artifact type to track")
    parser.add_argument("--country", default="w1", help="localization of the default artifacts")
    parser.add_argument("--majors", type=int, default=3, help="number of Business Central major versions to maintain")
    parser.add_argument("--update-source", action="store_true", help="set the chart in --chart to the latest version")
    args = parser.parse_args()

    chart_name = os.path.basename(os.path.normpath(args.chart))
    helm_dir = os.path.join(args.pages_dir, "helm")
    state_path = os.path.join(helm_dir, STATE_FILE)
    state = json.loads(read(state_path)) if os.path.isfile(state_path) else {}
    patches = released_patches(helm_dir, chart_name)
    digest = source_digest(args.chart)
    lines = business_central_lines(args.type, args.country, args.majors)
    print(f"Chart source digest {digest}")
    print(f"Maintaining {len(lines)} Business Central versions: {', '.join(sorted(lines, key=version_key))}")

    os.makedirs(args.stage_dir, exist_ok=True)
    plan = []
    for line in sorted(lines, key=version_key):
        bc_version = lines[line]
        artifact_url = f"{ARTIFACT_HOST}/{args.type}/{bc_version}/{args.country}"
        previous = state.get(line)
        if previous and previous["bc"] == bc_version and previous["digest"] == digest:
            continue
        if not artifact_exists(artifact_url):
            # the index can be ahead of the artifacts, the next run tries again
            print(f"::warning::Artifacts for {bc_version} are not available yet at {artifact_url}")
            continue

        chart_version = f"{line}.{patches.get(line, -1) + 1}"
        changes = None  # a change of the chart, described by the change log on master
        if previous and previous["bc"] != bc_version:
            changes = [f"Default Business Central version updated from {previous['bc']} to {bc_version}"]
        elif not previous and line not in patches:
            changes = [f"Chart with the default values for Business Central {line} ({bc_version})"]

        target = os.path.join(args.stage_dir, "charts", chart_version, chart_name)
        shutil.copytree(args.chart, target)
        set_versions(target, chart_version, bc_version, artifact_url, changes)
        state[line] = {"chart": chart_version, "bc": bc_version, "digest": digest, "artifactUrl": artifact_url}
        plan.append(chart_version)
        print(f"Release {chart_name} {chart_version} for Business Central {bc_version}")

    # ascending, so that the newest version is released last
    write(os.path.join(args.stage_dir, "plan.txt"), "".join(f"{version}\n" for version in plan))
    write(os.path.join(args.stage_dir, STATE_FILE), json.dumps(state, indent=2, sort_keys=True) + "\n")
    if not plan:
        print("Nothing to release.")

    if args.update_source:
        # master always shows the newest released version
        released = [line for line in state if line in lines]
        if released:
            latest = state[max(released, key=version_key)]
            if set_versions(args.chart, latest["chart"], latest["bc"], latest["artifactUrl"]):
                print(f"Updated {args.chart} to {latest['chart']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
