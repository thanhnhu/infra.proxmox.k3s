locals {
  # LXC_SSH_KEY must hold a public key. Anything else is ignored (see the check below).
  ssh_public_key = can(regex("^(ssh-|ecdsa-|sk-)", trimspace(var.lxc_ssh_key))) ? trimspace(var.lxc_ssh_key) : ""
}

check "lxc_ssh_key_is_public" {
  assert {
    condition     = var.lxc_ssh_key == "" || local.ssh_public_key != ""
    error_message = "LXC_SSH_KEY is not an OpenSSH public key, so it was not installed on ${var.hostname}."
  }
}

resource "proxmox_virtual_environment_container" "lxc" {
  node_name = var.node_name
  vm_id     = var.vmid
  started   = true

  # Changing this on an existing container forces a rebuild. See docs/migration.md.
  unprivileged = var.unprivileged

  features {
    nesting = true
    fuse    = true
    keyctl  = true
  }

  operating_system {
    template_file_id = var.template
    type             = "debian"
  }

  cpu {
    cores = var.cores
  }

  memory {
    dedicated = var.memory
    swap      = var.swap
  }

  disk {
    datastore_id = var.storage
    size         = var.disk_size
  }

  network_interface {
    name   = "eth0"
    bridge = var.bridge
  }

  lifecycle {
    prevent_destroy = true
    ignore_changes  = []
  }

  initialization {
    hostname = var.hostname

    ip_config {
      ipv4 {
        address = "${var.ip}/24"
        gateway = var.gateway
      }
    }

    dns {
      servers = ["8.8.8.8", "1.1.1.1"]
    }
  }
}

resource "null_resource" "create_user" {
  depends_on = [proxmox_virtual_environment_container.lxc]

  # Github Runner on Proxmox LXC
  connection {
    type     = "ssh"
    host     = var.pm_host
    user     = split("@", var.pm_user)[0] # if API User = 'root@pam'
    password = var.pm_password
    #private_key = file("~/.ssh/id_rsa")
    agent    = false
    insecure = true
    timeout  = "2m"
  }

  # Force re-run the provisioner "remote-exec" once update command
  triggers = {
    #script_hash = md5("apt-get update && apt-get install -y sudo")
    always = timestamp() # always run the provisioner "remote-exec"
  }

  # Github Runner on Proxmox LXC
  provisioner "remote-exec" {
    inline = [
      <<-EOT
        /usr/sbin/pct exec ${var.vmid} -- bash -c "
          set -e
          export DEBIAN_FRONTEND=noninteractive
          apt-get update && apt-get install -y sudo

          if ! id -u ${var.lxc_user} >/dev/null 2>&1; then
            adduser --disabled-password --gecos '' ${var.lxc_user}
          fi

          echo '${var.lxc_user}:${var.lxc_password}' | chpasswd
          usermod -aG sudo ${var.lxc_user}

          install -d -m 0700 /home/${var.lxc_user}/.ssh
          if [ -n '${local.ssh_public_key}' ]; then
            touch /home/${var.lxc_user}/.ssh/authorized_keys
            grep -qxF '${local.ssh_public_key}' /home/${var.lxc_user}/.ssh/authorized_keys ||
              echo '${local.ssh_public_key}' >> /home/${var.lxc_user}/.ssh/authorized_keys
            chmod 0600 /home/${var.lxc_user}/.ssh/authorized_keys
          fi
          chown -R ${var.lxc_user}:${var.lxc_user} /home/${var.lxc_user}/.ssh
        "
      EOT
    ]
  }
}

# Lets k3s and Docker run inside a privileged LXC, at the cost of isolation from the Proxmox host.
# Replacing this resource stops and starts the container, so keep its triggers unchanged.
resource "null_resource" "fix_apparmor" {
  count      = var.unconfined ? 1 : 0
  depends_on = [null_resource.create_user]

  # Github Runner on Proxmox LXC
  connection {
    type     = "ssh"
    host     = var.pm_host
    user     = split("@", var.pm_user)[0] # if API User = 'root@pam'
    password = var.pm_password
    #private_key = file("~/.ssh/id_rsa")
    agent    = false
    insecure = true
    timeout  = "2m"
  }

  triggers = {
    vmid = var.vmid
  }

  # Github Runner on Proxmox LXC
  provisioner "remote-exec" {
    inline = [
      <<-EOT
        sed -i '/lxc.apparmor.profile/d' /etc/pve/lxc/${var.vmid}.conf
        sed -i '/lxc.cap.drop/d' /etc/pve/lxc/${var.vmid}.conf
        echo 'lxc.apparmor.profile: unconfined' >> /etc/pve/lxc/${var.vmid}.conf
        echo 'lxc.cap.drop:' >> /etc/pve/lxc/${var.vmid}.conf
        pct stop ${var.vmid} && sleep 2
        pct start ${var.vmid}
      EOT
    ]
  }
}

# The resource gained a count; keep the existing instance instead of re-running it.
moved {
  from = null_resource.fix_apparmor
  to   = null_resource.fix_apparmor[0]
}
