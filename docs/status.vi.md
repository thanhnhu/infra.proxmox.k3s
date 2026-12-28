# Tình trạng hiện tại

[Tất cả các trang](../README.vi.md)

Cập nhật: 28/12/2026. Trang này chỉ có tiếng Việt. Làm xong việc gì thì sửa trang này trong cùng commit.

## Đang ở đâu

Cả ba repo có cùng cách đặt nhánh. Prod vẫn chạy `1.0.0`, chưa có pull request nào.

| Repo | `1.0.0` | `2.0.0` |
|---|---|---|
| infra.proxmox.k3s | `master` lúc 28/12/2026 | `feature/dev`, cộng phần chạy các service mới của local.friends |
| local.friends | `master` lúc 28/12/2026 | `feature/microservices` và `feature/mobile` gộp lại, .NET 10, không còn secret trong code |
| GiveAndTake | `master` lúc 28/12/2026 | Node 24. Chưa có microservices và mobile, vì repo này không có hai nhánh đó |

Đã làm những gì trong repo này và vì sao: [Thay đổi](changes.vi.md).

## Việc tiếp theo

1. Tạo pull request từ `2.0.0` vào `master` trong cả ba repo, chờ các bước kiểm tra xanh.
2. Làm theo [Cập nhật server đang chạy](../README.vi.md#cập-nhật-server-đang-chạy). Thêm secret và backup phải xong **trước
   khi merge**. Merge local.friends trước, repo này sau.
3. Làm danh sách [Nên làm thêm](../README.vi.md#nên-làm-thêm).
4. Quyết định có làm microservices và mobile cho GiveAndTake không. Phải viết mới từ đầu.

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
| Môi trường dev | [Dev](dev.vi.md). Chưa kiểm tra máy Proxmox còn đủ 6 GB RAM trống không |
| K3s worker, Semaphore | [Mở rộng](extend.vi.md) |

## Cần nhớ

- `versions.yml` cố ý giữ phiên bản cũ hoặc để trống, để lần merge đầu không nâng cấp gì lớn. Nâng cấp sau bằng
  `scripts/upgrade.py`.
- local.friends 2.0.0 và hạ tầng 2.0.0 phải đi cùng nhau: bản mới cần `LF_JWT_KEY`, RabbitMQ và đường dẫn tới `identity`.
- `k3s-master` có 4 GB RAM. Ba pod mới dùng thêm khoảng 250 MB khi rảnh.
- Mail được gửi qua RabbitMQ. RabbitMQ sập thì mất mail trong lúc đó, trang web vẫn chạy.
