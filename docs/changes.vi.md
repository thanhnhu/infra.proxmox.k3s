# Đã thay đổi gì và vì sao

[English](changes.md) | Tiếng Việt | [Tất cả các trang](../README.vi.md)

- [Bảo mật](#bảo-mật)
- [Độ ổn định](#độ-ổn-định)
- [Bảo trì](#bảo-trì)
- [File đã xoá](#file-đã-xoá)

## Bảo mật

| Thay đổi | Vì sao |
|---|---|
| Các trang quản trị (Proxmox, ArgoCD, Grafana...) trả về 403 khi truy cập từ internet, cho tới khi cài Cloudflare Access | Trước đây ai cũng mở được trang đăng nhập |
| Chỉ K3s, runner và `DB_ADMIN_CIDRS` vào được cổng database | Trước đây cả mạng nội bộ đều vào được |
| Secret được truyền cho Ansible qua biến môi trường | Khi nằm trên dòng lệnh, secret có `$`, dấu nháy hoặc dấu cách sẽ bị hỏng |
| Tuỳ chọn: SSH key, user PostgreSQL riêng, deploy key chỉ đọc cho ArgoCD | Lộ một mật khẩu không còn mở được mọi thứ |
| Ứng dụng không được cấp token Kubernetes và không thể nâng quyền | Ứng dụng không cần tới, và kẻ chiếm được ứng dụng sẽ khó đi xa hơn |
| local.friends: JWT key và mật khẩu quản trị lấy từ GitHub Secrets | Trước đây nằm trong code. Ai đọc được code là đăng nhập được bằng tài khoản của bất kỳ ai |
| Tuỳ chọn: local.friends có user SQL Server riêng | Trước đây dùng `sa`, user có toàn quyền trên cả server |
| `notification` của local.friends chỉ nhận secret của mail và RabbitMQ | Nó không cần database và JWT key |
| GitHub Actions được ghim theo commit | Tag có thể bị trỏ sang code khác, mà runner thì giữ mọi secret |

## Độ ổn định

| Thay đổi | Vì sao |
|---|---|
| Backup mỗi đêm, chủ nhật khôi phục thử, có thể thêm bản sao mã hoá ở nơi khác | Trước đây không có backup. Hỏng ổ đĩa là mất hết data |
| Gửi mail khi máy hoặc dịch vụ bị sập, đầy ổ đĩa hoặc RAM, backup quá cũ | Trước đây phải tự vào xem mới biết có lỗi |
| Thêm một tunnel connector thứ hai trong K3s | Trước đây runner sập là các trang web sập theo |
| Bản mới phải chạy được thì bản cũ mới dừng | Trước đây bản lỗi vẫn thay thế bản đang chạy, và mỗi lần phát hành lại rớt request |
| Dev có server và database riêng, sẵn sàng để dựng. Khi đó prod chỉ nhận những gì đã chạy trên dev | Trước đây bản mới của ứng dụng, K3s và database đến thẳng người dùng thật |
| Image được ghim theo commit bằng [release.yml](../.github/workflows/release.yml) | Với `latest`, không biết đang chạy bản nào và không quay lại được |

## Bảo trì

| Thay đổi | Vì sao |
|---|---|
| Mọi phiên bản nằm trong một file, nâng cấp bằng một lệnh | Trước đây nằm rải rác nhiều file hoặc không cố định, nên hai lần chạy có thể cài ra hai kết quả khác nhau |
| Dùng chung một Helm chart, [web-app](../helm/charts/web-app) | Hai bản gần giống hệt nhau, sửa gì cũng phải sửa hai lần |
| [infra-ci.yml](../.github/workflows/infra-ci.yml) kiểm tra Terraform, Helm và Ansible | Trước đây tới lúc deploy mới lộ lỗi |
| Thay đổi trong `helm/` không còn kích hoạt deploy toàn bộ | ArgoCD tự nhận các thay đổi này |
| `web-app` chạy được thêm service khác của cùng ứng dụng, và RabbitMQ | local.friends 2.0.0 tách thành `backend`, `identity` và `notification` |
| Ứng dụng có thể có chart riêng, và có thể bật thêm một K3s worker | Trước đây không thêm được ứng dụng kiểu khác, hoặc nhiều ứng dụng hơn sức một máy |
| Prod và dev dùng chung Terraform module, Ansible role và Helm chart | Hai bản riêng sẽ lệch nhau dần, khi đó thử trên dev không nói lên được gì nhiều về prod |
| README được tách thành nhiều trang, hướng dẫn cài đặt được sửa lại | Trước đây quá dài. Phần hướng dẫn thiếu bước tạo tunnel, và có những bước Ansible và Terraform đã tự làm |

## File đã xoá

| File | Vì sao |
|---|---|
| `helm/charts/app-giveandtake/`, `helm/charts/app-localfriends/` | Thay bằng chart chung [web-app](../helm/charts/web-app). Phần riêng của mỗi ứng dụng nằm trong [helm/values](../helm/values) |
| `app-giveandtake.yml.j2`, `app-localfriends.yml.j2` của ArgoCD | Một template [app.yml.j2](../ansible/roles/argocd/templates/app.yml.j2) tạo ra cả hai |
| `infra-prod-cd.yml`, `infra-dev-cd.yml` | Gộp thành [infra-cd.yml](../.github/workflows/infra-cd.yml), chọn prod hay dev theo nhánh |
| `infra-prod-ci.yml`, `infra-dev-ci.yml` | Gộp thành [infra-ci.yml](../.github/workflows/infra-ci.yml) |
| `ansible/group_vars/all.yml` | Chuyển sang [all/main.yml](../ansible/group_vars/all/main.yml), nằm cạnh file phiên bản |
| `ansible/roles/k3s_deploy/` | Đã tắt sẵn từ trước. ArgoCD deploy các ứng dụng |
| `semaphore/` | Không có gì dùng tới. [Role semaphore](../ansible/roles/semaphore) mới là phần cài Semaphore |
| `ansible/roles/rancher/`, và container của nó trong Terraform | Đã tắt sẵn từ trước. ArgoCD và `kubectl` là đủ cho quy mô này |
| `helm/releases/rancher.yml`, `helm/values/dev.yml`, `helm/values/prod.yml`, `terraform.tfvars` của dev | File trống hoặc không có gì dùng tới |
