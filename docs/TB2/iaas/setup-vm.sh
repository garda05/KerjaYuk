#!/usr/bin/env bash
# Setup VM K09 KerjaYuk (jalur IaaS TB2): swap 2 GB bila RAM kecil, Docker Engine + Compose,
# clone repository, .env, lalu `docker compose pull && docker compose up -d` memakai image Docker Hub.
#
# Pakai:   sudo bash setup-vm.sh
# Syarat:  compose.azure.yaml berada di folder yang sama dengan skrip ini.
# Aman dijalankan ulang: swap, Docker, clone, dan .env yang sudah ada tidak dibuat ulang.
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/garda05/KerjaYuk.git}"
APP_DIR="${APP_DIR:-/opt/kerjayuk}"
DOCKERHUB_NAMESPACE="${DOCKERHUB_NAMESPACE:-garda05}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
SEED="${SEED:-1}"
SWAP_FILE=/swapfile
SWAP_SIZE=2G
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_USER="${SUDO_USER:-}"

log() { printf '\n==> %s\n' "$*"; }
die() { printf '\nGAGAL: %s\n' "$*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "Jalankan dengan sudo: sudo bash $0"
[[ -n $APP_USER && $APP_USER != root ]] || die "Jalankan dari user VM (azureuser) memakai sudo, bukan dari shell root."
[[ -f $SCRIPT_DIR/compose.azure.yaml ]] || die "compose.azure.yaml tidak ditemukan di $SCRIPT_DIR."
[[ $(dpkg --print-architecture) == amd64 ]] \
  || die "Image KerjaYuk hanya linux/amd64. Pakai ukuran VM x86 (B2ats v2, B1s, B2s), bukan ARM (B2pts v2)."

export DEBIAN_FRONTEND=noninteractive

# 1. Swap 2 GB untuk VM ber-RAM kecil (B1s dan B2ats v2 = 1 GB).
mem_mb=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if (( mem_mb < 3072 )); then
  if swapon --show=NAME --noheadings | grep -qx "$SWAP_FILE"; then
    log "Swap $SWAP_FILE sudah aktif"
  else
    log "RAM ${mem_mb} MB: membuat swap $SWAP_SIZE di $SWAP_FILE"
    fallocate -l "$SWAP_SIZE" "$SWAP_FILE"
    chmod 600 "$SWAP_FILE"
    mkswap "$SWAP_FILE"
    swapon "$SWAP_FILE"
  fi
  grep -q "^$SWAP_FILE " /etc/fstab || echo "$SWAP_FILE none swap sw 0 0" >> /etc/fstab
  echo 'vm.swappiness=10' > /etc/sysctl.d/99-kerjayuk-swap.conf
  sysctl -q -p /etc/sysctl.d/99-kerjayuk-swap.conf
else
  log "RAM ${mem_mb} MB: swap tidak wajib, dilewati"
fi
free -h
swapon --show

# 2. Docker Engine + plugin Compose dari repository resmi Docker.
if command -v docker >/dev/null && docker compose version >/dev/null 2>&1; then
  log "Docker sudah terpasang"
else
  log "Memasang Docker Engine dan Docker Compose plugin"
  apt-get update -q
  apt-get install -y -q ca-certificates curl git
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  # shellcheck disable=SC1091
  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${UBUNTU_CODENAME:-$VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-compose-plugin
fi
command -v git >/dev/null || apt-get install -y -q git

# Docker ikut menyala saat boot: syarat uji restart VM.
systemctl enable --now containerd.service docker.service
usermod -aG docker "$APP_USER"
docker version --format 'Docker Engine {{.Server.Version}}'
docker compose version

# 3. Repository KerjaYuk (hanya untuk compose.yaml dan compose.deploy.yaml; tidak ada build di VM).
if [[ -d $APP_DIR/.git ]]; then
  log "Memperbarui $APP_DIR"
  sudo -u "$APP_USER" git -C "$APP_DIR" pull --ff-only
else
  log "Clone $REPO_URL ke $APP_DIR"
  install -d -o "$APP_USER" -g "$APP_USER" "$APP_DIR"
  sudo -u "$APP_USER" git clone --depth 1 "$REPO_URL" "$APP_DIR"
fi
install -o "$APP_USER" -g "$APP_USER" -m 0644 "$SCRIPT_DIR/compose.azure.yaml" "$APP_DIR/compose.azure.yaml"

# 4. .env produksi VM. Password dibuat acak sekali; jangan diganti setelah volume database terisi.
env_file="$APP_DIR/.env"
if [[ -f $env_file ]]; then
  log ".env sudah ada; nilai lama dipertahankan agar cocok dengan volume database"
else
  log "Membuat $env_file (password database acak)"
  (
    umask 077
    cat > "$env_file" <<EOF
COMPOSE_FILE=compose.yaml:compose.deploy.yaml:compose.azure.yaml
DOCKERHUB_NAMESPACE=$DOCKERHUB_NAMESPACE
IMAGE_TAG=$IMAGE_TAG
POSTGRES_DB=kerjayuk
POSTGRES_USER=kerjayuk
POSTGRES_PASSWORD=$(openssl rand -hex 24)
EOF
  )
  chown "$APP_USER:$APP_USER" "$env_file"
fi

# 5. Perintah wajib tugas: tarik image dari Docker Hub lalu jalankan.
cd "$APP_DIR"
log "docker compose pull && docker compose up -d"
docker compose pull && docker compose up -d

log "Menunggu /health lewat Nginx (maks. 3 menit)"
for _ in $(seq 1 60); do
  if curl -fsS http://127.0.0.1/health; then echo; break; fi
  sleep 3
done
curl -fsS http://127.0.0.1/health >/dev/null || die "Aplikasi belum sehat. Cek: cd $APP_DIR && docker compose ps && docker compose logs --tail 50"

if [[ $SEED == 1 ]]; then
  log "Mengisi data lowongan contoh (idempoten)"
  docker compose exec -T api python -m app.seed
fi

log "Status akhir"
docker compose ps
docker compose images
log "Digest image (cocokkan dengan tab Tags di Docker Hub)"
docker compose config --images | xargs docker image inspect --format '{{index .RepoDigests 0}}'

cat <<EOF

Selesai. Langkah berikutnya:
  1. exit, lalu SSH lagi agar grup docker aktif untuk $APP_USER (docker tanpa sudo).
  2. cd $APP_DIR && docker compose ps
  3. Buka http://<IP_PUBLIK_VM>/ dan http://<IP_PUBLIK_VM>/health di browser.
  4. bash ~/test-iaas.sh persist
EOF
