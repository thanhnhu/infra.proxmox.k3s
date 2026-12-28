# Extend

English | [Tiếng Việt](extend.vi.md) | [All pages](../README.md)

- [Add an app](#add-an-app)
- [Give an app its own chart](#give-an-app-its-own-chart)
- [Add a server](#add-a-server)
- [Create a VM template](#create-a-vm-template)
- [Turn on Semaphore](#turn-on-semaphore)

## Add an app

1. Values: copy [helm/values/giveandtake.yaml](../helm/values/giveandtake.yaml) and
   [helm/values/dev/giveandtake.yaml](../helm/values/dev/giveandtake.yaml) to `<app>.yaml`. The dev file must name every
   image again.
2. Add the app and its secrets to `argocd_apps` in
   [argocd/defaults/main.yml](../ansible/roles/argocd/defaults/main.yml).
3. Add it to `app_namespaces` in [all/main.yml](../ansible/group_vars/all/main.yml), and read its secrets there. Pass them
   on in [infra-cd.yml](../.github/workflows/infra-cd.yml), and create them in GitHub Secrets.
4. In [dev.yml](../ansible/inventories/dev/group_vars/dev.yml), override its database, mail and keys. Without this, dev
   uses the ones of prod.
5. Add it to `options` in [release.yml](../.github/workflows/release.yml).
6. Create its database by hand. The nightly backup includes it by itself.
7. A prod address under `vfriends.info` only needs a DNS record. Add the dev address to `cloudflare_tunnel_admin_sites`
   in [cloudflare_tunnel/defaults/main.yml](../ansible/roles/cloudflare_tunnel/defaults/main.yml), next to the other dev
   sites.

## Give an app its own chart

The chart [web-app](../helm/charts/web-app) is for a backend and a frontend. More services without a disk go under
`extraServices`, and `rabbitmq` can be switched on: see [localfriends.yaml](../helm/values/localfriends.yaml). An app that
looks different, for example one that needs a disk, gets its own chart instead of more options in `web-app`:

- Put it in `helm/charts/<chart>`, and add `chart: <chart>` to the app in `argocd_apps`.
- Write each image in the values as `repository:` with `tag:` on the next line, so that Release finds it.
- Read the secret named in `secretName`, and put `secretChecksum` in an annotation of the pods, as `web-app` does. The
  pods then restart when a secret changes.

## Add a server

**For more apps:** add a K3s worker. It is prepared, but switched off.

1. Check on the Proxmox host that 2 GB of memory and 15 GB of storage are free, and that 192.168.2.121 and the VM id 121
   are not in use.
2. Delete `count = 0` from `module "k3s_worker"` in [main.tf](../terraform/environments/prod/main.tf).
3. Remove the `#` in front of the two lines of `k3s-worker` in [hosts.yml](../ansible/inventories/prod/hosts.yml).
4. Push to the version branch. The worker gets the K3s version of the master, access to the databases, and monitoring. Later
   upgrades include it.

**For a tool that must keep running when K3s is down:** copy a module in `main.tf`, add the machine to the inventory in
a group of its own, and add a play for that group to [playbook.yml](../ansible/playbook.yml). Base packages, monitoring and
cleanup come by themselves.

## Create a VM template

Only needed for virtual machines, such as `k3s-dev`. On the Proxmox host. 192.168.2.10 must not be in use:
```bash
cd /var/lib/vz/template/iso
wget https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2

qm create 9000 --name debian-13-template --memory 2048 --cores 2 --net0 virtio,bridge=vmbr0 && \
qm importdisk 9000 debian-13-genericcloud-amd64.qcow2 local-lvm && \
qm set 9000 --scsihw virtio-scsi-pci --scsi0 local-lvm:vm-9000-disk-0 && \
qm set 9000 --ide2 local-lvm:cloudinit && \
qm set 9000 --boot c --bootdisk scsi0 && \
qm set 9000 --serial0 socket --vga serial0

qm set 9000 --ciuser admin
qm set 9000 --cipassword '<strong password>'
qm set 9000 --ipconfig0 ip=192.168.2.10/24,gw=192.168.2.1

qm start 9000
qm terminal 9000
```
Log in as `admin` in this terminal, because the image refuses SSH passwords. Then, inside the VM:
```bash
sudo apt update
sudo apt install -y qemu-guest-agent
sudo cloud-init clean
sudo shutdown now
```
Leave the terminal with Ctrl+O, then on the Proxmox host:
```bash
qm template 9000
```

## Turn on Semaphore

It is switched off for now.

1. Remove the first `#` in front of `semaphore` in [playbook.yml](../ansible/playbook.yml) and push to the version branch.
2. Open http://192.168.2.200:3000. User: `LXC_USER`, password: `LXC_PASSWORD`.
3. Key Store → New Key → Login with password: the user and password of the machines.
4. Repositories → New Repository → Path: `/etc/semaphore/playbooks`. This is the `ansible` folder of this repository.
5. Inventory → New Inventory → File, and Task Templates → New Template: your own inventory and playbook.

It cannot run the whole `playbook.yml`: the secrets are in GitHub, and the playbook takes the machine it runs on for the
runner. Use it for playbooks of its own.
