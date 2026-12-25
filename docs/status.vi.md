# Tình trạng hiện tại

[Tất cả các trang](../README.vi.md)

Cập nhật: 25/12/2026. Trang này chỉ có tiếng Việt. Làm xong việc gì thì sửa trang này trong cùng commit.

## Đang ở đâu

- Toàn bộ thay đổi nằm trên nhánh `feature/dev`. Chưa có pull request, chưa merge vào `master`, nên prod vẫn chạy bản cũ.
- Đã làm những gì và vì sao: [Thay đổi](changes.vi.md).

## Việc tiếp theo

1. Tạo pull request từ `feature/dev` vào `master`, chờ các bước kiểm tra xanh.
2. Làm theo [Cập nhật server đang chạy](../README.vi.md#cập-nhật-server-đang-chạy). Thêm secret và backup phải xong **trước
   khi merge**, vì merge là prod được deploy ngay.
3. Làm danh sách [Nên làm thêm](../README.vi.md#nên-làm-thêm).

## Chưa thử trên hệ thống thật

Đã chạy thử toàn bộ playbook trên [máy ảo test](testing.md), nhưng các phần sau chưa từng chạy thật:

- Các workflow trên GitHub Actions, gồm cả bước Release tìm image mới nhất trên GitHub.
- Terraform và Ansible trên máy Proxmox thật, và việc cài mới từ một máy Proxmox trống.
- Cloudflare Access và tunnel.
- Hai ứng dụng thật với thiết lập pod mới (không có token Kubernetes, không thể nâng quyền).
- Lệnh `vzdump` và `pct restore` trong README.

## Đã chuẩn bị nhưng đang tắt

| Phần | Cách bật |
|---|---|
| Môi trường dev | [Dev](dev.vi.md). Chưa kiểm tra máy Proxmox còn đủ 6 GB RAM trống không |
| K3s worker, Semaphore | [Mở rộng](extend.vi.md) |

## Cần nhớ

- `versions.yml` cố ý giữ phiên bản cũ hoặc để trống, để lần merge đầu không nâng cấp gì lớn. Nâng cấp sau bằng
  `scripts/upgrade.py`.
- Hai repo ứng dụng chưa bị sửa gì. Các việc cần làm trong local.friends nằm ở [Nên làm thêm](../README.vi.md#nên-làm-thêm).
- Các đường dẫn `/api/v1/...` của local.friends chỉ có trên nhánh `feature/mobile`, nên prod trả về 404 là bình thường.
