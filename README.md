# Proxmox + K3s infrastructure

English | [Tiếng Việt](README.vi.md)

<!-- Every page has a Vietnamese twin, *.vi.md. Change both. -->

Everything runs on Home Proxmox. Prod and dev have their own servers and databases, built from the same code.

| | Prod | Dev (prepared, [not built yet](docs/dev.md)) |
|---|---|---|
| Deployed by a push to | the version branch in `PROD_VERSION`, now `2.0.0` | `dev` |
| K3s | `k3s-master` 192.168.2.120 | `k3s-dev` 192.168.2.220 |
| Databases | `database` 192.168.2.110 | `database-dev` 192.168.2.210 |
| local.friends | vfriends.info | dev.vfriends.info |
| GiveAndTake | give.vfriends.info | dev-give.vfriends.info |
| ArgoCD | argocd.vfriends.info | argocd-dev.vfriends.info |

Both use `github-runner` 192.168.2.200, which also runs the Cloudflare Tunnel and the monitoring.

- [Deploy](#deploy)
  - [Update running servers](#update-running-servers)
  - [Step 1: Prepare the Proxmox host](#step-1-prepare-the-proxmox-host)
  - [Step 2: Create the GitHub runner](#step-2-create-the-github-runner)
  - [Step 3: Create the Cloudflare Tunnel](#step-3-create-the-cloudflare-tunnel)
  - [Step 4: Set the GitHub secrets](#step-4-set-the-github-secrets)
  - [Step 5: Deploy the infrastructure](#step-5-deploy-the-infrastructure)
  - [Step 6: Release the apps](#step-6-release-the-apps)
  - [Step 7: Check that it works](#step-7-check-that-it-works)
- [Recommended next steps](#recommended-next-steps)
- [Upgrade everything](#upgrade-everything)
- [Documentation](#documentation)

## Deploy

- **The servers already run:** do only [Update running servers](#update-running-servers).
- **New Proxmox host:** do steps 1 to 7 in this order.

### Update running servers

1. Add the secrets `CF_ACCESS_TEAM_NAME` and `CF_ACCESS_AUD` first ([how to](docs/setup.md#open-the-admin-sites)). Without
   them, the admin sites answer 403 from the internet. The apps and the home network are not affected.
2. If you open the databases from your own computer, add its address as the secret `DB_ADMIN_CIDRS`, for example
   `192.168.2.50`. All other computers are blocked.
3. Prepare local.friends 2.0.0:
   - Add the secret `LF_JWT_KEY`, best also `LF_ADMIN_PASSWORD` and `LF_CLOUDINARY_*` ([step 4](#step-4-set-the-github-secrets)).
     Without `LF_JWT_KEY`, the deployment stops before it touches the apps. All users have to log in again once.
   - Push its branch `2.0.0` and wait until its workflow has built the four images.
   - Do not release local.friends 2.0.0 without the infrastructure of this version, or the other way round. They belong
     together.
4. Pick a quiet moment, because the apps restart. Back up first, because this deployment does not do it by itself:
   ```bash
   # On the Proxmox host: the whole database container. Continue only if it ends with "Backup job finished successfully"
   vzdump 110 --mode snapshot --storage local --compress zstd

   # On github-runner: the Terraform state
   sudo cp -a /opt/terraform/state /opt/terraform/state-before-merge
   ```
   To get the `database` container back if needed, on the Proxmox host. Everything saved after the backup is lost:
   ```bash
   pct stop 110
   pct restore 110 /var/lib/vz/dump/vzdump-lxc-110-<date>.tar.zst --force --storage local-lvm
   pct start 110
   ```
5. Set `PROD_VERSION` to `2.0.0` and run the deployment, see [step 5](#step-5-deploy-the-infrastructure).
6. Do steps [6](#step-6-release-the-apps) and [7](#step-7-check-that-it-works).
7. Only after the first deployment of this version: replace the token in `GH_TOKEN` with a new one and delete the old one,
   because it is still in the history of ArgoCD. Once everything works, delete both backups of step 4, because they contain
   passwords.

### Step 1: Prepare the Proxmox host

Run as root on the Proxmox host:

```bash
printf 'overlay\nbr_netfilter\n' > /etc/modules-load.d/k3s.conf
modprobe -a overlay br_netfilter

cat <<EOF > /etc/sysctl.d/99-kubernetes-cri.conf
net.bridge.bridge-nf-call-iptables = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv4.ip_forward = 1
EOF
sysctl --system

# The image of every container
cd /var/lib/vz/template/cache
wget http://download.proxmox.com/images/system/debian-13-standard_13.1-2_amd64.tar.zst
```

### Step 2: Create the GitHub runner

1. On the Proxmox host, create the container and open a shell in it:
   ```bash
   pct create 200 local:vztmpl/debian-13-standard_13.1-2_amd64.tar.zst \
     --hostname github-runner \
     --cores 2 \
     --memory 2048 \
     --swap 0 \
     --rootfs local-lvm:20 \
     --net0 name=eth0,bridge=vmbr0,ip=192.168.2.200/24,gw=192.168.2.1,firewall=1 \
     --nameserver "8.8.8.8 1.1.1.1" \
     --unprivileged 0 \
     --features nesting=1,fuse=1 \
     --onboot 1 \
     --password '<strong password>'
   pct start 200
   pct enter 200
   ```
2. In the container:
   ```bash
   apt update
   apt install -y sudo git curl unzip ca-certificates python3-pip python3-venv

   adduser --disabled-password --gecos '' runner
   echo 'runner ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/runner

   # Terraform keeps its state here
   mkdir -p /opt/terraform/state
   chown -R runner:runner /opt/terraform
   ```
3. On GitHub: Settings → Actions → Runners → New self-hosted runner → Linux x64. Run the commands of that page as the user
   `runner` (`su - runner`), except the last one, `./run.sh`. Name of the runner: `github-runner`.
4. In the same folder, start it as a service:
   ```bash
   sudo ./svc.sh install
   sudo ./svc.sh start
   sudo ./svc.sh status
   ```

### Step 3: Create the Cloudflare Tunnel

`vfriends.info` must already use the DNS of Cloudflare. On any Debian machine, for example `github-runner`:
```bash
curl -fsSLO https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo apt install -y ./cloudflared-linux-amd64.deb

cloudflared tunnel login           # Opens a link. Choose vfriends.info
cloudflared tunnel create home     # Prints the tunnel id: secret CF_TUNNEL_ID
cloudflared tunnel route dns home vfriends.info
cloudflared tunnel route dns home '*.vfriends.info'

base64 -w 0 ~/.cloudflared/<tunnel id>.json   # Secret CF_TUNNEL_JSON
```

### Step 4: Set the GitHub secrets

Settings → Secrets and variables → Actions → New repository secret. All of these are needed:

| Secret | Value |
|---|---|
| `PM_API_URL` | `https://192.168.2.100:8006` |
| `PM_HOST` | `192.168.2.100` |
| `PM_USER` | `root@pam`. It is also used to log in to the Proxmox host over SSH |
| `PM_PASSWORD` | Password of `root` on the Proxmox host |
| `PM_NODE_NAME` | `pve` |
| `LXC_USER` | `admin`. This user is created on every machine |
| `LXC_PASSWORD` | A new password for it. Only letters, digits, `-` and `_` |
| `GH_TOKEN` | Classic GitHub token with `read:packages` and `repo` |
| `CF_TUNNEL_ID`, `CF_TUNNEL_JSON` | From [step 3](#step-3-create-the-cloudflare-tunnel) |
| `MSSQL_SA_PASS` | A new password for SQL Server: at least 8 characters, with upper case, lower case and digits, without `;` |
| `LF_DB_CONNECTIONSTRINGS` | `Data Source=192.168.2.110;Initial Catalog=amiSvietApi;User ID=sa;Password=<MSSQL_SA_PASS>;MultipleActiveResultSets=true;TrustServerCertificate=True;` |
| `GT_DB_HOST` | `192.168.2.110` |
| `GT_DB_NAME`, `GT_DB_USER`, `GT_DB_PASS` | Name, administrator and password of the PostgreSQL database. It is created with these |
| `LF_FB_APP_ID`, `LF_FB_APP_SECRET`, `LF_GOOGLE_CLIENT_ID`, `LF_GOOGLE_CLIENT_SECRET`, `LF_GOOGLE_MAPS_API_KEY` | From the Facebook and Google consoles |
| `LF_JWT_KEY` | A new key that signs the logins of local.friends: `openssl rand -hex 32` |
| `LF_ADMIN_PASSWORD` | A new password for the administrator of local.friends. It also replaces the old password that was in the code |
| `LF_CLOUDINARY_CLOUD_NAME`, `LF_CLOUDINARY_API_KEY`, `LF_CLOUDINARY_API_SECRET` | From the Cloudinary dashboard. local.friends keeps its profile pictures there |
| `LF_EMAIL_USERNAME`, `LF_EMAIL_PASSWORD` | Gmail address and 16-character app password, without spaces. Also used for the alerts |
| `GT_EMAIL_USERNAME`, `GT_EMAIL_PASSWORD` | The same for GiveAndTake |
| `GT_CLOUDINARY_CLOUD_NAME`, `GT_CLOUDINARY_API_KEY`, `GT_CLOUDINARY_API_SECRET` | From the Cloudinary dashboard. GiveAndTake keeps its images there |

Optional secrets, for more safety and for the mobile app: [Finish the setup](docs/setup.md#recommended-secrets).

### Step 5: Deploy the infrastructure

Every version has its own branch, here and in the app repositories: `1.0.0`, `2.0.0`. Nothing is merged into `master` to
deploy. In this repository on GitHub:

1. Settings → Secrets and variables → Actions → Variables → `PROD_VERSION` = `2.0.0`. Prod only takes this branch.
2. Settings → General → Default branch → `2.0.0`. GitHub only shows the *Release* button for workflows on the default
   branch.
3. Actions → Infrastructure CD → Run workflow → branch `2.0.0`.

This creates the machines, installs everything and starts the apps. It can be run again at any time. Later, every push to
that branch that changes Terraform or Ansible starts it by itself.

### Step 6: Release the apps

The images must exist first: the `ci-cd` workflow of [local.friends](https://github.com/thanhnhu/local.friends) and of
[GiveAndTake](https://github.com/thanhnhu/GiveAndTake) builds them.

Actions → [Release](.github/workflows/release.yml) → Run workflow → `prod`. ArgoCD deploys them within about 3 minutes.

To roll back, `git revert` the commit that the workflow made, and push.

### Step 7: Check that it works

1. Open https://vfriends.info and https://give.vfriends.info.
2. If one does not answer, look into K3s with `LXC_USER` and `LXC_PASSWORD`:
   ```bash
   ssh admin@192.168.2.120
   sudo k3s kubectl get applications -n argocd   # Should be Synced and Healthy
   sudo k3s kubectl get pods -A                  # Should be Running or Completed
   ```

The apps are now online. Go on with the [recommended next steps](#recommended-next-steps).

## Recommended next steps

The apps run without these, but each one lowers a real risk. Best in this order:

1. **Watch the sites from outside.** The alerts of this repository come from inside the house. They stay silent when the
   internet connection or the power fails, and they do not notice a broken app. In Uptime Kuma on the Oracle server, add a
   mail or chat notification and these monitors of type HTTP(s):

   | Address | Shows that this works |
   |---|---|
   | `https://vfriends.info` | local.friends, frontend |
   | `https://vfriends.info/api/home` | local.friends, backend |
   | `https://vfriends.info/api/v1/account/health` | local.friends, sign-in and its database |
   | `https://give.vfriends.info` | GiveAndTake, frontend |
   | `https://give.vfriends.info/api/cities/` | GiveAndTake, backend and database |

2. **Keep a copy of the backups elsewhere.** Until then, a broken disk takes the data and the backups with it. Only the
   `BACKUP_*` secrets are missing: [How to](docs/backup.md#off-site-copies).
3. **Keep every secret in a password manager.** GitHub never shows a secret again. Without `BACKUP_ENCRYPTION_PASSWORD`,
   nobody can read the backups that are kept elsewhere.
4. **Open the admin sites and set up Grafana:** [Finish the setup](docs/setup.md).
5. **Give each app its own database user.** Until then, local.friends logs in as `sa` and GiveAndTake as the
   administrator, so whoever breaks into an app owns the whole database server. Only the secrets `LF_APP_DB_PASS` and
   `GT_APP_DB_PASS` are missing: [How to](docs/setup.md#recommended-secrets).
6. **Upgrade every month.** Security fixes are not installed by themselves. Set a reminder to run the
   [upgrade command](#upgrade-everything) and to update the Proxmox host on its web page.
7. **Write down when `GH_TOKEN` expires.** After that date, new releases fail and K3s cannot download images, without any
   alert. Set a reminder to replace it in time, then run Infrastructure CD again.
8. **Get rid of the privileged containers.** Today, whoever breaks into one container nearly owns the whole Proxmox host.
   This is the biggest job, and it needs the off-site backups first: [The plan](docs/migration.md).

## Upgrade everything

```bash
python scripts/upgrade.py --deploy
```

Run it on the branch in `PROD_VERSION`. It writes the newest versions into the repository and pushes, which starts the deployment.
[Read this first](docs/operations.md#upgrade-everything)

## Documentation

| Page | Read it to |
|---|---|
| [Architecture](docs/architecture.md) | See how the machines, the network and the deployment fit together |
| [Operations](docs/operations.md) | Release, roll back, upgrade, log in, rebuild a machine |
| [Dev](docs/dev.md) | Build the dev environment and work with it |
| [Extend](docs/extend.md) | Add an app or a server, turn on Semaphore |
| [Finish the setup](docs/setup.md) | Open the admin sites, add off-site backups, set up Grafana |
| [Backup and restore](docs/backup.md) | Get data back |
| [Migration](docs/migration.md) | Move away from privileged containers |
| [Changes](docs/changes.md) | See what was changed, which files were removed, and why |
| [Testing](docs/testing.md) | Try changes without the real servers |
| [Status](docs/status.vi.md) (Vietnamese) | See what is done, open and untested |
