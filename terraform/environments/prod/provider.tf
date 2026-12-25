terraform {
  required_version = ">= 1.5.0"

  required_providers {
    proxmox = {
      source = "bpg/proxmox"
      # 0.x minors ship breaking changes: read the release notes, then bump this and the lock file together.
      version = "~> 0.127.0"
    }
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }
}


provider "proxmox" {
  insecure = true
  endpoint = var.pm_api_url
  username = var.pm_user
  password = var.pm_password
  #pm_api_token_id     = "terraform@pve!terraform-token"
  #pm_api_token_secret = var.pm_api_token_secret
}