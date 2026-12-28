# Architecture

English | [Tiếng Việt](architecture.vi.md) | [All pages](../README.md)

## Machines

All of them run on one Proxmox host, 192.168.2.100.

| Machine | Address | Size | Runs |
|---|---|---|---|
| `github-runner` | 192.168.2.200 | 2 cores, 2 GB, 20 GB | GitHub runner, Cloudflare Tunnel, Prometheus, Alertmanager, Grafana |
| `database` | 192.168.2.110 | 2 cores, 3 GB, 32 GB | PostgreSQL and SQL Server, in Docker |
| `k3s-master` | 192.168.2.120 | 4 cores, 4 GB, 30 GB | K3s with Traefik, ArgoCD, the apps, a second tunnel connector |
| `k3s-worker`, off | 192.168.2.121 | 2 cores, 2 GB, 15 GB | More apps. [Turn it on](extend.md#add-a-server) |
| `database-dev`, not built | 192.168.2.210 | 2 cores, 3 GB, 30 GB | The databases of dev |
| `k3s-dev`, not built | 192.168.2.220 | 2 cores, 3 GB, 30 GB | K3s, ArgoCD and the apps of dev |

`k3s-dev` is a virtual machine, the others are LXC containers. `github-runner` was created by hand, the others by
Terraform.

## How a visitor reaches an app

```mermaid
flowchart LR
  V["Visitor"] --> CF["Cloudflare"]
  CF --> T1["Tunnel connector<br>github-runner"]
  CF --> T2["Tunnel connector<br>K3s"]
  T1 --> TR["Traefik<br>K3s"]
  T2 --> TR
  TR --> FE["Frontend"]
  TR --> BE["Backend"]
  BE --> DB[(database)]
```

Inside K3s, local.friends has more services than GiveAndTake:

```mermaid
flowchart LR
  TR["Traefik"] -->|/| FE["frontend"]
  TR -->|/api| BE["backend"]
  TR -->|/api/v1/account| ID["identity<br>accounts, sign-in"]
  BE --> MQ["rabbitmq"]
  ID --> MQ
  MQ --> NO["notification<br>emails"]
  BE --> DB[(SQL Server)]
  ID --> DB
```

- `backend` and `identity` share one database and one JWT key. Only `backend` changes the tables, when it starts.
- `rabbitmq` only carries requests to send an email, and keeps nothing on disk. When it is down, the site keeps working and
  the emails of that time are lost.

- The router needs no open port. The connectors call Cloudflare, not the other way round.
- There are two connectors, so the sites stay online when `github-runner` is down.
- The admin sites use the same tunnel, but the connector rejects every request that did not pass
  [Cloudflare Access](setup.md#open-the-admin-sites).
- The database ports only accept the K3s machines, `database` itself and `DB_ADMIN_CIDRS`.

## How a change is deployed

```mermaid
flowchart LR
  subgraph infra["Infrastructure"]
    P["Push to the branch<br>in PROD_VERSION"] --> CD["infra-cd.yml<br>github-runner"]
    CD --> TF["Terraform"] --> PVE["Proxmox:<br>the machines"]
    CD --> AN["Ansible"] --> SW["Software on<br>the machines"]
  end
  subgraph apps["Apps"]
    A["Push to a version<br>branch of an app"] --> I["Image on ghcr.io"]
    I --> R["release.yml"] --> H["Version in<br>helm/values"] --> AR["ArgoCD"] --> K["K3s"]
  end
```

- **Infrastructure:** first Terraform creates or changes the machines, then Ansible installs and configures the software.
- **Apps:** Release writes the exact image version into this repository. ArgoCD notices that within about 3 minutes.
- **Secrets** are in GitHub Secrets. Ansible passes them on to K3s and the databases.
- **Versions:** each version is a branch with the same name in all three repositories. `PROD_VERSION` says which one runs
  in prod. Preparing the next version in its own branch does not touch prod.
- **Dev** works the same way, from the branch `dev`. See [Dev](dev.md).

## Monitoring and backups

- Prometheus watches every machine of prod, and the Proxmox host. Alertmanager sends a mail when a machine or service is
  down, a disk or the memory is almost full, or a backup is too old.
- `database` and `github-runner` back up every night. See [Backup and restore](backup.md).

## Known limits

- One Proxmox host: when it is down, everything is down.
- The prod containers are privileged. Someone who breaks into one is close to the whole host.
  [Plan to change that](migration.md)
- Dev and prod share the Proxmox host and the GitHub runner.

## Folders

| Folder | What is in it |
|---|---|
| [terraform](../terraform) | The machines: `environments/prod`, `environments/dev`, and the modules both use |
| [ansible](../ansible) | What is installed on the machines. Versions: [versions.yml](../ansible/group_vars/all/versions.yml) |
| [helm](../helm) | How the apps run in K3s. ArgoCD reads this folder |
| [.github/workflows](../.github/workflows) | `infra-cd` deploys, `infra-ci` checks pull requests, `release` releases the apps |
| [scripts](../scripts) | `upgrade.py`, which [upgrades everything](operations.md#upgrade-everything) |
| [docs](.) | These pages |
