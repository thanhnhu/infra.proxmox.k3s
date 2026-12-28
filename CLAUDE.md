# Working on this repository

Proxmox + K3s at home, for the apps local.friends and GiveAndTake. Start with [README.md](README.md) and
[docs/architecture.md](docs/architecture.md).

**Read [docs/status.vi.md](docs/status.vi.md) first in a new session.** It says what is done, what is still open and what was
never tried for real. Update it in the same commit as the work.

## Careful

- A push to the version branch named in the repository variable `PROD_VERSION` (`2.0.0`) reaches prod by itself:
  `terraform/`, `ansible/` and `infra-cd.yml` through GitHub Actions, `helm/` through ArgoCD. The same goes for `dev` once the dev environment exists. Other branches deploy nothing.
- Commit or push only when the user asks.
- Never put secrets in the repository. A new secret needs a line in `infra-cd.yml` and one in
  `ansible/group_vars/all/main.yml`.
- In `terraform/modules/lxc`, do not change the triggers of `fix_apparmor` (restarts the containers) or `unprivileged` on an
  existing container (rebuilds it). See [docs/migration.md](docs/migration.md).
- Do not edit `ansible/group_vars/all/versions.yml` by hand. `scripts/upgrade.py` does it.

## Decisions of the user

- Dev gets its own machines on the home Proxmox, not on Oracle and not inside the prod K3s. It is prepared, but not to be
  built yet.
- Semaphore stays commented out in `ansible/playbook.yml`. Later it runs on `github-runner`, not on its own server.
- An app may have its own Helm chart (`chart` in `argocd_apps`). Without it, it uses `helm/charts/web-app`.
- ArgoCD stays reachable from the internet, so that the user can log in and check it anywhere.
- Contabo and Rancher are gone on purpose.
- `1.0.0` is the base version and `2.0.0` the next one, in this repository and in both app repositories. Builds and
  deployments come from the version branches. Do not merge them into `master`.

## Documentation

- The README alone must be enough to deploy. `docs/` holds optional and detailed parts only.
- Every page has an English and a Vietnamese version (`*.vi.md`). Change both. Exceptions: `backup.md`, `migration.md` and
  `testing.md` are English only, `status.vi.md` is Vietnamese only.
- Short sentences and plain words.

## Checks

```bash
terraform fmt -check -recursive terraform
```

`infra-ci.yml` runs all checks on a pull request: Terraform, Helm, Ansible syntax and `ansible-lint`. Ansible does not run on
Windows, so use WSL. For a full test without the real servers, see [docs/testing.md](docs/testing.md).

Remove everything that a test created, also on the user's computer: machines, caches and temporary files.
