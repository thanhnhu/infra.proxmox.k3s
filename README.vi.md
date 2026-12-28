# Hạ tầng Proxmox + K3s

[English](README.md) | Tiếng Việt

<!-- Mỗi trang có hai bản, tiếng Việt là *.vi.md. Sửa thì sửa cả hai. -->

Mọi thứ chạy trên máy Proxmox ở nhà. Prod và dev có server và database riêng, được dựng từ cùng một bộ code.

| | Prod | Dev (đã chuẩn bị, [chưa dựng](docs/dev.vi.md)) |
|---|---|---|
| Deploy khi push lên | nhánh phiên bản ghi trong `PROD_VERSION`, hiện là `2.0.0` | `dev` |
| K3s | `k3s-master` 192.168.2.120 | `k3s-dev` 192.168.2.220 |
| Database | `database` 192.168.2.110 | `database-dev` 192.168.2.210 |
| local.friends | vfriends.info | dev.vfriends.info |
| GiveAndTake | give.vfriends.info | dev-give.vfriends.info |
| ArgoCD | argocd.vfriends.info | argocd-dev.vfriends.info |

Cả hai dùng chung `github-runner` 192.168.2.200. Máy này cũng chạy Cloudflare Tunnel và phần giám sát.

- [Deploy](#deploy)
  - [Cập nhật server đang chạy](#cập-nhật-server-đang-chạy)
  - [Bước 1: Chuẩn bị máy Proxmox](#bước-1-chuẩn-bị-máy-proxmox)
  - [Bước 2: Tạo GitHub runner](#bước-2-tạo-github-runner)
  - [Bước 3: Tạo Cloudflare Tunnel](#bước-3-tạo-cloudflare-tunnel)
  - [Bước 4: Đặt GitHub secrets](#bước-4-đặt-github-secrets)
  - [Bước 5: Deploy hạ tầng](#bước-5-deploy-hạ-tầng)
  - [Bước 6: Phát hành ứng dụng](#bước-6-phát-hành-ứng-dụng)
  - [Bước 7: Kiểm tra](#bước-7-kiểm-tra)
- [Nên làm thêm](#nên-làm-thêm)
- [Nâng cấp tất cả](#nâng-cấp-tất-cả)
- [Tài liệu](#tài-liệu)

## Deploy

- **Server đang chạy sẵn:** chỉ cần làm phần [Cập nhật server đang chạy](#cập-nhật-server-đang-chạy).
- **Máy Proxmox mới:** làm lần lượt từ bước 1 đến bước 7.

### Cập nhật server đang chạy

1. Thêm secret `CF_ACCESS_TEAM_NAME` và `CF_ACCESS_AUD` trước ([cách làm](docs/setup.vi.md#mở-các-trang-quản-trị)). Nếu
   thiếu, các trang quản trị trả về 403 khi truy cập từ internet. Các ứng dụng và mạng ở nhà không bị ảnh hưởng.
2. Nếu bạn mở database từ máy của mình, thêm địa chỉ máy đó vào secret `DB_ADMIN_CIDRS`, ví dụ `192.168.2.50`. Mọi máy khác
   đều bị chặn.
3. Chuẩn bị local.friends 2.0.0:
   - Thêm secret `LF_JWT_KEY`, nên thêm luôn `LF_ADMIN_PASSWORD` và `LF_CLOUDINARY_*`
     ([bước 4](#bước-4-đặt-github-secrets)). Thiếu `LF_JWT_KEY` thì lần deploy dừng lại trước khi đụng tới các ứng dụng.
     Mọi người dùng phải đăng nhập lại một lần.
   - Push nhánh `2.0.0` của nó và chờ workflow build xong bốn image.
   - Đừng phát hành local.friends 2.0.0 khi chưa có hạ tầng của phiên bản này, hoặc ngược lại. Hai phần phải đi cùng nhau.
4. Chọn lúc vắng khách, vì các ứng dụng sẽ khởi động lại. Backup trước, vì lần deploy này không tự backup:
   ```bash
   # On the Proxmox host: the whole database container. Continue only if it ends with "Backup job finished successfully"
   vzdump 110 --mode snapshot --storage local --compress zstd

   # On github-runner: the Terraform state
   sudo cp -a /opt/terraform/state /opt/terraform/state-before-merge
   ```
   Lấy lại container `database` khi cần, trên máy Proxmox. Mọi data ghi sau lúc backup sẽ mất:
   ```bash
   pct stop 110
   pct restore 110 /var/lib/vz/dump/vzdump-lxc-110-<date>.tar.zst --force --storage local-lvm
   pct start 110
   ```
5. Đặt `PROD_VERSION` thành `2.0.0` rồi chạy deploy, xem [bước 5](#bước-5-deploy-hạ-tầng).
6. Làm [bước 6](#bước-6-phát-hành-ứng-dụng) và [bước 7](#bước-7-kiểm-tra).
7. Chỉ sau lần deploy đầu tiên của phiên bản này: thay token trong `GH_TOKEN` bằng token mới rồi xoá token cũ, vì token cũ
   còn nằm trong lịch sử của ArgoCD. Khi mọi thứ đã ổn, xoá hai bản backup ở bước 4, vì bên trong có mật khẩu.

### Bước 1: Chuẩn bị máy Proxmox

Chạy bằng root trên máy Proxmox:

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

### Bước 2: Tạo GitHub runner

1. Trên máy Proxmox, tạo container rồi mở shell bên trong:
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
2. Bên trong container:
   ```bash
   apt update
   apt install -y sudo git curl unzip ca-certificates python3-pip python3-venv

   adduser --disabled-password --gecos '' runner
   echo 'runner ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/runner

   # Terraform keeps its state here
   mkdir -p /opt/terraform/state
   chown -R runner:runner /opt/terraform
   ```
3. Trên GitHub: Settings → Actions → Runners → New self-hosted runner → Linux x64. Chạy các lệnh trên trang đó bằng user
   `runner` (`su - runner`), trừ lệnh cuối `./run.sh`. Tên runner: `github-runner`.
4. Cũng trong thư mục đó, cho runner chạy dạng service:
   ```bash
   sudo ./svc.sh install
   sudo ./svc.sh start
   sudo ./svc.sh status
   ```

### Bước 3: Tạo Cloudflare Tunnel

`vfriends.info` phải đang dùng DNS của Cloudflare. Chạy trên một máy Debian bất kỳ, ví dụ `github-runner`:
```bash
curl -fsSLO https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo apt install -y ./cloudflared-linux-amd64.deb

cloudflared tunnel login           # Opens a link. Choose vfriends.info
cloudflared tunnel create home     # Prints the tunnel id: secret CF_TUNNEL_ID
cloudflared tunnel route dns home vfriends.info
cloudflared tunnel route dns home '*.vfriends.info'

base64 -w 0 ~/.cloudflared/<tunnel id>.json   # Secret CF_TUNNEL_JSON
```

### Bước 4: Đặt GitHub secrets

Settings → Secrets and variables → Actions → New repository secret. Cần đủ tất cả:

| Secret | Giá trị |
|---|---|
| `PM_API_URL` | `https://192.168.2.100:8006` |
| `PM_HOST` | `192.168.2.100` |
| `PM_USER` | `root@pam`. Cũng dùng để SSH vào máy Proxmox |
| `PM_PASSWORD` | Mật khẩu của `root` trên máy Proxmox |
| `PM_NODE_NAME` | `pve` |
| `LXC_USER` | `admin`. User này được tạo trên mọi máy |
| `LXC_PASSWORD` | Mật khẩu mới cho user đó. Chỉ dùng chữ, số, `-` và `_` |
| `GH_TOKEN` | Classic token của GitHub, có quyền `read:packages` và `repo` |
| `CF_TUNNEL_ID`, `CF_TUNNEL_JSON` | Lấy ở [bước 3](#bước-3-tạo-cloudflare-tunnel) |
| `MSSQL_SA_PASS` | Mật khẩu mới cho SQL Server: ít nhất 8 ký tự, có chữ hoa, chữ thường và số, không có `;` |
| `LF_DB_CONNECTIONSTRINGS` | `Data Source=192.168.2.110;Initial Catalog=amiSvietApi;User ID=sa;Password=<MSSQL_SA_PASS>;MultipleActiveResultSets=true;TrustServerCertificate=True;` |
| `GT_DB_HOST` | `192.168.2.110` |
| `GT_DB_NAME`, `GT_DB_USER`, `GT_DB_PASS` | Tên, user quản trị và mật khẩu của database PostgreSQL. Database được tạo bằng các giá trị này |
| `LF_FB_APP_ID`, `LF_FB_APP_SECRET`, `LF_GOOGLE_CLIENT_ID`, `LF_GOOGLE_CLIENT_SECRET`, `LF_GOOGLE_MAPS_API_KEY` | Lấy ở trang quản lý ứng dụng của Facebook và Google |
| `LF_JWT_KEY` | Key mới để ký các phiên đăng nhập của local.friends: `openssl rand -hex 32` |
| `LF_ADMIN_PASSWORD` | Mật khẩu mới cho tài khoản quản trị của local.friends. Nó cũng thay mật khẩu cũ từng nằm trong code |
| `LF_CLOUDINARY_CLOUD_NAME`, `LF_CLOUDINARY_API_KEY`, `LF_CLOUDINARY_API_SECRET` | Lấy ở trang quản lý Cloudinary. local.friends lưu ảnh đại diện ở đó |
| `LF_EMAIL_USERNAME`, `LF_EMAIL_PASSWORD` | Địa chỉ Gmail và app password 16 ký tự, không có dấu cách. Cũng dùng để gửi cảnh báo |
| `GT_EMAIL_USERNAME`, `GT_EMAIL_PASSWORD` | Tương tự, cho GiveAndTake |
| `GT_CLOUDINARY_CLOUD_NAME`, `GT_CLOUDINARY_API_KEY`, `GT_CLOUDINARY_API_SECRET` | Lấy ở trang quản lý Cloudinary. GiveAndTake lưu ảnh ở đó |

Các secret tuỳ chọn, để an toàn hơn và cho ứng dụng mobile: [Hoàn thiện cài đặt](docs/setup.vi.md#các-secret-nên-có).

### Bước 5: Deploy hạ tầng

Mỗi phiên bản có một nhánh riêng, ở repo này và ở repo của các ứng dụng: `1.0.0`, `2.0.0`. Không cần merge vào `master` để
deploy. Trên GitHub, trong repo này:

1. Settings → Secrets and variables → Actions → Variables → `PROD_VERSION` = `2.0.0`. Prod chỉ nhận đúng nhánh này.
2. Settings → General → Default branch → `2.0.0`. GitHub chỉ hiện nút *Release* với workflow nằm trên nhánh mặc định.
3. Actions → Infrastructure CD → Run workflow → nhánh `2.0.0`.

Workflow này tạo các máy, cài mọi thứ và khởi động các ứng dụng. Có thể chạy lại bất cứ lúc nào. Về sau, mỗi lần push lên
nhánh đó có thay đổi Terraform hoặc Ansible là nó tự chạy.

### Bước 6: Phát hành ứng dụng

Image phải có sẵn trước: workflow `ci-cd` của [local.friends](https://github.com/thanhnhu/local.friends) và
[GiveAndTake](https://github.com/thanhnhu/GiveAndTake) build các image này.

Actions → [Release](.github/workflows/release.yml) → Run workflow → `prod`. ArgoCD deploy trong khoảng 3 phút.

Muốn quay lại bản cũ, `git revert` commit mà workflow đã tạo rồi push.

### Bước 7: Kiểm tra

1. Mở https://vfriends.info và https://give.vfriends.info.
2. Nếu trang nào không lên, xem bên trong K3s bằng `LXC_USER` và `LXC_PASSWORD`:
   ```bash
   ssh admin@192.168.2.120
   sudo k3s kubectl get applications -n argocd   # Should be Synced and Healthy
   sudo k3s kubectl get pods -A                  # Should be Running or Completed
   ```

Các ứng dụng đã lên mạng. Làm tiếp phần [Nên làm thêm](#nên-làm-thêm).

## Nên làm thêm

Không có các phần này thì ứng dụng vẫn chạy, nhưng mỗi phần giảm một rủi ro thật. Nên làm theo thứ tự:

1. **Theo dõi trang web từ bên ngoài.** Cảnh báo của repo này được gửi từ trong nhà. Khi mất mạng hoặc mất điện thì không
   có cảnh báo nào, và ứng dụng bị lỗi cũng không được phát hiện. Trong Uptime Kuma trên server Oracle, thêm một kênh thông
   báo (mail hoặc chat) và các monitor loại HTTP(s) sau:

   | Địa chỉ | Cho biết phần nào còn chạy |
   |---|---|
   | `https://vfriends.info` | local.friends, frontend |
   | `https://vfriends.info/api/home` | local.friends, backend |
   | `https://vfriends.info/api/v1/account/health` | local.friends, phần đăng nhập và database |
   | `https://give.vfriends.info` | GiveAndTake, frontend |
   | `https://give.vfriends.info/api/cities/` | GiveAndTake, backend và database |

2. **Lưu một bản backup ở nơi khác.** Chưa làm thì hỏng ổ đĩa là mất cả data lẫn backup. Chỉ còn thiếu các secret
   `BACKUP_*`: [Cách làm](docs/backup.md#off-site-copies) (tiếng Anh).
3. **Lưu mọi secret trong trình quản lý mật khẩu.** GitHub không cho xem lại secret. Thiếu `BACKUP_ENCRYPTION_PASSWORD` thì
   không ai đọc được các bản backup ở nơi khác.
4. **Mở các trang quản trị và cài Grafana:** [Hoàn thiện cài đặt](docs/setup.vi.md).
5. **Cho mỗi ứng dụng một user database riêng.** Khi chưa làm, local.friends đăng nhập bằng `sa` và GiveAndTake bằng user
   quản trị, nên ai chiếm được ứng dụng là chiếm được cả server database. Chỉ còn thiếu secret `LF_APP_DB_PASS` và
   `GT_APP_DB_PASS`: [Cách làm](docs/setup.vi.md#các-secret-nên-có).
6. **Nâng cấp mỗi tháng.** Bản vá bảo mật không tự cài. Đặt lịch nhắc để chạy [lệnh nâng cấp](#nâng-cấp-tất-cả) và cập nhật
   máy Proxmox trên trang web của nó.
7. **Ghi lại ngày hết hạn của `GH_TOKEN`.** Token hết hạn thì không phát hành được bản mới và K3s không tải được image,
   mà không có cảnh báo nào. Đặt lịch nhắc để thay trước ngày đó, rồi chạy lại Infrastructure CD.
8. **Bỏ container privileged.** Hiện ai chiếm được một container thì gần như chiếm được cả máy Proxmox. Đây là việc lớn
   nhất, và cần có backup ở nơi khác trước: [Kế hoạch](docs/migration.md) (tiếng Anh).

## Nâng cấp tất cả

```bash
python scripts/upgrade.py --deploy
```

Chạy trên nhánh ghi trong `PROD_VERSION`. Lệnh này ghi các phiên bản mới nhất vào repo rồi push, sau đó deploy tự chạy.
[Đọc trước khi chạy](docs/operations.vi.md#nâng-cấp-tất-cả)

## Tài liệu

| Trang | Đọc để |
|---|---|
| [Kiến trúc](docs/architecture.vi.md) | Hiểu các máy, mạng và quy trình deploy ghép với nhau thế nào |
| [Vận hành](docs/operations.vi.md) | Phát hành, quay lại bản cũ, nâng cấp, đăng nhập, dựng lại máy |
| [Dev](docs/dev.vi.md) | Dựng môi trường dev và làm việc với nó |
| [Mở rộng](docs/extend.vi.md) | Thêm ứng dụng hoặc server, bật Semaphore |
| [Hoàn thiện cài đặt](docs/setup.vi.md) | Mở các trang quản trị, lưu backup ở nơi khác, cài Grafana |
| [Backup và khôi phục](docs/backup.md) (tiếng Anh) | Lấy lại data |
| [Chuyển đổi](docs/migration.md) (tiếng Anh) | Bỏ dần container privileged |
| [Thay đổi](docs/changes.vi.md) | Xem đã đổi gì, xoá file nào và vì sao |
| [Test](docs/testing.md) (tiếng Anh) | Thử thay đổi mà không cần server thật |
| [Tình trạng](docs/status.vi.md) | Xem đã xong gì, còn gì phải làm và gì chưa thử |
