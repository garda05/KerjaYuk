#!/usr/bin/env bash
# Uji tantangan Azure K09: CV pelamar di container Blob privat `cv-pelamar` hanya bisa diunduh lewat SAS URL
# read-only berbatas waktu. Bisa dijalankan dari Git Bash, Cloud Shell (Bash), atau VM.
#
#   BASE_URL=https://web-k09-kerjayuk.azurewebsites.net bash scripts/uji-cv-sas.sh
#   BASE_URL=... bash scripts/uji-cv-sas.sh --skip-expiry      # lewati uji kedaluwarsa (~80 detik)
#
# Alur: unggah CV -> SAS 15 menit (200) -> URL tanpa SAS (ditolak) -> signature diubah (403)
#       -> SAS 1 menit (200) -> tunggu lewat kedaluwarsa -> SAS yang sama (403 AuthenticationFailed).
# Nilai sig= disamarkan pada output agar SAS token tidak ikut masuk laporan.
set -euo pipefail

BASE_URL="${BASE_URL:?Isi BASE_URL, misalnya https://web-k09-kerjayuk.azurewebsites.net}"
BASE_URL="${BASE_URL%/}"
EXPIRY_MINUTES="${EXPIRY_MINUTES:-1}"
PYTHON="${PYTHON:-$(command -v python3 || command -v python)}"
SKIP_EXPIRY=0
[[ ${1:-} == --skip-expiry ]] && SKIP_EXPIRY=1

work="uji-cv-sas-$(date +%Y%m%d%H%M%S)"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT
results=()

log() { printf '\n==> %s\n' "$*"; }
stamp() { date -u '+%Y-%m-%d %H:%M:%S UTC'; }
fail() { printf '\nGAGAL: %s\n' "$*" >&2; exit 1; }
json_field() { "$PYTHON" -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }
mask() { sed -E 's/(sig=)[^&]+/\1<disamarkan>/'; }
sha() { sha256sum "$1" | cut -d' ' -f1; }

# probe URL -> mengisi STATUS dan ERROR_CODE (header x-ms-error-code dari Azure Storage).
probe() {
  rm -f "$work/body" "$work/headers"
  STATUS=$(curl -sS -o "$work/body" -D "$work/headers" -w '%{http_code}' "$1")
  ERROR_CODE=$(grep -i '^x-ms-error-code:' "$work/headers" | tr -d '\r' | awk '{print $2}' || true)
  printf 'GET %s\n    -> HTTP %s %s\n' "$(mask <<<"$1")" "$STATUS" "${ERROR_CODE:-}"
}

# Azure Storage asli mengembalikan AuthenticationFailed; emulator Azurite memakai AuthorizationFailure.
note_error_code() {
  [[ $ERROR_CODE == AuthenticationFailed ]] \
    || echo "    Catatan: error code $ERROR_CODE (Azure Storage asli: AuthenticationFailed)"
}

record() { results+=("$(printf '%-48s HTTP %-4s %-26s %s' "$1" "$STATUS" "${ERROR_CODE:--}" "$2")"); }

cv_url() { # application_id minutes(opsional)
  local query=""
  [[ -n ${2:-} ]] && query="?minutes=$2"
  curl -fsS "$BASE_URL/api/v1/applications/$1/cv-url$query"
}

log "Uji CV Blob privat + SAS dimulai $(stamp) terhadap $BASE_URL"
curl -fsS "$BASE_URL/health" && echo

log "1. Membuat lowongan dan mengirim lamaran ber-CV PDF"
ts=$(date +%Y%m%d%H%M%S)
company_id=$(curl -fsS -X POST "$BASE_URL/api/v1/companies" -H 'Content-Type: application/json' \
  -d "{\"name\":\"K09 Uji SAS $ts\",\"location\":\"Azure\"}" | json_field id)
job_id=$(curl -fsS -X POST "$BASE_URL/api/v1/jobs" -H 'Content-Type: application/json' \
  -d "{\"company_id\":$company_id,\"title\":\"Lowongan uji SAS $ts\",\"description\":\"Uji CV privat di Azure Blob Storage\",\"location\":\"Azure\",\"employment_type\":\"MAGANG\",\"expires_at\":\"$(date -d '+30 days' +%F)\"}" \
  | json_field id)
pdf="$work/cv-uji-$ts.pdf"
printf '%%PDF-1.4\n%% CV sintetis uji SAS K09 %s\n%%%%EOF\n' "$ts" > "$pdf"
application=$(curl -fsS -X POST "$BASE_URL/api/v1/jobs/$job_id/applications" \
  -F "name=Pelamar Uji SAS" -F "email=uji.sas.$ts@example.com" -F "cv=@$pdf;type=application/pdf")
app_id=$(json_field id <<<"$application")
blob=$(json_field cv_path <<<"$application")
printf 'Lamaran id=%s, blob %s, SHA-256 %s\n' "$app_id" "$blob" "$(sha "$pdf")"

log "2. SAS URL konfigurasi produksi (default CV_SAS_MINUTES)"
link=$(cv_url "$app_id")
url=$(json_field url <<<"$link")
printf 'valid_minutes=%s, expires_at=%s\n' "$(json_field valid_minutes <<<"$link")" "$(json_field expires_at <<<"$link")"
probe "$url"
[[ $STATUS == 200 ]] || fail "SAS URL valid harus HTTP 200"
[[ $(sha "$work/body") == "$(sha "$pdf")" ]] || fail "Isi unduhan berbeda dengan CV yang diunggah"
echo "    Isi unduhan identik dengan CV yang diunggah (SHA-256 sama)"
record "SAS valid ($(json_field valid_minutes <<<"$link") menit)" "LULUS: CV terunduh"

log "3. URL blob tanpa SAS (akses anonim)"
probe "${url%%\?*}"
# Kode 401/403/404/409 bergantung versi API klien; yang wajib: tidak pernah 200.
[[ $STATUS =~ ^4 ]] || fail "URL tanpa SAS harus ditolak (4xx), didapat $STATUS"
record "Tanpa SAS (anonim)" "LULUS: ditolak"

log "4. SAS dengan signature diubah"
probe "$(sed -E 's/(sig=)[^&]{4}/\1AAAA/' <<<"$url")"
[[ $STATUS == 403 ]] || fail "Signature palsu harus HTTP 403, didapat $STATUS"
note_error_code
record "Signature diubah" "LULUS: ditolak"

if (( SKIP_EXPIRY )); then
  echo "Uji kedaluwarsa dilewati (--skip-expiry)."
else
  log "5. SAS ${EXPIRY_MINUTES} menit untuk bukti kedaluwarsa"
  short=$(cv_url "$app_id" "$EXPIRY_MINUTES")
  short_url=$(json_field url <<<"$short")
  expires_at=$(json_field expires_at <<<"$short")
  echo "expires_at=$expires_at (sekarang $(stamp))"
  probe "$short_url"
  [[ $STATUS == 200 ]] || fail "SAS ${EXPIRY_MINUTES} menit harus valid sebelum kedaluwarsa"
  record "SAS ${EXPIRY_MINUTES} menit, sebelum kedaluwarsa" "LULUS: CV terunduh"

  wait_s=$("$PYTHON" -c 'import sys
from datetime import datetime, timezone
exp = datetime.fromisoformat(sys.argv[1].replace("Z", "+00:00"))
print(max(0, int((exp - datetime.now(timezone.utc)).total_seconds()) + 15))' "$expires_at")
  echo "Menunggu ${wait_s} detik sampai SAS lewat kedaluwarsa..."
  sleep "$wait_s"
  echo "Sekarang $(stamp), SAS yang SAMA diakses lagi:"
  probe "$short_url"
  [[ $STATUS == 403 ]] || fail "SAS kedaluwarsa harus HTTP 403, didapat $STATUS"
  note_error_code
  grep -o '<AuthenticationErrorDetail>[^<]*' "$work/body" | sed 's/<[^>]*>//' || true
  record "SAS ${EXPIRY_MINUTES} menit, setelah kedaluwarsa" "LULUS: ditolak"
fi

log "Ringkasan $(stamp)"
printf '%s\n' "${results[@]}"
echo
echo "LULUS: CV tersimpan di Blob privat dan hanya bisa diunduh lewat SAS yang masih berlaku."
