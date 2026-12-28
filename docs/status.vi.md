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

Thứ tự đã chọn: xoá `database` (110) và `k3s-master` (120) rồi dựng `2.0.0` từ đầu để tìm lỗi. Sau đó mới thử nâng cấp trên
dữ liệu có sẵn. Hai database đã được backup về máy của chủ repo ngày 28/12/2026, ngoài repo này.

1. Chờ image `2.0.0` build xong, xoá hai container, đặt `PROD_VERSION` = `2.0.0`, chạy Infrastructure CD.
2. Khôi phục hai bản backup để thử nâng cấp từ dữ liệu thật.
3. Làm danh sách [Nên làm thêm](../README.vi.md#nên-làm-thêm).
4. APK của local.friends được build bằng GitHub Actions, không cần Expo. Repo đó chưa có secret nào, nên APK mới chỉ để
   thử và chưa được đăng. Thêm secret theo `docs/mobile.vi.md` của repo đó rồi [điền link tải](setup.vi.md#các-secret-nên-có). iOS cần
   tài khoản Expo và Apple Developer.

## Chưa thử trên hệ thống thật

Đã chạy thử trên [máy ảo test](testing.md): toàn bộ playbook (bản trước khi thêm service mới), và local.friends 2.0.0 trong
K3s với secret và user SQL Server do Ansible tạo, gồm cả nâng cấp từ database của bản 1.0.0. Các phần sau chưa từng chạy thật:

- Các workflow trên GitHub Actions, gồm cả bước Release tìm image mới nhất trên GitHub.
- Terraform và Ansible trên máy Proxmox thật, và việc cài mới từ một máy Proxmox trống.
- Cloudflare Access và tunnel.
- ArgoCD deploy local.friends 2.0.0. Bản test dùng Helm trực tiếp.
- Database thật của local.friends. Bản test dùng database trống do bản 1.0.0 tạo ra.
- Đăng nhập Facebook, Google, Apple, gửi mail, ảnh đại diện và thông báo đẩy với tài khoản thật.
- Ứng dụng mobile trên điện thoại. Mới kiểm tra được kiểu dữ liệu và build bundle Android.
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
