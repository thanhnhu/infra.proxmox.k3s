# Testing without the real servers

[All pages](../README.md)

One throwaway WSL machine can stand in for every server. A dummy network interface holds 192.168.2.100, .110, .120 and .200,
and the real prod inventory runs over SSH against it. The dev inventory works the same way with .210 and .220.

It does not cover the real Proxmox, GitHub Actions and Cloudflare.

## Steps

1. Create the machine. Do not use your own WSL distros for this:
   ```powershell
   wsl --install Debian --name infra-test --no-launch
   ```
2. Block outgoing ports 25, 465, 587 and 7844, and check that the block works. Otherwise Alertmanager could reach Gmail, and
   cloudflared could reach Cloudflare.
3. Create `/opt/terraform/state/prod`, the users and the dummy interface.
4. Run the "Run Ansible" step of [infra-cd.yml](../.github/workflows/infra-cd.yml) with dummy secrets that contain quotes, `$`
   and `{{ }}`. Set `ANSIBLE_FORKS=1`, because all "machines" share one apt lock.
5. Run it again. The second run should change nothing.
6. Remove the machine and everything in it:
   ```powershell
   wsl --unregister infra-test
   ```
   Also delete what the test left on Windows, for example in the caches of pip and npm.

## Good to know

- To test an update of running servers, first recreate what the old version left behind: users, services, versions. The worst
  bugs only showed up that way.
- A fake tunnel never connects, so the start of `cloudflared.service` times out. Give it a drop-in with `Type=simple`.
- Do not add a K3s config file. The role already sets `--node-ip`.
- The backup script switches between database and runner on every run, because both are the same machine here.
- Build the apps from their own repositories (`git archive master`) and load them with `k3s ctr images import`. The cleanup
  role deletes unused Docker images. local.friends needs `LF_JWT_KEY`.
- A second K3s node can be a privileged Docker container: Debian with systemd and SSH, `--cgroupns=private`, and volumes for
  `/var/lib/rancher` and `/var/lib/kubelet`. Start it before the playbook, because the cleanup role deletes stopped containers.
- Set `HOME` when you start something with `systemd-run`.
- On Windows, set `PYTHONUTF8=1` when a script writes files.
- Do not run `rabbitmqctl` before RabbitMQ has started. As root it creates a cookie file that the broker cannot read.
