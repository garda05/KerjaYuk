# Bukti Fase 3 — Tantangan Azure K09 (CV di Blob privat + SAS 15 menit)

Semua nilai `sig=`, `AccountKey`, dan password disamarkan. Tidak ada SAS token atau connection string di folder ini.

## File

| File | Isi |
| --- | --- |
| [bukti-cli-storage.txt](bukti-cli-storage.txt) | Konfigurasi `stk09kerjayuk` (indonesiacentral, Standard_LRS, `allowBlobPublicAccess=false`, HTTPS-only, TLS 1.2, tag K09), container `cv-pelamar` `publicAccess=None`, App Settings Web App dengan secret disamarkan |
| [uji-sas-langsung-storage.txt](uji-sas-langsung-storage.txt) | Uji SAS langsung ke Azure Blob asli, tanpa melewati aplikasi (14 Des 2026 19:26 WIB). Blob uji sintetis dihapus setelah uji |

## Hasil uji langsung ke Azure Blob

| Akses | HTTP | Kode error | Hasil |
| --- | --- | --- | --- |
| Tanpa SAS | 409 | `PublicAccessNotPermitted` | Ditolak ✅ |
| SAS 15 menit | 200 | – (SHA-256 cocok) | Diizinkan ✅ |
| SAS dengan `sig` diubah | 403 | `AuthenticationFailed` | Ditolak ✅ |
| SAS 1 menit, sebelum habis | 200 | – | Diizinkan ✅ |
| SAS 1 menit, 15 detik sesudah habis | 403 | `AuthenticationFailed` (*Signature not valid in the specified time frame*) | Ditolak ✅ |

Tanpa SAS hasilnya 409, bukan 403, karena akses anonim dimatikan di tingkat akun. Azure menolak sebelum memeriksa container (penjelasan lengkap di [panduan pengujian](../../challenge/README.md)).

## Uji lewat aplikasi (setelah merge PR #17)

PR #17 `feature/cv-blob-sas-v2` di-merge 14 Des 2026 19:28 WIB (commit `2390a92`). Run GitHub Actions 49286201685 hijau dalam 1 m 28 s (build 22 s, deploy 60 s). `/health` 200 dan endpoint `GET /api/v1/applications/{id}/cv-url` muncul di OpenAPI.

[uji-cv-sas-app.txt](uji-cv-sas-app.txt) adalah output `scripts/uji-cv-sas.sh` terhadap `https://web-k09-kerjayuk.azurewebsites.net` (19:30–19:31 WIB). Hasilnya **LULUS semua**, sama dengan tabel di atas: 200 (SHA cocok) / 409 / 403 AuthenticationFailed / 200 / 403 AuthenticationFailed.

| Screenshot | Isi |
| --- | --- |
| [01-api-cv-url-json.png](01-api-cv-url-json.png) | Respons API `cv-url` lamaran uji: `valid_minutes: 15`, `expires_at`, URL dengan `sig` disamarkan |
| [02-pdf-lewat-sas.png](02-pdf-lewat-sas.png) | CV PDF sintetis terbuka lewat SAS 15 menit |
| [03-tanpa-sas-ditolak-409.png](03-tanpa-sas-ditolak-409.png) | URL blob tanpa SAS → `PublicAccessNotPermitted` |
| [04-sas-dipalsukan-403.png](04-sas-dipalsukan-403.png) | `sig` diubah → `AuthenticationFailed`, *Signature did not match* |
| [05-sas-kedaluwarsa-403.png](05-sas-kedaluwarsa-403.png) | SAS 1 menit diakses 3 detik setelah `se` → `AuthenticationFailed`, *Signature not valid in the specified time frame* (Expiry 12:34:41 GMT, Current 12:34:44 GMT) |
| [06-github-actions-deploy-pr17.png](06-github-actions-deploy-pr17.png) | Run CI/CD hijau yang men-deploy merge PR #17 |

Gunakan CV sintetis dan jangan publikasikan tautan SAS yang bisa digunakan untuk mengakses dokumen.

## Masih manual (butuh sesi login Portal)

- [ ] Storage account `stk09kerjayuk` → Overview (region, tag) dan Settings → Configuration (*Allow Blob anonymous access* Disabled).
- [ ] Containers → `cv-pelamar`: *Anonymous access level* Private, berisi 2 blob `.pdf`.
- [ ] Web App → Settings → Environment variables: tiga setting `AZURE_STORAGE_*` / `CV_SAS_MINUTES` (jangan klik *Show value*).
