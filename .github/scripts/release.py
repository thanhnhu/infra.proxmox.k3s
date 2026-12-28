"""Choose which images run in dev or prod, by writing their commit SHA into helm/values.

    release.py dev  <app|all>             the newest images of the version in $VERSION, e.g. 2.0.0
    release.py prod <app|all>             the same, for prod
    release.py prod <app|all> <folder>    the images named in <folder>/<app>.yaml, which is what dev runs

The app repositories push every build twice, as the branch and as the commit SHA. Both tags are on
the same package version, which is how the SHA is found. That needs GH_TOKEN with read:packages.
"""
import json
import os
import pathlib
import re
import sys
import urllib.request

VALUES = pathlib.Path(__file__).resolve().parents[2] / "helm/values"
IMAGE = re.compile(r'(repository: ghcr\.io/([\w-]+)/([\w.-]+)\n\s*tag: ")([^"]*)(")')
SHA = re.compile(r"[0-9a-f]{40}")


def newest(owner, package):
    branch = os.environ["VERSION"].replace("/", "-")
    request = urllib.request.Request(
        f"https://api.github.com/users/{owner}/packages/container/{package}/versions?per_page=100",
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        versions = json.load(response)
    for version in versions:
        tags = version["metadata"]["container"]["tags"]
        if branch in tags:
            for tag in tags:
                if SHA.fullmatch(tag):
                    return tag
    sys.exit(f"{package}: no image built from the branch {branch}, so there is nothing to release")


def tested(file):
    """Return a function that finds the tag an image has in dev."""
    tags = {m[3]: m[4] for m in IMAGE.finditer(file.read_text(encoding="utf-8"))}

    def find(_, package):
        if not SHA.fullmatch(tags[package]):
            sys.exit(f"{package}: release to dev first, then test it there")
        return tags[package]

    return find


def main(target, app, dev_values=None):
    folder = {"dev": VALUES / "dev", "prod": VALUES}[target]
    changes = {}
    for name in sorted(p.stem for p in VALUES.glob("*.yaml")) if app == "all" else [app]:
        path = folder / f"{name}.yaml"
        find = tested(pathlib.Path(dev_values) / path.name) if dev_values else newest
        old = path.read_text(encoding="utf-8")
        new = IMAGE.sub(lambda m: m[1] + find(m[2], m[3]) + m[5], old)
        if new != old:
            changes[path] = new
    # Only now, so that a problem with one app changes nothing
    for path, text in changes.items():
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"{path.relative_to(VALUES).as_posix()}: updated")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
