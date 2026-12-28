# Finish the setup

English | [Tiếng Việt](setup.vi.md) | [All pages](../README.md)

The apps already run after the steps in the [README](../README.md#deploy). These parts are optional, but recommended.

- [Recommended secrets](#recommended-secrets)
- [Open the admin sites](#open-the-admin-sites)
- [Set up Grafana](#set-up-grafana)

## Recommended secrets

Each one closes a gap. After adding them, run the deployment: Actions → Infrastructure CD → Run workflow.

| Secret | What it does |
|---|---|
| `CF_ACCESS_TEAM_NAME`, `CF_ACCESS_AUD` | Opens the admin sites, behind a login. [How to](#open-the-admin-sites) |
| `BACKUP_S3_*`, `BACKUP_ENCRYPTION_PASSWORD` | Off-site backups. [How to](backup.md#off-site-copies) |
| `ARGOCD_REPO_SSH_KEY` | Private half of a read-only deploy key of this repository, used by ArgoCD instead of `GH_TOKEN` |
| `GT_APP_DB_PASS` | GiveAndTake logs in to PostgreSQL as `giveandtake_app`, which only owns its own database |
| `LF_APP_DB_PASS` | local.friends logs in to SQL Server as `localfriends_app`, which only owns its own database. At least 8 characters, with upper case, lower case and digits. The user is created by itself |
| `LF_GOOGLE_IOS_CLIENT_ID`, `LF_APPLE_CLIENT_ID` | Sign-in with Google and Apple in the iOS app. The second one is its bundle identifier |
| `LF_FIREBASE_CREDENTIALS_JSON` | Push messages of the mobile app: the service-account JSON from Firebase |
| `LXC_SSH_KEY`, `LXC_SSH_PRIVATE_KEY` | Public and private half of one key. Ansible uses it, and SSH password login is turned off |
| `GRAFANA_ADMIN_PASSWORD` | Replaces `admin`/`admin` |
| `ALERT_EMAIL_TO` | Who receives the alerts. Default: `LF_EMAIL_USERNAME` |
| `DB_ADMIN_CIDRS` | Computers allowed to open the databases directly, e.g. `192.168.2.50,192.168.2.51` |
| `LF_EMAIL_HOST`, `LF_EMAIL_PORT`, `LF_EMAIL_FROM`, `GT_EMAIL_HOST`, `GT_EMAIL_PORT`, `GT_EMAIL_FROM` | Only for a mail provider other than Gmail |

Create both key pairs with `ssh-keygen -t ed25519 -N '' -f <file>`. Paste the whole private file, including its first and
last lines. The deploy key goes to Settings → Deploy keys, without write access.

**The download links of the mobile app** of local.friends are not secret. Fill in `MobileApp__AndroidApkUrl`,
`MobileApp__AndroidStoreUrl` and `MobileApp__IosStoreUrl` in [localfriends.yaml](../helm/values/localfriends.yaml) and push
to the version branch. The footer of the website shows the links that are set. The workflow *Mobile Build* of
local.friends builds the APK and publishes it at
`https://github.com/thanhnhu/infra.proxmox.k3s/releases/download/mobile-2.0.0/localfriends.apk`. Its `docs/mobile.md` lists the
secrets for that.

## Open the admin sites

The admin sites and the three dev sites answer 403 from the internet until this is done. At home they work without it, see
[Addresses and logins](operations.md#addresses-and-logins).

1. In the Cloudflare dashboard, open Zero Trust. The free plan is enough. The team name is the first part of
   `<team>.cloudflareaccess.com` → secret `CF_ACCESS_TEAM_NAME`.
2. Access controls → Applications → Create new application → Self-hosted and private. Add `pve`, `prometheus`,
   `grafana`, `argocd`, `semaphore`, `dev`, `dev-give` and `argocd-dev`, all under `vfriends.info`, to this one
   application.
3. Policy: Allow → Emails → your own address.
4. Create it, then Edit → Additional settings → copy the *Application Audience (AUD) Tag* → secret `CF_ACCESS_AUD`.
5. Run the deployment.

**If the tunnel is managed in the Cloudflare dashboard**, Cloudflare sends its own routes and the ones of this repository are
ignored, also the 403. That is so if Zero Trust → Networks → Tunnels shows *Public hostnames* for it. The application above
still protects the sites, because Cloudflare checks it before the tunnel. Remove every admin site there that you do not need.

## Set up Grafana

1. [Log in](operations.md#addresses-and-logins).
2. Connections → Data sources → Add data source → Prometheus. Server URL: `http://localhost:9090`.
3. Dashboards → New → Import → ID `1860` → Load → choose this data source → Import.
