# Operations

English | [Tiếng Việt](operations.vi.md) | [All pages](../README.md)

- [Release an app](#release-an-app)
- [Roll an app back](#roll-an-app-back)
- [Release every build to dev](#release-every-build-to-dev)
- [Upgrade everything](#upgrade-everything)
- [Addresses and logins](#addresses-and-logins)
- [Look into K3s](#look-into-k3s)
- [Check the tunnel](#check-the-tunnel)
- [Start a new version](#start-a-new-version)
- [Logs and the SSD](#logs-and-the-ssd)
- [Rebuild a machine](#rebuild-a-machine)

## Release an app

1. Push to the version branch of the app's repository, e.g. `2.0.0`, and wait until its images are built.
2. Actions → [Release](../.github/workflows/release.yml) → Run workflow → `dev`. ArgoCD deploys the newest images to dev
   within about 3 minutes.
3. Test the app in dev.
4. Run it again with `prod`. Prod gets exactly the images that dev runs.

As long as dev is not built, choose `prod` right away. It then takes the newest images.

## Start a new version

1. Create the branch, e.g. `3.0.0`, in all three repositories. Its images are built, but prod does not change.
2. To try it in dev: Release with `dev` and *version* `3.0.0`.
3. When it is ready, change `PROD_VERSION` and the default branch of this repository to `3.0.0`. Release to `prod`, then
   run Infrastructure CD on that branch.

## Roll an app back

`git revert` the commit that the workflow made, and push.

## Release every build to dev

To deploy every build to dev automatically, add this as the last step of the app's `ci-cd.yml`. `INFRA_TOKEN` is a new
fine-grained token for this repository only, with *Actions: Read and write*:
```yaml
      - name: Release to dev
        run: gh workflow run release.yml --repo thanhnhu/infra.proxmox.k3s -f to=dev
        env:
          GH_TOKEN: ${{ secrets.INFRA_TOKEN }}
```

## Upgrade everything

```bash
python scripts/upgrade.py --deploy
```

It writes the newest versions into the repository, commits and pushes. The push starts the deployment, which upgrades the
servers.

- **With dev:** run it on the branch `dev`, check dev, then merge `dev` into the version branch.
- **Without dev:** run it on the version branch. To see the changes first, run it without `--deploy` and check `git diff`.

| Upgraded | How |
|---|---|
| K3s | One minor version at a time, because Kubernetes does not support skipping one |
| ArgoCD, cloudflared, Helm, Prometheus | Exact version from [versions.yml](../ansible/group_vars/all/versions.yml) |
| PostgreSQL 17, SQL Server 2022 | Newest patch. All databases are backed up first, and a failed backup stops the upgrade |
| Docker, Grafana, Alertmanager, node_exporter, restic, Debian packages | `apt`, once per upgrade on each machine |
| Terraform and its providers, Ansible, GitHub Actions | Exact versions |

Good to know:
- **Pick a quiet moment.** The sites fail for some requests while K3s and the databases restart. In a test that went
  through three K3s versions, failures were spread over about 30 seconds.
- **New major versions are listed, not installed.** They can break things. Read their release notes, then add `--major`.
- **`git revert` does not undo all of it.** K3s, the databases and the `apt` packages stay on the new version.
- Until the first run, K3s, Helm, the databases and the `apt` packages stay as they are on the servers.
- The computer needs Python 3.9 or newer, Git and Terraform.

Not covered:
- The Proxmox host itself: use its own web page, because it may need a restart.
- PostgreSQL 18 and SQL Server 2025: the data has to be converted by hand.
- Libraries inside the apps: they belong to the app repositories.

## Addresses and logins

From the internet, the admin sites need [Cloudflare Access](setup.md#open-the-admin-sites). At home, use these addresses:

| | Address | Login |
|---|---|---|
| Proxmox | https://192.168.2.100:8006 | `root` |
| ArgoCD | http://argocd.vfriends.info, after adding `192.168.2.120 argocd.vfriends.info` to the hosts file of your computer | `admin`, password below |
| Grafana | http://192.168.2.200:4080 | `admin`, password `GRAFANA_ADMIN_PASSWORD` (`admin` if it is not set) |
| Prometheus | http://192.168.2.200:9090 | None |
| The machines | SSH to the addresses on the [architecture page](architecture.md#machines) | `LXC_USER`, with the SSH key or `LXC_PASSWORD` |

The first ArgoCD password, on `k3s-master`:
```bash
sudo k3s kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
```

## Look into K3s

On `k3s-master`, `sudo k3s kubectl` works right away. To use `kubectl` on `github-runner`, as the user `runner`:
```bash
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
echo "export KUBECONFIG=~/.kube/k3s.yaml" >> ~/.bashrc   # Ansible writes this file
source ~/.bashrc

kubectl get pods -A
kubectl get ingress -A
```

## Check the tunnel

On `github-runner`, as root. A second connector runs in K3s.
```bash
systemctl status cloudflared
journalctl -u cloudflared -n 50
cat /etc/cloudflared/config.yml
```

## Logs and the SSD

System logs are the biggest part of what is written to the SSD, so they stay in memory:

| Machine | Where the logs are | Lost when |
|---|---|---|
| The machines of this repository | Only in memory, at most 50 MB each | The machine restarts |
| The Proxmox host | In memory, written to the SSD every day at 23:55 by [log2ram](https://github.com/azlux/log2ram) | The power fails: everything since 23:55 |

Databases, backups and the data of Prometheus still go to the SSD right away. `log2ram` is installed by hand, with
`SIZE=256M` in `/etc/log2ram.conf`. To write the logs now, for example before you switch off the power:
`systemctl reload log2ram`

## Rebuild a machine

For a container that is broken beyond repair, here `k3s-master`. Everything on it is lost. K3s comes back from this
repository.

**`database` is different:** its nightly backups are on the machine itself. Unless you have
[off-site copies](backup.md#off-site-copies), copy `/var/backups/infra` to another machine first.
[Restore](backup.md#restore) it afterwards.

1. On the Proxmox host:
   ```bash
   pct stop 120 && pct destroy 120
   ```
2. On `github-runner`, make Terraform forget the container. The names of the modules are in
   [main.tf](../terraform/environments/prod/main.tf):
   ```bash
   terraform state rm -state=/opt/terraform/state/prod/terraform.tfstate module.k3s_master
   ```
   If Terraform is not installed there:
   ```bash
   curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
   echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com trixie main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
   sudo apt update && sudo apt install -y terraform
   ```
3. Actions → Infrastructure CD → Run workflow, on the version branch.
