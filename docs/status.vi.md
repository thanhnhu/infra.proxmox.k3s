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
2. Chạy thử nút *Release*. Tới giờ SHA của image vẫn được ghi tay vào `helm/values`.
3. Làm danh sách [Nên làm thêm](../README.vi.md#nên-làm-thêm).
4. APK của local.friends đã ký, tải được ở https://vfriends.info/downloads/localfriends.apk. Còn thiếu: thông báo đẩy (cần
   Firebase), đăng nhập Google và Facebook trong app, và iOS (cần Apple Developer). Xem `docs/mobile.vi.md` của repo đó.

Sau lần review cuối ngày 28/12/2026, cả hai app đã được sửa về quyền truy cập, thông tin cá nhân, đăng nhập và có test tự động
chạy trước khi build image. Hai repo public (repo này và GiveAndTake) chặn xoá và force push các nhánh phiên bản, và workflow
của người ngoài phải được duyệt. Dependabot mở pull request mỗi tháng, chỉ cho bản nâng cấp nhỏ. Quyết định của chủ repo, đừng
"sửa" lại:

- GiveAndTake: quyền với tin nhắn và ảnh của bài đăng giữ như hiện tại.
- local.friends: chỉ chủ hành trình và quản trị viên sửa được hành trình. Quyền của guider với đặt chỗ giữ như hiện tại. Tìm
  kiếm bị lỗi thì trả về danh sách rỗng, lỗi nằm trong log.

Để lại, vì là việc lớn riêng: nâng cấp Angular 18 của local.friends (phần lớn cảnh báo `npm audit` còn lại nằm ở đó), và trang
Dashboard, Tin nhắn của web local.friends, đang ẩn vì chưa có API.

## Chưa thử trên hệ thống thật

Đã chạy thật ngày 28/12/2026: build image, Terraform, Ansible, ArgoCD, backup trên `database`, dựng lại hai container và nâng
cấp dữ liệu thật. Lỗi tìm được và đã sửa: role `prometheus` không xoá được user cũ khi `node_exporter` cũ còn chạy, và
database mới của local.friends thiếu stored procedure (WebApi giờ tự tạo). Các phần
sau chưa từng chạy thật:

- Workflow Release.
- Cài mới từ một máy Proxmox trống, gồm cả `github-runner`.
- Cloudflare Access.
- Đăng nhập Apple, gửi mail, ảnh đại diện và thông báo đẩy với tài khoản thật.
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
