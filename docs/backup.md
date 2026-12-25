# Backup and restore

| Machine | What is saved | Where on the machine |
|---|---|---|
| `database` | Every PostgreSQL and SQL Server database, and the users of both servers | `/var/backups/infra`, last 7 |
| `github-runner` | Terraform state (`/opt/terraform/state`) | `/var/backups/infra`, last 7 |

`infra-backup.timer` runs every night at about 02:30. On Sundays the same run also restores the new dumps into
temporary databases and checks them. If a machine has no good backup for 36 hours, Prometheus mails the
`BackupTooOld` alert.

Not saved: K3s and ArgoCD (rebuilt from this repository), Grafana dashboards, and images on Cloudinary.

## Off-site copies

Until these secrets are set, the backups stay on the same disk as the data and are lost with it. Any S3 storage works.
For Cloudflare R2, create a bucket and an API token with *Object Read & Write* on it, then add to GitHub Secrets:

| Secret | Value |
|---|---|
| `BACKUP_S3_ENDPOINT` | `https://<account id>.r2.cloudflarestorage.com` |
| `BACKUP_S3_BUCKET` | Bucket name |
| `BACKUP_S3_ACCESS_KEY`, `BACKUP_S3_SECRET_KEY` | From the API token |
| `BACKUP_ENCRYPTION_PASSWORD` | Long random text, e.g. `openssl rand -base64 32` |
| `BACKUP_S3_REGION` | Only if the storage is not R2 |

Keep a copy of `BACKUP_ENCRYPTION_PASSWORD` outside GitHub. Nobody can read the copies without it, and GitHub never
shows a secret again.

Kept off-site: 7 daily, 4 weekly and 6 monthly backups.

## Commands

Run as root on `database` or `github-runner`:

```bash
infra-backup                            # back up now
infra-backup verify                     # restore the newest dumps into temporary databases
systemctl list-timers infra-backup.timer
journalctl -u infra-backup -n 50        # what the last run did
```

## Restore

Every restore below replaces the current data. Take a fresh backup first (`infra-backup`) if the database still works.

### PostgreSQL

```bash
ls /var/backups/infra
docker exec -i postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --single-transaction' \
  < /var/backups/infra/<date>/postgres-<database>.dump
```

If anything fails, nothing is changed.

### SQL Server

```bash
gunzip -c /var/backups/infra/<date>/mssql-<database>.bak.gz > /opt/docker/mssql/backup/restore.bak
chown 10001 /opt/docker/mssql/backup/restore.bak
docker exec -it mssql bash -c '/opt/mssql-tools18/bin/sqlcmd -C -U sa -P "$MSSQL_SA_PASSWORD"'
```

```sql
ALTER DATABASE [<database>] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
RESTORE DATABASE [<database>] FROM DISK = N'/var/opt/mssql/backup/restore.bak' WITH REPLACE, CHECKSUM;
ALTER DATABASE [<database>] SET MULTI_USER;
GO
```

On a new server, skip the first line and run the statements of `mssql-users.sql` before the restore. It is empty if the
app logs in as `sa`. Delete `/opt/docker/mssql/backup/restore.bak` afterwards.

### Terraform state

```bash
tar -xzf /var/backups/infra/<date>/state.tar.gz -C /opt/terraform
```

### From the off-site copy

```bash
. /etc/infra-backup.env
restic snapshots
restic restore latest --target /root/restore   # then use the files as above
```

If the machine is gone, install `restic` anywhere and set the variables of
[infra-backup.env.j2](../ansible/roles/backup/templates/infra-backup.env.j2) by hand.
