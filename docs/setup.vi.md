# Hoàn thiện cài đặt

[English](setup.md) | Tiếng Việt | [Tất cả các trang](../README.vi.md)

Làm xong các bước trong [README](../README.vi.md#deploy) là các ứng dụng đã chạy. Các phần dưới đây là tuỳ chọn, nhưng nên làm.

- [Các secret nên có](#các-secret-nên-có)
- [Mở các trang quản trị](#mở-các-trang-quản-trị)
- [Cài đặt Grafana](#cài-đặt-grafana)

## Các secret nên có

Mỗi secret bịt một lỗ hổng. Thêm xong thì chạy deploy: Actions → Infrastructure CD → Run workflow.

| Secret | Tác dụng |
|---|---|
| `CF_ACCESS_TEAM_NAME`, `CF_ACCESS_AUD` | Mở các trang quản trị, có đăng nhập phía trước. [Cách làm](#mở-các-trang-quản-trị) |
| `BACKUP_S3_*`, `BACKUP_ENCRYPTION_PASSWORD` | Lưu backup ở nơi khác. [Cách làm](backup.md#off-site-copies) |
| `ARGOCD_REPO_SSH_KEY` | Nửa private của deploy key chỉ đọc cho repo này. ArgoCD dùng thay cho `GH_TOKEN` |
| `GT_APP_DB_PASS` | GiveAndTake đăng nhập PostgreSQL bằng user `giveandtake_app`, chỉ sở hữu database của chính nó |
| `LF_APP_DB_PASS` | local.friends đăng nhập SQL Server bằng user `localfriends_app`, chỉ sở hữu database của chính nó. Ít nhất 8 ký tự, có chữ hoa, chữ thường và số. User này được tạo tự động |
| `LF_GOOGLE_IOS_CLIENT_ID`, `LF_APPLE_CLIENT_ID` | Đăng nhập bằng Google và Apple trong ứng dụng iOS. Giá trị thứ hai là bundle identifier của ứng dụng |
| `LF_FIREBASE_CREDENTIALS_JSON` | Thông báo đẩy của ứng dụng mobile: file JSON của service account trong Firebase |
| `LXC_SSH_KEY`, `LXC_SSH_PRIVATE_KEY` | Nửa public và nửa private của cùng một key. Ansible dùng key này, và đăng nhập SSH bằng mật khẩu bị tắt |
| `GRAFANA_ADMIN_PASSWORD` | Thay cho `admin`/`admin` |
| `ALERT_EMAIL_TO` | Người nhận cảnh báo. Mặc định: `LF_EMAIL_USERNAME` |
| `DB_ADMIN_CIDRS` | Các máy được vào thẳng database, ví dụ `192.168.2.50,192.168.2.51` |
| `LF_EMAIL_HOST`, `LF_EMAIL_PORT`, `LF_EMAIL_FROM`, `GT_EMAIL_HOST`, `GT_EMAIL_PORT`, `GT_EMAIL_FROM` | Chỉ cần khi không gửi mail qua Gmail |

Tạo cả hai cặp key bằng `ssh-keygen -t ed25519 -N '' -f <file>`. Dán toàn bộ file private, gồm cả dòng đầu và dòng cuối.
Deploy key thì thêm ở Settings → Deploy keys, không cấp quyền ghi.

**Link tải ứng dụng mobile** của local.friends không phải secret. Điền vào `MobileApp__AndroidApkUrl`,
`MobileApp__AndroidStoreUrl` và `MobileApp__IosStoreUrl` trong
[localfriends.yaml](../helm/values/localfriends.yaml) rồi push lên nhánh phiên bản. Footer của trang web hiện các link đã điền.
Workflow *Mobile Build* của local.friends build file APK và đăng ở
`https://github.com/thanhnhu/infra.proxmox.k3s/releases/download/mobile-2.0.0/localfriends.apk`. Các secret cần cho việc này
nằm trong `docs/mobile.vi.md` của repo đó.

## Mở các trang quản trị

Các trang quản trị và ba trang dev trả về 403 khi truy cập từ internet cho tới khi làm xong bước này. Trong mạng ở nhà thì
không cần, xem [Địa chỉ và đăng nhập](operations.vi.md#địa-chỉ-và-đăng-nhập).

1. Trong trang quản lý Cloudflare, mở Zero Trust. Gói miễn phí là đủ. Team name là phần đầu của
   `<team>.cloudflareaccess.com` → secret `CF_ACCESS_TEAM_NAME`.
2. Access controls → Applications → Create new application → Self-hosted and private. Thêm `pve`,
   `prometheus`, `grafana`, `argocd`, `semaphore`, `dev`, `dev-give` và `argocd-dev`, đều thuộc
   `vfriends.info`, vào cùng một application này.
3. Policy: Allow → Emails → địa chỉ email của bạn.
4. Tạo xong, vào Edit → Additional settings → copy *Application Audience (AUD) Tag* → secret `CF_ACCESS_AUD`.
5. Chạy deploy.

**Nếu tunnel được quản lý trên trang Cloudflare**, Cloudflare gửi các địa chỉ của riêng nó, còn cấu hình trong repo này bị bỏ
qua, kể cả phần trả về 403. Đó là khi Zero Trust → Networks → Tunnels có mục *Public hostnames* cho tunnel này. Application ở
trên vẫn bảo vệ được, vì Cloudflare kiểm tra trước khi vào tunnel. Hãy xoá ở đó mọi trang quản trị không cần dùng.

## Cài đặt Grafana

1. [Đăng nhập](operations.vi.md#địa-chỉ-và-đăng-nhập).
2. Connections → Data sources → Add data source → Prometheus. Server URL: `http://localhost:9090`.
3. Dashboards → New → Import → ID `1860` → Load → chọn data source này → Import.
