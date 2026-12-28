# Vận hành

[English](operations.md) | Tiếng Việt | [Tất cả các trang](../README.vi.md)

- [Phát hành ứng dụng](#phát-hành-ứng-dụng)
- [Quay lại bản cũ của ứng dụng](#quay-lại-bản-cũ-của-ứng-dụng)
- [Tự phát hành mỗi bản build lên dev](#tự-phát-hành-mỗi-bản-build-lên-dev)
- [Nâng cấp tất cả](#nâng-cấp-tất-cả)
- [Địa chỉ và đăng nhập](#địa-chỉ-và-đăng-nhập)
- [Xem bên trong K3s](#xem-bên-trong-k3s)
- [Kiểm tra tunnel](#kiểm-tra-tunnel)
- [Bắt đầu một phiên bản mới](#bắt-đầu-một-phiên-bản-mới)
- [Log và ổ SSD](#log-và-ổ-ssd)
- [Dựng lại một máy](#dựng-lại-một-máy)

## Phát hành ứng dụng

1. Push lên nhánh phiên bản của ứng dụng, ví dụ `2.0.0`, chờ build image xong.
2. Actions → [Release](../.github/workflows/release.yml) → Run workflow → `dev`. ArgoCD sẽ deploy image mới nhất lên dev
   trong khoảng 3 phút.
3. Kiểm tra ứng dụng trên dev.
4. Chạy lại lần nữa với `prod`. Prod nhận đúng những image mà dev đang chạy.

Khi chưa dựng dev thì chọn `prod` luôn. Lúc đó prod lấy image mới nhất.

## Bắt đầu một phiên bản mới

1. Tạo nhánh, ví dụ `3.0.0`, trong cả ba repo. Image được build, nhưng prod không đổi.
2. Muốn thử trên dev: chạy Release với `dev` và *version* là `3.0.0`.
3. Khi đã sẵn sàng, đổi `PROD_VERSION` và nhánh mặc định của repo này thành `3.0.0`. Chạy Release lên `prod`, rồi chạy
   Infrastructure CD trên nhánh đó.

## Quay lại bản cũ của ứng dụng

`git revert` commit mà workflow đã tạo, rồi push.

## Tự phát hành mỗi bản build lên dev

Muốn mỗi lần build xong tự deploy lên dev, thêm đoạn sau làm bước cuối trong `ci-cd.yml` của ứng dụng. `INFRA_TOKEN` là
một fine-grained token mới, chỉ cấp cho repo này, với quyền *Actions: Read and write*:
```yaml
      - name: Release to dev
        run: gh workflow run release.yml --repo thanhnhu/infra.proxmox.k3s -f to=dev
        env:
          GH_TOKEN: ${{ secrets.INFRA_TOKEN }}
```

## Nâng cấp tất cả

```bash
python scripts/upgrade.py --deploy
```

Lệnh này ghi các phiên bản mới nhất vào repo, commit rồi push. Push xong thì deploy tự chạy và nâng cấp các server.

- **Có dev:** chạy trên nhánh `dev`, kiểm tra dev, rồi merge `dev` vào nhánh phiên bản.
- **Chưa có dev:** chạy trên nhánh phiên bản. Muốn xem trước thay đổi thì chạy không có `--deploy` rồi xem `git diff`.

| Được nâng cấp | Cách làm |
|---|---|
| K3s | Mỗi lần một bản minor, vì Kubernetes không hỗ trợ nhảy cóc |
| ArgoCD, cloudflared, Helm, Prometheus | Đúng phiên bản ghi trong [versions.yml](../ansible/group_vars/all/versions.yml) |
| PostgreSQL 17, SQL Server 2022 | Bản vá mới nhất. Tất cả database được backup trước, backup lỗi thì dừng nâng cấp |
| Docker, Grafana, Alertmanager, node_exporter, restic, các gói Debian | `apt`, mỗi máy một lần cho mỗi đợt nâng cấp |
| Terraform và các provider, Ansible, GitHub Actions | Phiên bản cố định |

Cần biết:
- **Chọn lúc vắng khách.** Một số request sẽ lỗi trong lúc K3s và database khởi động lại. Khi chạy thử qua ba phiên bản
  K3s, lỗi rải rác trong khoảng 30 giây.
- **Bản major mới chỉ được liệt kê, không tự cài,** vì có thể làm hỏng hệ thống. Đọc release notes trước, rồi thêm
  `--major`.
- **`git revert` không hoàn tác được hết.** K3s, database và các gói `apt` vẫn ở phiên bản mới.
- Trước lần chạy đầu tiên, K3s, Helm, database và các gói `apt` trên server vẫn giữ nguyên phiên bản.
- Máy chạy lệnh cần có Python 3.9 trở lên, Git và Terraform.

Không bao gồm:
- Máy Proxmox: dùng trang web của nó, vì có thể phải khởi động lại.
- PostgreSQL 18 và SQL Server 2025: phải tự chuyển đổi data.
- Thư viện bên trong ứng dụng: thuộc về repo của từng ứng dụng.

## Địa chỉ và đăng nhập

Từ internet, các trang quản trị cần có [Cloudflare Access](setup.vi.md#mở-các-trang-quản-trị). Trong mạng ở nhà thì dùng các địa
chỉ sau:

| | Địa chỉ | Đăng nhập |
|---|---|---|
| Proxmox | https://192.168.2.100:8006 | `root` |
| ArgoCD | http://argocd.vfriends.info, sau khi thêm `192.168.2.120 argocd.vfriends.info` vào file hosts trên máy của bạn | `admin`, mật khẩu lấy bằng lệnh bên dưới |
| Grafana | http://192.168.2.200:4080 | `admin`, mật khẩu `GRAFANA_ADMIN_PASSWORD` (chưa đặt thì là `admin`) |
| Prometheus | http://192.168.2.200:9090 | Không cần |
| Các máy | SSH vào địa chỉ trong trang [kiến trúc](architecture.vi.md#các-máy) | `LXC_USER`, bằng SSH key hoặc `LXC_PASSWORD` |

Mật khẩu ArgoCD ban đầu, chạy trên `k3s-master`:
```bash
sudo k3s kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
```

## Xem bên trong K3s

Trên `k3s-master` dùng được ngay `sudo k3s kubectl`. Muốn dùng `kubectl` trên `github-runner`, chạy bằng user `runner`:
```bash
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
echo "export KUBECONFIG=~/.kube/k3s.yaml" >> ~/.bashrc   # Ansible writes this file
source ~/.bashrc

kubectl get pods -A
kubectl get ingress -A
```

## Kiểm tra tunnel

Trên `github-runner`, bằng root. Còn một connector thứ hai chạy trong K3s.
```bash
systemctl status cloudflared
journalctl -u cloudflared -n 50
cat /etc/cloudflared/config.yml
```

## Log và ổ SSD

Log hệ thống chiếm phần lớn lượng ghi xuống SSD, nên được giữ trong RAM:

| Máy | Log nằm ở đâu | Mất khi |
|---|---|---|
| Các máy của repo này | Chỉ trong RAM, tối đa 50 MB mỗi máy | Máy khởi động lại |
| Máy Proxmox | Trong RAM, [log2ram](https://github.com/azlux/log2ram) ghi xuống SSD lúc 23:55 mỗi ngày | Mất điện: mất phần từ 23:55 hôm trước |

Database, backup và số liệu của Prometheus vẫn ghi ngay xuống SSD. `log2ram` được cài bằng tay, với `SIZE=256M` trong
`/etc/log2ram.conf`. Muốn ghi log xuống ngay, ví dụ trước khi rút điện: `systemctl reload log2ram`

## Dựng lại một máy

Dành cho container hỏng không sửa được, ở đây là `k3s-master`. Mọi thứ trên máy đó sẽ mất. K3s được dựng lại từ repo này.

**Riêng `database`:** backup mỗi đêm nằm ngay trên máy đó. Nếu chưa có [bản sao ở nơi khác](backup.md#off-site-copies),
hãy copy `/var/backups/infra` sang máy khác trước. Dựng xong thì [khôi phục](backup.md#restore).

1. Trên máy Proxmox:
   ```bash
   pct stop 120 && pct destroy 120
   ```
2. Trên `github-runner`, cho Terraform quên container này đi. Tên các module nằm trong
   [main.tf](../terraform/environments/prod/main.tf):
   ```bash
   terraform state rm -state=/opt/terraform/state/prod/terraform.tfstate module.k3s_master
   ```
   Nếu ở đó chưa cài Terraform:
   ```bash
   curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
   echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com trixie main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
   sudo apt update && sudo apt install -y terraform
   ```
3. Actions → Infrastructure CD → Run workflow, trên nhánh phiên bản.
