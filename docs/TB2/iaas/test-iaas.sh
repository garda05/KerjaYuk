#!/usr/bin/env bash
# Uji jalur IaaS K09 KerjaYuk di Azure VM: persistensi volume dan restart VM.
# Jalankan sebagai azureuser (setelah setup-vm.sh dan login ulang):
#
#   bash test-iaas.sh persist        data dibuat -> docker compose down -> up -d -> data harus tetap ada
#   bash test-iaas.sh before-reboot  data penanda + boot id dicatat, lalu restart VM dari Azure
#   bash test-iaas.sh after-reboot   container harus hidup sendiri dan data penanda masih ada
#
# Data uji berupa perusahaan, lowongan, dan lamaran dengan CV PDF sintetis. Simpan seluruh output terminal.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/kerjayuk}"
BASE_URL="${BASE_URL:-http://127.0.0.1}"
STATE_FILE="${STATE_FILE:-$HOME/.kerjayuk-reboot-test}"
EXPECTED_SERVICES=3   # db, api, nginx

log() { printf '\n==> %s\n' "$*"; }
pass() { printf '\nLULUS: %s\n' "$*"; }
fail() { printf '\nGAGAL: %s\n' "$*" >&2; exit 1; }
stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
json_field() { python3 -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }

cd "$APP_DIR"
docker info >/dev/null 2>&1 \
  || fail "User $USER belum bisa memakai Docker. Logout lalu SSH lagi setelah setup-vm.sh."

wait_healthy() {
  for _ in $(seq 1 60); do
    if curl -fsS "$BASE_URL/health" >/dev/null 2>&1; then
      printf 'GET %s/health -> ' "$BASE_URL"
      curl -fsS "$BASE_URL/health"
      echo
      return 0
    fi
    sleep 3
  done
  docker compose ps -a
  fail "/health tidak merespons HTTP 200 dalam 3 menit"
}

# Membuat perusahaan, lowongan, dan lamaran ber-CV. Mengisi COMPANY_ID JOB_ID APP_ID CV_FILE CV_SHA.
create_records() {
  local label=$1 ts pdf response
  ts=$(date +%Y%m%d%H%M%S)

  COMPANY_ID=$(curl -fsS -X POST "$BASE_URL/api/v1/companies" \
    -H 'Content-Type: application/json' \
    -d "{\"name\":\"K09 Uji ${label} ${ts}\",\"location\":\"Azure VM\"}" | json_field id)

  JOB_ID=$(curl -fsS -X POST "$BASE_URL/api/v1/jobs" \
    -H 'Content-Type: application/json' \
    -d "{\"company_id\":${COMPANY_ID},\"title\":\"Lowongan uji ${label} ${ts}\",\"description\":\"Data penanda uji ${label} jalur IaaS\",\"location\":\"Azure VM\",\"employment_type\":\"MAGANG\",\"expires_at\":\"$(date -d '+30 days' +%F)\"}" \
    | json_field id)

  pdf=$(mktemp --suffix=.pdf)
  printf '%%PDF-1.4\n%% CV uji %s %s\n%%%%EOF\n' "$label" "$ts" > "$pdf"
  CV_SHA=$(sha256sum "$pdf" | cut -d' ' -f1)
  response=$(curl -fsS -X POST "$BASE_URL/api/v1/jobs/$JOB_ID/applications" \
    -F "name=Pelamar Uji ${label}" \
    -F "email=uji.${label}.${ts}@example.com" \
    -F "cv=@${pdf};type=application/pdf")
  rm -f "$pdf"
  APP_ID=$(json_field id <<<"$response")
  CV_FILE=$(json_field cv_path <<<"$response")

  printf 'Dibuat: perusahaan id=%s, lowongan id=%s, lamaran id=%s, CV %s (SHA-256 %s)\n' \
    "$COMPANY_ID" "$JOB_ID" "$APP_ID" "$CV_FILE" "$CV_SHA"
}

# Memastikan data di PostgreSQL dan file CV di volume masih sama.
check_records() {
  local job applications sha
  job=$(curl -fsS "$BASE_URL/api/v1/jobs/$JOB_ID") || fail "Lowongan id=$JOB_ID tidak ditemukan"
  printf 'PostgreSQL: lowongan id=%s "%s" ada\n' "$JOB_ID" "$(json_field title <<<"$job")"

  applications=$(curl -fsS "$BASE_URL/api/v1/jobs/$JOB_ID/applications")
  python3 -c 'import json, sys
rows = json.load(sys.stdin)
sys.exit(0 if any(r["id"] == int(sys.argv[1]) and r["cv_path"] == sys.argv[2] for r in rows) else 1)' \
    "$APP_ID" "$CV_FILE" <<<"$applications" || fail "Lamaran id=$APP_ID tidak ditemukan"
  printf 'PostgreSQL: lamaran id=%s dengan CV %s ada\n' "$APP_ID" "$CV_FILE"

  sha=$(docker compose exec -T api sha256sum "/data/cv/$CV_FILE" | cut -d' ' -f1) \
    || fail "File CV $CV_FILE tidak ada di volume cv_data_volume"
  [[ $sha == "$CV_SHA" ]] || fail "SHA-256 CV berubah: $sha != $CV_SHA"
  printf 'Volume CV: /data/cv/%s SHA-256 %s (sama dengan saat unggah)\n' "$CV_FILE" "$sha"
}

show_volumes() {
  docker volume ls --filter label=com.docker.compose.volume
}

cmd_persist() {
  log "Uji persistensi dimulai $(stamp) di $(hostname)"
  wait_healthy
  create_records persist
  check_records

  log "docker compose down (tanpa -v, named volume dipertahankan)"
  docker compose down
  echo "Container tersisa:"
  docker compose ps -a
  echo "Volume tersisa:"
  show_volumes

  log "docker compose up -d"
  docker compose up -d
  wait_healthy
  docker compose ps

  log "Memeriksa data setelah down -> up -d"
  check_records
  pass "data PostgreSQL dan file CV tetap ada setelah docker compose down lalu up -d ($(stamp))"
}

cmd_before_reboot() {
  log "Persiapan uji restart VM $(stamp) di $(hostname)"
  wait_healthy
  create_records reboot
  check_records
  BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)
  printf 'COMPANY_ID=%s\nJOB_ID=%s\nAPP_ID=%s\nCV_FILE=%s\nCV_SHA=%s\nBOOT_ID=%s\n' \
    "$COMPANY_ID" "$JOB_ID" "$APP_ID" "$CV_FILE" "$CV_SHA" "$BOOT_ID" > "$STATE_FILE"

  log "Kondisi sebelum restart"
  echo "boot_id      : $BOOT_ID"
  echo "boot terakhir: $(uptime -s)"
  echo "docker.service enabled: $(systemctl is-enabled docker)"
  docker compose ps
  docker compose ps -q | xargs docker inspect \
    --format '{{.Name}} restart={{.HostConfig.RestartPolicy.Name}} started={{.State.StartedAt}}'

  cat <<'EOF'

Sekarang restart VM dari Azure (jangan jalankan perintah docker apa pun setelahnya):
  Portal      : vm-k09-kerjayuk -> Restart
  Cloud Shell : az vm restart -g rg-k09-kerjayuk -n vm-k09-kerjayuk
Setelah VM menyala, SSH lagi lalu jalankan: bash ~/test-iaas.sh after-reboot
EOF
}

cmd_after_reboot() {
  [[ -f $STATE_FILE ]] || fail "Data penanda belum ada. Jalankan before-reboot dulu."
  # shellcheck disable=SC1090
  source "$STATE_FILE"
  local boot_now boot_epoch running name started
  boot_now=$(cat /proc/sys/kernel/random/boot_id)

  log "Uji setelah restart VM $(stamp)"
  echo "boot_id sebelum: $BOOT_ID"
  echo "boot_id sesudah: $boot_now"
  [[ $boot_now != "$BOOT_ID" ]] || fail "boot_id belum berubah, VM belum di-restart"
  echo "boot terakhir  : $(uptime -s)"
  echo "docker.service : $(systemctl is-enabled docker), $(systemctl is-active docker)"

  wait_healthy
  docker compose ps
  running=$(docker compose ps --status running --services | wc -l)
  (( running == EXPECTED_SERVICES )) || fail "Hanya $running dari $EXPECTED_SERVICES service berjalan"

  boot_epoch=$(date -d "$(uptime -s)" +%s)
  while read -r name started; do
    (( $(date -d "$started" +%s) >= boot_epoch )) || fail "$name tidak dimulai ulang setelah boot"
    printf '%s dimulai otomatis pada %s\n' "$name" "$started"
  done < <(docker compose ps -q | xargs docker inspect --format '{{.Name}} {{.State.StartedAt}}')

  log "Memeriksa data penanda dari sebelum restart"
  check_records
  pass "VM di-restart, ketiga container hidup otomatis dan data tetap ada ($(stamp))"
}

case "${1:-}" in
  persist) cmd_persist ;;
  before-reboot) cmd_before_reboot ;;
  after-reboot) cmd_after_reboot ;;
  *) echo "Pakai: bash $0 {persist|before-reboot|after-reboot}" >&2; exit 2 ;;
esac
