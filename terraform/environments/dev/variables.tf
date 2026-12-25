variable "node_name" {
  type    = string
  default = "pve"
}

variable "gateway" {
  type    = string
  default = "192.168.2.1"
}

variable "bridge" {
  type    = string
  default = "vmbr0"
}

variable "pm_api_url" {
  type    = string
  default = "https://192.168.2.100:8006"
}

variable "pm_host" { type = string }
variable "pm_user" { type = string }
variable "pm_password" {
  type      = string
  sensitive = true
}

variable "lxc_user" {
  type = string
}

variable "lxc_password" {
  type      = string
  sensitive = true
}

variable "lxc_ssh_key" {
  description = "OpenSSH public key installed for lxc_user."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^(ssh-|ecdsa-|sk-)", trimspace(var.lxc_ssh_key)))
    error_message = "Dev needs the secrets LXC_SSH_KEY (public key) and LXC_SSH_PRIVATE_KEY: its VM refuses SSH passwords."
  }
}
