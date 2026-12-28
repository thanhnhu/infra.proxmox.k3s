# Dev

English | [Tiếng Việt](dev.vi.md) | [All pages](../README.md)

Everything is configured, but nothing is built until the variable `DEV_ENABLED` is set. Until then, a push to `dev` does
nothing.

## Build dev

1. Check on the Proxmox host that 6 GB of memory and 60 GB of storage are free: `free -h && pvesm status`. Do not
   continue with less, because prod would suffer too.
2. Make sure that 192.168.2.210 and 192.168.2.220 are not in use, and outside the DHCP range of the router. The VM ids
   210 and 220 must be free too.
3. Create [VM template 9000](extend.md#create-a-vm-template).
4. Set the secrets `LXC_SSH_KEY` and `LXC_SSH_PRIVATE_KEY`, because the VM refuses SSH passwords. Dev needs no other
   secrets: its passwords are calculated from the prod ones.
5. Settings → Secrets and variables → Actions → Variables → New repository variable `DEV_ENABLED` = `true`.
6. Create the branch. This starts the first deployment:
   ```bash
   git switch 2.0.0 && git pull # the version in PROD_VERSION
   git switch -c dev && git push -u origin dev
   ```
   If nothing starts, run Infrastructure CD by hand from the Actions tab, on branch `dev`.
7. If the DNS of `vfriends.info` has no `*` record, add `dev`, `dev-give` and `argocd-dev` in the Cloudflare dashboard,
   with the same target as `give`. Add the three names to [Cloudflare Access](setup.md#open-the-admin-sites).
8. Allow `https://dev.vfriends.info` in the Facebook and Google consoles. Without it, only their logins fail in dev.

The password of the `admin` user on both machines: `printf 'dev:%s' '<LXC_PASSWORD>' | sha256sum`

## Work with dev

Push infrastructure changes to `dev`, check dev, then merge `dev` into the version branch with a normal merge commit. A squash
merge makes the two branches conflict later.

What is different in dev:
- Mail is never sent, and a login made in dev does not work in prod.
- The databases start empty. They are backed up on their own machine only.
- GiveAndTake keeps uploaded images in the pod until the next release. In local.friends, profile pictures and push
  messages do not work.
- No monitoring and no alerts.
- K3s runs in a VM and the database container is unprivileged. That is safer than prod today, and it tries out the
  [plan to move prod there](migration.md).

Not separated: both run on the same Proxmox host and the same GitHub runner.

## Remove dev

Delete the variable `DEV_ENABLED`, then on the Proxmox host. This deletes the dev data:
```bash
qm stop 220 && qm destroy 220
pct stop 210 && pct destroy 210
```
On `github-runner`, delete `/opt/terraform/state/dev`.
