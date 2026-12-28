# What changed and why

English | [Tiếng Việt](changes.vi.md) | [All pages](../README.md)

- [Security](#security)
- [Reliability](#reliability)
- [Maintenance](#maintenance)
- [Removed files](#removed-files)

## Security

| Change | Why |
|---|---|
| Admin sites (Proxmox, ArgoCD, Grafana...) answer 403 from the internet until Cloudflare Access is set up | Anyone could open their login pages |
| Only K3s, the runner and `DB_ADMIN_CIDRS` reach the database ports | The whole network could |
| Secrets go to Ansible as environment variables | On a command line, `$`, quotes and spaces broke them |
| Optional: SSH keys, a separate PostgreSQL user, a read-only deploy key for ArgoCD | One leaked password no longer opens everything |
| The apps get no Kubernetes token and cannot gain more rights | They do not need either, and it slows down someone who breaks into an app |
| local.friends: the JWT key and the administrator password come from GitHub Secrets | They were in its code. Whoever could read it could log in as anybody |
| Optional: local.friends gets its own SQL Server user | It used `sa`, which owns the whole server |
| `notification` of local.friends only gets the mail and RabbitMQ secrets | It does not need the database or the JWT key |
| GitHub Actions are pinned to a commit | A tag can be moved to other code, and the runner holds every secret |

## Reliability

| Change | Why |
|---|---|
| Nightly backups, tested every Sunday, with optional encrypted copies elsewhere | There were none. A broken disk would have lost all data |
| Mail alerts for a machine or service that is down, a full disk or memory, and old backups | Problems were only found by looking |
| Second tunnel connector in K3s | The sites went offline together with the runner |
| A new version must answer before the old one stops | A broken release replaced the working one, and releases dropped requests |
| Dev with its own server and databases, ready to be built. Prod then only gets what ran in dev | New versions of the apps, K3s and the databases went straight to real users |
| Images are pinned to a commit by [release.yml](../.github/workflows/release.yml) | With `latest`, nobody knew what was running and there was no way back |

## Maintenance

| Change | Why |
|---|---|
| All versions in one file, and one command to upgrade them | They were spread over many files or not fixed at all, so two runs could install different things |
| One shared Helm chart, [web-app](../helm/charts/web-app) | Two nearly identical copies had to be fixed twice |
| [infra-ci.yml](../.github/workflows/infra-ci.yml) checks Terraform, Helm and Ansible | Mistakes only showed up during the deployment |
| Changes in `helm/` no longer start a full deployment | ArgoCD picks them up by itself |
| `web-app` can run more services of one app, and RabbitMQ | local.friends 2.0.0 is split into `backend`, `identity` and `notification` |
| An app can have its own chart, and a K3s worker can be switched on | A new kind of app, or more apps than one machine can run, did not fit |
| Prod and dev share the same Terraform modules, Ansible roles and Helm chart | Two copies drift apart, and a test in dev then says little about prod |
| The README was split into pages, and the setup guide corrected | It was too long. The guide lacked the tunnel, and listed steps that Ansible and Terraform already do |

## Removed files

| File | Why |
|---|---|
| `helm/charts/app-giveandtake/`, `helm/charts/app-localfriends/` | Replaced by the shared chart [web-app](../helm/charts/web-app). What differs per app is in [helm/values](../helm/values) |
| `app-giveandtake.yml.j2`, `app-localfriends.yml.j2` of ArgoCD | One template, [app.yml.j2](../ansible/roles/argocd/templates/app.yml.j2), makes both |
| `infra-prod-cd.yml`, `infra-dev-cd.yml` | Merged into [infra-cd.yml](../.github/workflows/infra-cd.yml), which picks prod or dev by branch |
| `infra-prod-ci.yml`, `infra-dev-ci.yml` | Merged into [infra-ci.yml](../.github/workflows/infra-ci.yml) |
| `ansible/group_vars/all.yml` | Moved to [all/main.yml](../ansible/group_vars/all/main.yml), next to the versions file |
| `ansible/roles/k3s_deploy/` | It was already switched off. ArgoCD deploys the apps |
| `semaphore/` | Nothing used it. The [semaphore role](../ansible/roles/semaphore) installs Semaphore |
| `ansible/roles/rancher/`, and its container in Terraform | It was switched off. ArgoCD and `kubectl` are enough for this size |
| `helm/releases/rancher.yml`, `helm/values/dev.yml`, `helm/values/prod.yml`, `terraform.tfvars` of dev | Empty, or nothing used them |
