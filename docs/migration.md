# Moving away from privileged containers

Today every LXC runs as `unprivileged = false` and `unconfined = true`: root inside the container is root on the Proxmox
host, without AppArmor. Someone who breaks into one app pod is a few steps away from the whole host, including the
backups and the Terraform state.

| Machine | Target | Why |
|---|---|---|
| `k3s-master` | VM | K3s needs kernel access that an unprivileged LXC does not give. A VM has its own kernel. |
| `database` | Unprivileged LXC | Docker runs there with `nesting` and `keyctl`, which the module already enables. |

Neither can be switched in place. Terraform would have to rebuild the container, and `prevent_destroy` stops it from
doing so. Both plans therefore build a new machine next to the old one, move over, and delete the old one last.

These steps have not been run on the real server yet. Do them one at a time, starting with K3s, which holds no data.

## Before you start

1. Off-site backups work: see [backup.md](backup.md).
2. SSH key login works: `LXC_SSH_KEY` and `LXC_SSH_PRIVATE_KEY` are set and the last deployment was green. The Debian
   cloud image refuses password logins.
3. The Proxmox host has 4 GB of free memory for as long as both machines run.

## K3s to a VM

1. Create [template 9000](extend.md#create-a-vm-template).
2. In `terraform/environments/prod/main.tf`, delete `count = 0` from `module "k3s_master_vm"`. It creates a VM at
   `192.168.2.130`.
3. In `ansible/inventories/prod/hosts.yml`, change `ansible_host` of `k3s-master` from `192.168.2.120` to
   `192.168.2.130`. The tunnel, the database firewall, the kubeconfig and the monitoring all follow this line.
4. Stop K3s on the old container. Its tunnel connector would keep sending some visitors to the old apps:

   ```bash
   pct exec 120 -- bash -c 'systemctl disable k3s; k3s-killall.sh'
   ```

   The apps are now offline until step 5 is done, about 10 minutes.
5. Push. The deployment creates the VM, installs K3s and ArgoCD on it, and points the tunnel to it. ArgoCD then starts
   the apps.
6. Check both sites, and on the runner `KUBECONFIG=~/.kube/k3s.yaml kubectl get pods -A`.

To go back, run `/usr/local/bin/k3s-killall.sh` on the VM, `systemctl enable --now k3s` on the old container, restore the
old address in the inventory and push.

After a few days, remove the old container:

1. Delete `module "k3s_master"` from `main.tf` and push. Terraform then destroys container 120: `prevent_destroy` only
   protects containers that are still in the code.
2. The VM needs no `/dev/kmsg` fix. Deleting `kmsg.yml` from `roles/k3s_server` is optional.

## Database to an unprivileged container

1. In `main.tf`, copy `module "database"` to `module "database_new"` with `vmid = 112`, `hostname = "database"`,
   `ip = "192.168.2.112"`, `unprivileged = true` and `unconfined = false`.
2. In the inventory, change `ansible_host` of `database` to `192.168.2.112`. Push. The deployment builds an empty
   database server at the new address. The apps still use the old one.
3. If Docker fails to start containers there, stop here: the Proxmox host needs newer `lxc-pve` packages. Nothing has
   changed for the apps.
4. Pick a quiet moment. On the old container, run `infra-backup`, then copy the newest folder of `/var/backups/infra` to
   the new container. Whatever users save after this backup is lost.
5. On the new container, restore PostgreSQL and SQL Server as described in [backup.md](backup.md).
6. In GitHub Secrets, change the address in `GT_DB_HOST` and `LF_DB_CONNECTIONSTRINGS`, then run the deployment. The
   apps restart by themselves with the new address.
7. Check both apps. To go back, restore the two secrets and the inventory line and run the deployment again.
8. After a few days, delete `module "database"` from `main.tf` and push. Terraform destroys container 110 and the old
   data with it.
