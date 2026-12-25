# Dev has its own machines, built with the same modules as prod. See docs/dev.md.
terraform {
  backend "local" {
    path = "/opt/terraform/state/dev/terraform.tfstate"
  }
}

locals {
  # Not the prod password, so that somebody who gets into dev does not learn it.
  # ansible/inventories/dev/hosts.yml calculates the same value.
  password = sha256("dev:${var.lxc_password}")
}

module "database" {
  source    = "../../modules/lxc"
  node_name = var.node_name
  vmid      = 210
  hostname  = "database-dev"
  cores     = 2
  memory    = 3072 # SQL Server needs at least 2 GB
  disk_size = 30
  ip        = "192.168.2.210"
  gateway   = var.gateway
  bridge    = var.bridge

  # Root in this container is not root on the Proxmox host, unlike in prod. See docs/migration.md.
  unprivileged = true
  unconfined   = false

  pm_host      = var.pm_host
  pm_user      = var.pm_user
  pm_password  = var.pm_password
  lxc_user     = var.lxc_user
  lxc_password = local.password
  lxc_ssh_key  = var.lxc_ssh_key
}

module "k3s_master" {
  source    = "../../modules/vm"
  node_name = var.node_name
  vmid      = 220
  vms = {
    k3s-dev = { ip = "192.168.2.220", id = 0 }
  }
  template_id = 9000 # docs/extend.md
  cores       = 2
  memory      = 3072
  disk_size   = 30
  gateway     = var.gateway
  bridge      = var.bridge

  vm_user     = var.lxc_user
  vm_password = local.password
  vm_ssh_keys = [var.lxc_ssh_key]
}
