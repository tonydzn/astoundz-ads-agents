#!/usr/bin/env bash
# First-time hardening for a fresh Ubuntu 24.04 LTS server. Run as root once:  bash setup-server.sh <admin-user>
# Read it before running. It installs Docker, a firewall (22/80/443 only), fail2ban and automatic security updates.
set -euo pipefail
ADMIN="${1:?usage: setup-server.sh <admin-user>}"

apt-get update && apt-get -y upgrade
apt-get install -y ca-certificates curl git ufw fail2ban unattended-upgrades restic

# Admin user with sudo, SSH keys copied from root
id "$ADMIN" >/dev/null 2>&1 || adduser --disabled-password --gecos "" "$ADMIN"
usermod -aG sudo "$ADMIN"
mkdir -p /home/$ADMIN/.ssh && cp /root/.ssh/authorized_keys /home/$ADMIN/.ssh/ && chown -R $ADMIN:$ADMIN /home/$ADMIN/.ssh && chmod 700 /home/$ADMIN/.ssh

# SSH: keys only, no root login
sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/; s/^#\?PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
systemctl restart ssh

# Firewall
ufw default deny incoming && ufw default allow outgoing
ufw allow 22/tcp && ufw allow 80/tcp && ufw allow 443/tcp
ufw --force enable

# Automatic security updates + fail2ban
dpkg-reconfigure -f noninteractive unattended-upgrades
systemctl enable --now fail2ban

# Docker (official repository)
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" > /etc/apt/sources.list.d/docker.list
apt-get update && apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
usermod -aG docker "$ADMIN"

# Docker log rotation
cat > /etc/docker/daemon.json <<'JSON'
{ "log-driver": "json-file", "log-opts": { "max-size": "20m", "max-file": "5" } }
JSON
systemctl restart docker

timedatectl set-timezone America/Chicago
echo "Done. Log in again as $ADMIN (ssh $ADMIN@<server>) and follow deploy/README.md."
