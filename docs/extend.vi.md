# Mở rộng

[English](extend.md) | Tiếng Việt | [Tất cả các trang](../README.vi.md)

- [Thêm ứng dụng](#thêm-ứng-dụng)
- [Dùng chart riêng cho ứng dụng](#dùng-chart-riêng-cho-ứng-dụng)
- [Thêm server](#thêm-server)
- [Tạo VM template](#tạo-vm-template)
- [Bật Semaphore](#bật-semaphore)

## Thêm ứng dụng

1. Values: copy [helm/values/giveandtake.yaml](../helm/values/giveandtake.yaml) và
   [helm/values/dev/giveandtake.yaml](../helm/values/dev/giveandtake.yaml) thành `<app>.yaml`. File của dev phải ghi lại
   đủ mọi image.
2. Thêm ứng dụng và secret của nó vào `argocd_apps` trong
   [argocd/defaults/main.yml](../ansible/roles/argocd/defaults/main.yml).
3. Thêm vào `app_namespaces` trong [all/main.yml](../ansible/group_vars/all/main.yml), và đọc các secret ở đó. Truyền chúng
   qua [infra-cd.yml](../.github/workflows/infra-cd.yml), rồi tạo trong GitHub Secrets.
4. Trong [dev.yml](../ansible/inventories/dev/group_vars/dev.yml), thay database, mail và các key của ứng dụng. Nếu bỏ qua,
   dev sẽ dùng của prod.
5. Thêm vào `options` trong [release.yml](../.github/workflows/release.yml).
6. Tự tạo database cho ứng dụng. Backup mỗi đêm sẽ tự gồm cả database này.
7. Địa chỉ prod thuộc `vfriends.info` chỉ cần thêm bản ghi DNS. Địa chỉ dev thì thêm vào `cloudflare_tunnel_admin_sites`
   trong [cloudflare_tunnel/defaults/main.yml](../ansible/roles/cloudflare_tunnel/defaults/main.yml), cạnh các trang dev
   khác.

## Dùng chart riêng cho ứng dụng

Chart [web-app](../helm/charts/web-app) dành cho ứng dụng có một backend và một frontend. Các service khác không cần ổ lưu
data thì khai báo trong `extraServices`, và có thể bật thêm `rabbitmq`: xem
[localfriends.yaml](../helm/values/localfriends.yaml). Ứng dụng có cấu trúc khác, ví dụ cần ổ lưu data, thì dùng chart
riêng, không thêm tuỳ chọn vào `web-app`:

- Đặt chart trong `helm/charts/<chart>`, và thêm `chart: <chart>` cho ứng dụng trong `argocd_apps`.
- Trong file values, ghi mỗi image bằng `repository:` và `tag:` ở ngay dòng dưới, để Release tìm được.
- Đọc secret có tên trong `secretName`, và đưa `secretChecksum` vào annotation của pod, giống `web-app`. Nhờ vậy pod tự
  khởi động lại khi secret thay đổi.

## Thêm server

**Để chạy thêm ứng dụng:** thêm một K3s worker. Phần này đã chuẩn bị sẵn nhưng đang tắt.

1. Trên máy Proxmox, kiểm tra còn trống 2 GB RAM và 15 GB ổ đĩa, 192.168.2.121 và VM id 121 chưa ai dùng.
2. Xoá `count = 0` trong `module "k3s_worker"` ở [main.tf](../terraform/environments/prod/main.tf).
3. Bỏ dấu `#` ở đầu hai dòng của `k3s-worker` trong [hosts.yml](../ansible/inventories/prod/hosts.yml).
4. Push lên nhánh phiên bản. Worker được cài cùng phiên bản K3s với master, được vào database và được giám sát. Các lần nâng cấp
   sau cũng gồm cả worker.

**Cho công cụ phải chạy được cả khi K3s sập:** copy một module trong `main.tf`, thêm máy vào inventory trong một nhóm
riêng, rồi thêm một play cho nhóm đó vào [playbook.yml](../ansible/playbook.yml). Gói cơ bản, giám sát và dọn dẹp thì tự có.

## Tạo VM template

Chỉ cần cho máy ảo, như `k3s-dev`. Chạy trên máy Proxmox. 192.168.2.10 phải chưa ai dùng:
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
Đăng nhập bằng `admin` ngay trong terminal này, vì image không cho SSH bằng mật khẩu. Sau đó, bên trong VM:
```bash
sudo apt update
sudo apt install -y qemu-guest-agent
sudo cloud-init clean
sudo shutdown now
```
Thoát terminal bằng Ctrl+O, rồi chạy trên máy Proxmox:
```bash
qm template 9000
```

## Bật Semaphore

Hiện đang tắt.

1. Bỏ dấu `#` đầu tiên trước `semaphore` trong [playbook.yml](../ansible/playbook.yml) rồi push lên nhánh phiên bản.
2. Mở http://192.168.2.200:3000. User: `LXC_USER`, mật khẩu: `LXC_PASSWORD`.
3. Key Store → New Key → Login with password: user và mật khẩu của các máy.
4. Repositories → New Repository → Path: `/etc/semaphore/playbooks`. Đây là thư mục `ansible` của repo này.
5. Inventory → New Inventory → File, và Task Templates → New Template: inventory và playbook riêng của bạn.

Semaphore không chạy được toàn bộ `playbook.yml`: secret nằm bên GitHub, và playbook coi máy đang chạy nó là runner. Hãy
dùng cho các playbook riêng.
