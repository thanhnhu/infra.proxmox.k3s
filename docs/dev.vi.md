# Dev

[English](dev.md) | Tiếng Việt | [Tất cả các trang](../README.vi.md)

Mọi thứ đã cấu hình sẵn, nhưng chưa có gì được dựng cho tới khi đặt biến `DEV_ENABLED`. Trước đó, push lên `dev` không
có tác dụng gì.

## Dựng dev

1. Trên máy Proxmox, kiểm tra còn trống 6 GB RAM và 60 GB ổ đĩa: `free -h && pvesm status`. Nếu không đủ thì đừng làm
   tiếp, vì prod cũng sẽ bị ảnh hưởng.
2. Kiểm tra 192.168.2.210 và 192.168.2.220 chưa ai dùng và nằm ngoài dải DHCP của router. VM id 210 và 220 cũng phải
   còn trống.
3. Tạo [VM template 9000](extend.vi.md#tạo-vm-template).
4. Đặt secret `LXC_SSH_KEY` và `LXC_SSH_PRIVATE_KEY`, vì VM không cho đăng nhập SSH bằng mật khẩu. Dev không cần thêm
   secret nào khác: mật khẩu của dev được tính ra từ mật khẩu của prod.
5. Settings → Secrets and variables → Actions → Variables → New repository variable `DEV_ENABLED` = `true`.
6. Tạo nhánh. Lần deploy đầu tiên sẽ bắt đầu từ đây:
   ```bash
   git switch 2.0.0 && git pull # phiên bản trong PROD_VERSION
   git switch -c dev && git push -u origin dev
   ```
   Nếu không thấy chạy, vào tab Actions chạy tay Infrastructure CD trên nhánh `dev`.
7. Nếu DNS của `vfriends.info` không có bản ghi `*`, thêm `dev`, `dev-give` và `argocd-dev` trong trang quản lý
   Cloudflare, trỏ cùng chỗ với `give`. Thêm cả ba tên vào
   [Cloudflare Access](setup.vi.md#mở-các-trang-quản-trị).
8. Cho phép `https://dev.vfriends.info` trong trang quản lý ứng dụng của Facebook và Google. Nếu bỏ qua, chỉ đăng nhập
   bằng hai bên này trên dev là bị lỗi.

Mật khẩu của user `admin` trên cả hai máy dev: `printf 'dev:%s' '<LXC_PASSWORD>' | sha256sum`

## Làm việc với dev

Push thay đổi hạ tầng lên `dev`, kiểm tra trên dev, rồi merge `dev` vào nhánh phiên bản bằng merge commit bình thường. Nếu
squash merge thì về sau hai nhánh sẽ bị conflict.

Dev khác prod ở chỗ:
- Không bao giờ gửi mail. Phiên đăng nhập trên dev không dùng được ở prod.
- Database lúc đầu trống, và chỉ được backup ngay trên máy của nó.
- GiveAndTake giữ ảnh upload trong pod cho tới lần phát hành tiếp theo. Ảnh đại diện và thông báo đẩy
  của local.friends không hoạt động.
- Không có giám sát và cảnh báo.
- K3s chạy trong VM, còn container database là unprivileged. Cách này an toàn hơn prod hiện tại, và là bước chạy thử cho
  [kế hoạch chuyển prod sang như vậy](migration.md).

Phần không tách riêng: cả hai chạy trên cùng một máy Proxmox và cùng một GitHub runner.

## Xoá dev

Xoá biến `DEV_ENABLED`, rồi chạy trên máy Proxmox. Lệnh này xoá luôn data của dev:
```bash
qm stop 220 && qm destroy 220
pct stop 210 && pct destroy 210
```
Trên `github-runner`, xoá `/opt/terraform/state/dev`.
