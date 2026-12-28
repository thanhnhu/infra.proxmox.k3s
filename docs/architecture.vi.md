# Kiến trúc

[English](architecture.md) | Tiếng Việt | [Tất cả các trang](../README.vi.md)

## Các máy

Tất cả chạy trên một máy Proxmox, 192.168.2.100.

| Máy | Địa chỉ | Cấu hình | Chạy gì |
|---|---|---|---|
| `github-runner` | 192.168.2.200 | 2 core, 2 GB RAM, ổ 20 GB | GitHub runner, Cloudflare Tunnel, Prometheus, Alertmanager, Grafana |
| `database` | 192.168.2.110 | 2 core, 3 GB RAM, ổ 32 GB | PostgreSQL và SQL Server, trong Docker |
| `k3s-master` | 192.168.2.120 | 4 core, 4 GB RAM, ổ 30 GB | K3s với Traefik, ArgoCD, các ứng dụng, connector thứ hai của tunnel |
| `k3s-worker`, đang tắt | 192.168.2.121 | 2 core, 2 GB RAM, ổ 15 GB | Thêm ứng dụng. [Cách bật](extend.vi.md#thêm-server) |
| `database-dev`, chưa dựng | 192.168.2.210 | 2 core, 3 GB RAM, ổ 30 GB | Database của dev |
| `k3s-dev`, chưa dựng | 192.168.2.220 | 2 core, 3 GB RAM, ổ 30 GB | K3s, ArgoCD và các ứng dụng của dev |

`k3s-dev` là máy ảo, các máy còn lại là LXC container. `github-runner` được tạo bằng tay, các máy khác do Terraform tạo.

## Người dùng truy cập ứng dụng thế nào

```mermaid
flowchart LR
  V["Người dùng"] --> CF["Cloudflare"]
  CF --> T1["Tunnel connector<br>github-runner"]
  CF --> T2["Tunnel connector<br>K3s"]
  T1 --> TR["Traefik<br>K3s"]
  T2 --> TR
  TR --> FE["Frontend"]
  TR --> BE["Backend"]
  BE --> DB[(database)]
```

Bên trong K3s, local.friends có nhiều service hơn GiveAndTake:

```mermaid
flowchart LR
  TR["Traefik"] -->|/| FE["frontend"]
  TR -->|/api| BE["backend"]
  TR -->|/api/v1/account| ID["identity<br>tài khoản, đăng nhập"]
  BE --> MQ["rabbitmq"]
  ID --> MQ
  MQ --> NO["notification<br>gửi mail"]
  BE --> DB[(SQL Server)]
  ID --> DB
```

- `backend` và `identity` dùng chung một database và một JWT key. Chỉ `backend` thay đổi cấu trúc bảng, lúc nó khởi động.
- `rabbitmq` chỉ chuyển yêu cầu gửi mail, và không lưu gì xuống ổ đĩa. Khi nó sập, trang web vẫn chạy, chỉ mất các mail
  trong lúc đó.

- Router không cần mở cổng nào. Connector chủ động kết nối tới Cloudflare, không phải ngược lại.
- Có hai connector, nên `github-runner` sập thì các trang web vẫn chạy.
- Các trang quản trị đi chung tunnel này, nhưng connector từ chối mọi request chưa qua
  [Cloudflare Access](setup.vi.md#mở-các-trang-quản-trị).
- Cổng database chỉ nhận kết nối từ các máy K3s, chính máy `database` và `DB_ADMIN_CIDRS`.

## Một thay đổi được deploy thế nào

```mermaid
flowchart LR
  subgraph infra["Hạ tầng"]
    P["Push lên nhánh<br>trong PROD_VERSION"] --> CD["infra-cd.yml<br>github-runner"]
    CD --> TF["Terraform"] --> PVE["Proxmox:<br>các máy"]
    CD --> AN["Ansible"] --> SW["Phần mềm<br>trên các máy"]
  end
  subgraph apps["Ứng dụng"]
    A["Push lên nhánh phiên bản<br>của ứng dụng"] --> I["Image trên ghcr.io"]
    I --> R["release.yml"] --> H["Phiên bản trong<br>helm/values"] --> AR["ArgoCD"] --> K["K3s"]
  end
```

- **Hạ tầng:** Terraform tạo hoặc sửa các máy trước, sau đó Ansible cài và cấu hình phần mềm.
- **Ứng dụng:** Release ghi đúng phiên bản image vào repo này. ArgoCD nhận ra trong khoảng 3 phút.
- **Secret** nằm trong GitHub Secrets. Ansible chuyển chúng vào K3s và database.
- **Phiên bản:** mỗi phiên bản là một nhánh cùng tên trong cả ba repo. `PROD_VERSION` cho biết prod chạy nhánh nào. Chuẩn
  bị bản mới trên nhánh riêng thì không đụng tới prod.
- **Dev** hoạt động y như vậy, từ nhánh `dev`. Xem [Dev](dev.vi.md).

## Giám sát và backup

- Prometheus theo dõi mọi máy của prod và máy Proxmox. Alertmanager gửi mail khi máy hoặc dịch vụ bị sập, ổ đĩa hoặc RAM
  sắp đầy, hoặc backup quá cũ.
- `database` và `github-runner` backup mỗi đêm. Xem [Backup và khôi phục](backup.md) (tiếng Anh).

## Các giới hạn đã biết

- Chỉ có một máy Proxmox: máy này sập là tất cả sập.
- Các container của prod là privileged. Ai chiếm được một container thì gần như chiếm được cả máy Proxmox.
  [Kế hoạch thay đổi](migration.md) (tiếng Anh)
- Dev và prod dùng chung máy Proxmox và GitHub runner.

## Các thư mục

| Thư mục | Bên trong có gì |
|---|---|
| [terraform](../terraform) | Các máy: `environments/prod`, `environments/dev`, và các module cả hai cùng dùng |
| [ansible](../ansible) | Những gì được cài trên các máy. Phiên bản: [versions.yml](../ansible/group_vars/all/versions.yml) |
| [helm](../helm) | Cách các ứng dụng chạy trong K3s. ArgoCD đọc thư mục này |
| [.github/workflows](../.github/workflows) | `infra-cd` để deploy, `infra-ci` kiểm tra pull request, `release` phát hành ứng dụng |
| [scripts](../scripts) | `upgrade.py`, dùng để [nâng cấp tất cả](operations.vi.md#nâng-cấp-tất-cả) |
| [docs](.) | Các trang này |
