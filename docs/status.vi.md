# Tình trạng hiện tại

[Tất cả các trang](../README.vi.md)

Cập nhật: 28/12/2026. Trang này chỉ có tiếng Việt. Làm xong việc gì thì sửa trang này trong cùng commit.

## Đang ở đâu

Cả ba repo có cùng cách đặt nhánh. Build và deploy chạy từ nhánh phiên bản, không merge vào `master`. Prod chạy nhánh ghi
trong biến `PROD_VERSION` của repo này.

| Repo | `1.0.0` | `2.0.0` |
|---|---|---|
| infra.proxmox.k3s | `master` lúc 28/12/2026 | `feature/dev`, cộng phần chạy các service mới của local.friends |
| local.friends | `master` lúc 28/12/2026 | `feature/microservices` và `feature/mobile` gộp lại, .NET 10, không còn secret trong code |
| GiveAndTake | `master` lúc 28/12/2026 | Node 24. Không làm microservices và mobile |

Đã làm những gì trong repo này và vì sao: [Thay đổi](changes.vi.md).

## Việc tiếp theo

Prod chạy `2.0.0` từ 28/12/2026, trên `database` (110) và `k3s-master` (120) dựng lại từ đầu. Sau đó dữ liệu thật của
`1.0.0` được khôi phục vào và nâng cấp thành công. Bản backup trước khi dựng lại nằm trên máy của chủ repo, ngoài repo này.

1. Đặt Cloudflare Access, và xem lại các địa chỉ của tunnel:
   [Mở các trang quản trị](setup.vi.md#mở-các-trang-quản-trị). Tunnel hiện do trang Cloudflare quản lý, nên cấu hình tunnel
   trong repo này chưa có tác dụng.
2. Đổi nhánh mặc định của repo này thành `2.0.0`, để có nút *Release*. Lần đầu, SHA của image được ghi tay vào `helm/values`.
3. Làm danh sách [Nên làm thêm](../README.vi.md#nên-làm-thêm).
4. APK của local.friends được build bằng GitHub Actions, không cần Expo. Repo đó chưa có secret nào, nên APK mới chỉ để
   thử và chưa được đăng. Thêm secret theo `docs/mobile.vi.md` của repo đó rồi
   [điền link tải](setup.vi.md#các-secret-nên-có). iOS cần tài khoản Expo và Apple Developer.

## Chưa thử trên hệ thống thật

Đã chạy thật ngày 28/12/2026: build image, Terraform, Ansible, ArgoCD, backup trên `database`, dựng lại hai container và nâng
cấp dữ liệu thật. Lỗi tìm được và đã sửa: role `prometheus` không xoá được user cũ khi `node_exporter` cũ còn chạy, và
database mới của local.friends thiếu stored procedure (WebApi giờ tự tạo). Các phần
sau chưa từng chạy thật:

- Workflow Release.
- Cài mới từ một máy Proxmox trống, gồm cả `github-runner`.
- Cloudflare Access.
- Đăng nhập Facebook, Google, Apple, gửi mail, ảnh đại diện và thông báo đẩy với tài khoản thật.
- Ứng dụng mobile trên điện thoại. Mới build được APK.
- Lệnh `vzdump` và `pct restore` trong README.

## Đã chuẩn bị nhưng đang tắt

| Phần | Cách bật |
|---|---|
| Môi trường dev | [Dev](dev.vi.md). VM id 210 và địa chỉ 192.168.2.210 đang bị container `game-server` chiếm, phải đổi trước |
| K3s worker, Semaphore | [Mở rộng](extend.vi.md) |

## Cần nhớ

- `versions.yml` cố ý giữ phiên bản cũ hoặc để trống, để lần merge đầu không nâng cấp gì lớn. Nâng cấp sau bằng
  `scripts/upgrade.py`.
- local.friends 2.0.0 và hạ tầng 2.0.0 phải đi cùng nhau: bản mới cần `LF_JWT_KEY`, RabbitMQ và đường dẫn tới `identity`.
- `k3s-master` có 4 GB RAM. Ba pod mới dùng thêm khoảng 250 MB khi rảnh.
- Mail được gửi qua RabbitMQ. RabbitMQ sập thì mất mail trong lúc đó, trang web vẫn chạy.
