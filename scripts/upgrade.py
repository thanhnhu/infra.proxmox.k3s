"""Upgrade everything this repository installs, with one command.

    python scripts/upgrade.py             write the newest versions into the repository
    python scripts/upgrade.py --major     also new major versions, which can break things: read their release notes
    python scripts/upgrade.py --deploy    the same, then commit and push the current branch, dev or a version
                                          such as 2.0.0, which starts the deployment there

Needs Python 3.9+, Git, and Terraform for the provider lock file. Nothing is written if a source does not answer.
"""
import argparse
import concurrent.futures
import datetime
import gzip
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSIONS = "ansible/group_vars/all/versions.yml"
CHART = "helm/charts/web-app/values.yaml"
WORKFLOWS = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / ".github/workflows").glob("*.yml"))
TERRAFORM = "terraform/environments/prod"
TERRAFORM_DEV = "terraform/environments/dev"  # Has copies of provider.tf and the lock file


def get(url, **headers):
    if "api.github.com" in url and os.environ.get("GH_TOKEN"):  # Only needed after 60 requests in one hour
        headers["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    request = urllib.request.Request(url, headers={"User-Agent": "version-check", "Accept-Encoding": "gzip", **headers})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read()
    return (gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data).decode()


# Where the available versions come from. Each returns every stable version.
def github(repository):
    releases = json.loads(get(f"https://api.github.com/repos/{repository}/releases?per_page=100"))
    return [r["tag_name"].removeprefix("v") for r in releases if not r["prerelease"] and not r["draft"]]


def pypi(package):
    files = json.loads(get(f"https://pypi.org/pypi/{package}/json"))["releases"]
    return [version for version, uploads in files.items() if uploads and not uploads[0]["yanked"]]


def provider(name):
    versions = json.loads(get(f"https://registry.terraform.io/v1/providers/{name}/versions"))["versions"]
    return [v["version"] for v in versions]


def argocd_chart():
    chart = re.search(r"^  argo-cd:\n(.*?)(?=^  \S+:\n)", get("https://argoproj.github.io/argo-helm/index.yaml"), re.M | re.S)
    return re.findall(r"^    version: (\S+)", chart[1], re.M)


def k3s():
    channels = json.loads(get("https://update.k3s.io/v1-release/channels"))["data"]
    return [next(c["latest"] for c in channels if c["name"] == "stable")]


def postgres():
    tags = json.loads(get("https://hub.docker.com/v2/repositories/library/postgres/tags?name=17.&page_size=100"))
    return [t["name"] for t in tags["results"] if re.fullmatch(r"17\.\d+", t["name"])]


def rabbitmq():
    tags = json.loads(get("https://hub.docker.com/v2/repositories/library/rabbitmq/tags?name=-alpine&page_size=100"))
    return [m[1] for t in tags["results"] if (m := re.fullmatch(r"(\d+\.\d+\.\d+)-alpine", t["name"]))]


def mssql():
    tags = json.loads(get("https://mcr.microsoft.com/v2/mssql/server/tags/list"))["tags"]
    return [t for t in tags if re.fullmatch(r"2022-CU\d+(-GDR\d+)?-ubuntu-22\.04", t)]


def key(version):
    return [int(n) for n in re.findall(r"\d+", version)]


def is_stable(version):
    return re.fullmatch(r"v?\d+(\.\d+)*(\+k3s\d+)?|2022-CU.*", version) is not None


def line(version):
    """Versions on the same line are safe to upgrade. Before 1.0, every 0.x may break."""
    numbers = key(version)
    return numbers[:2] if numbers[0] == 0 else numbers[:1]


def plan(name, current, available, major, dated=False):
    """Return (version to use, newer major version that was left out)."""
    available = sorted(filter(is_stable, available), key=key)
    if not available:
        sys.exit(f"{name}: no version found, nothing was changed")
    safe = available if dated or major else [v for v in available if line(v) == line(current)]
    best = max([current, *safe], key=key)
    return best, available[-1] if key(available[-1]) > key(best) else None


def run(*command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def lock_providers(files):
    """Let Terraform write the checksums, in a copy so that no .terraform folder is left behind."""
    if not shutil.which("terraform"):
        sys.exit("Terraform is not installed, and new provider versions need it. Nothing was changed.")
    with tempfile.TemporaryDirectory() as folder:
        copy = pathlib.Path(folder) / "terraform"
        shutil.copytree(ROOT / "terraform", copy, ignore=shutil.ignore_patterns(".terraform"))
        work = copy.parent / TERRAFORM
        (work / "provider.tf").write_text(files[f"{TERRAFORM}/provider.tf"], encoding="utf-8", newline="")
        run("terraform", "init", "-backend=false", "-input=false", "-upgrade", cwd=work)
        run("terraform", "providers", "lock", "-platform=linux_amd64", "-platform=windows_amd64", cwd=work)
        run("terraform", "validate", cwd=work)
        files[f"{TERRAFORM}/.terraform.lock.hcl"] = (work / ".terraform.lock.hcl").read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--major", action="store_true", help="also upgrade to new major versions")
    parser.add_argument("--deploy", action="store_true", help="commit and push dev or the version branch afterwards")
    options = parser.parse_args()

    if options.deploy:
        branch = run("git", "branch", "--show-current")
        if not re.fullmatch(r"dev|\d+\.\d+\.\d+", branch) or run("git", "status", "--porcelain"):
            sys.exit("--deploy needs the branch dev or a version such as 2.0.0, without uncommitted changes")
        run("git", "pull", "--ff-only", "--quiet")

    # newline="" keeps the line endings of the working copy
    files = {}
    for name in [VERSIONS, CHART, "ansible/requirements.txt", f"{TERRAFORM}/provider.tf", *WORKFLOWS]:
        with open(ROOT / name, encoding="utf-8", newline="") as file:
            files[name] = file.read()
    before = dict(files)

    # name: (files, pattern with the version as group 2, source, version assumed when empty, dated versions)
    setting = r'(^{}: ")([^"]*)'.format
    items = {
        "ArgoCD chart": ([VERSIONS], setting("argocd_chart_version"), argocd_chart, "", False),
        "cloudflared": ([VERSIONS], setting("cloudflare_tunnel_version"), lambda: github("cloudflare/cloudflared"), "", True),
        "Helm": ([VERSIONS], setting("helm_version"), lambda: github("helm/helm"), "3.0.0", False),
        "K3s": ([VERSIONS], setting("k3s_version"), k3s, "v1.0.0", False),
        "SQL Server 2022": ([VERSIONS], setting("mssql_tag"), mssql, "", False),
        "PostgreSQL 17": ([VERSIONS], setting("postgres_tag"), postgres, "", False),
        "Prometheus": ([VERSIONS], setting("prometheus_version"), lambda: github("prometheus/prometheus"), "", False),
        "RabbitMQ": ([CHART], r"(image: rabbitmq:)([\d.]+)", rabbitmq, "", False),
        "Semaphore": ([VERSIONS], setting("semaphore_version"), lambda: github("semaphoreui/semaphore"), "", False),
        "Ansible": (["ansible/requirements.txt"], r"(^ansible==)([\d.]+)", lambda: pypi("ansible"), "", False),
        "ansible-lint": (WORKFLOWS, r"(ansible-lint==)([\d.]+)", lambda: pypi("ansible-lint"), "", True),
        "Terraform": (WORKFLOWS, r"(terraform_version: )([\d.]+)", lambda: github("hashicorp/terraform"), "", False),
    }
    for name in re.findall(r'source\s*=\s*"([^"]+)"', files[f"{TERRAFORM}/provider.tf"]):
        items[f"Provider {name}"] = ([f"{TERRAFORM}/provider.tf"], rf'({re.escape(name)}"[^}}]*?version\s*=\s*"~> )([\d.]+)',
                                     lambda name=name: provider(name), "", False)
    actions = sorted(set(re.findall(r"uses: ([\w-]+/[\w-]+)@", "".join(files[w] for w in WORKFLOWS))))
    for name in actions:
        items[f"Action {name}"] = (WORKFLOWS, rf"(uses: {name}@\w+ # v)([\d.]+)", lambda name=name: github(name), "", False)

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        available = {name: pool.submit(item[2]) for name, item in items.items()}

    skipped = []
    for name, (places, pattern, _, empty, dated) in items.items():
        current = next(m[2] for f in places if (m := re.search(pattern, files[f], re.M)))
        # The lock file knows the exact provider version, provider.tf only the range
        if name.startswith("Provider"):
            lock = (ROOT / TERRAFORM / ".terraform.lock.hcl").read_text(encoding="utf-8")
            current = re.search(rf'{re.escape(name.split()[1])}" {{\s*version\s*=\s*"([^"]+)', lock)[1]
        if current == "2022-latest":
            current = ""
            empty = "2022-CU0-ubuntu-22.04"
        version, newer = plan(name, current or empty, available[name].result(), options.major, dated)
        if newer:
            skipped.append(f"{name}: {newer} (now {version})")
        if version == current:
            continue
        print(f"{name}: {current or 'not set'} -> {version}")
        written = version
        if name.startswith("Provider"):
            numbers = version.split(".")
            written = f"{numbers[0]}.{numbers[1]}.0" if numbers[0] == "0" else f"{numbers[0]}.{numbers[1]}"
            files["lock"] = "needed"
        for place in places:
            files[place] = re.sub(pattern, lambda m: m[1] + written, files[place], flags=re.M)
        if name.startswith("Action"):
            action = name.split()[1]
            commit = get(f"https://api.github.com/repos/{action}/commits/v{version}", Accept="application/vnd.github.sha")
            for place in places:
                files[place] = re.sub(rf"(uses: {action}@)\w+", lambda m: m[1] + commit, files[place])
        if name == "Prometheus":
            sums = get(f"https://github.com/prometheus/prometheus/releases/download/v{version}/sha256sums.txt")
            checksum = re.search(rf"^(\w{{64}})  prometheus-{re.escape(version)}\.linux-amd64\.tar\.gz$", sums, re.M)[1]
            files[VERSIONS] = re.sub(setting("prometheus_checksum"), lambda m: f"{m[1]}sha256:{checksum}", files[VERSIONS], flags=re.M)

    files[VERSIONS] = re.sub(setting("system_packages_date"), lambda m: m[1] + datetime.date.today().isoformat(), files[VERSIONS], flags=re.M)
    if files.pop("lock", None):
        lock_providers(files)

    for name in ("provider.tf", ".terraform.lock.hcl"):
        if f"{TERRAFORM}/{name}" in files:
            files[f"{TERRAFORM_DEV}/{name}"] = files[f"{TERRAFORM}/{name}"]
            with open(ROOT / TERRAFORM_DEV / name, encoding="utf-8", newline="") as file:
                before[f"{TERRAFORM_DEV}/{name}"] = file.read()

    changed = [name for name, text in files.items() if text != before.get(name)]
    for name in changed:
        with open(ROOT / name, "w", encoding="utf-8", newline="") as file:
            file.write(files[name])

    if skipped:
        print("\nNew major versions, not installed. Read their release notes, then use --major:", *skipped, sep="\n  ")
    if not changed:
        print("\nEverything is up to date")
    elif options.deploy:
        run("git", "add", *changed)
        run("git", "commit", "--quiet", "--message", "deploy: upgrade everything")
        run("git", "push", "--quiet", "origin", branch)
        print("\nPushed. Follow the deployment in the Actions tab on GitHub.")
    else:
        print("\nWritten. Check with `git diff`, then commit and push dev or the version branch to deploy.")


if __name__ == "__main__":
    main()
