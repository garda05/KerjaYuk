# Bukti Fase 2 · PaaS K09 KerjaYuk

URL: https://web-k09-kerjayuk.azurewebsites.net (App Service Linux F1, Python 3.12) + `db-k09-kerjayuk` (PostgreSQL Flexible Server B1ms, 32 GB, v16). Region `indonesiacentral`.

## Screenshot (diambil otomatis, Chrome headless, 14 Desember 2026)

Strip abu-abu di atas setiap gambar berisi URL dan waktu pengambilan (WIB). Strip ini menggantikan address bar, yang tidak tampil di mode headless.

| File | Isi |
| --- | --- |
| [01-portal-beranda.png](01-portal-beranda.png) | Portal KerjaYuk di azurewebsites.net, lowongan hasil seeder |
| [02-health.png](02-health.png) | `/health` → `{"status":"ok","database":"ok"}` |
| [03-docs.png](03-docs.png) | Dokumentasi API `/docs` |
| [04-footer-SEBELUM.png](04-footer-SEBELUM.png) | Footer sebelum perubahan CI/CD (tanpa versi) |
| [05-github-actions-run-cicd.png](05-github-actions-run-cicd.png) | Run #2 hijau untuk commit `73bffd1` (build 19 dtk, deploy 1 mnt 10 dtk) |
| [06-github-actions-daftar-run.png](06-github-actions-daftar-run.png) | Daftar run workflow `main_web-k09-kerjayuk.yml` |
| [07-footer-SESUDAH.png](07-footer-SESUDAH.png) | Footer sesudah push: "Versi 1.0.1" |
| [bukti-cli-paas.txt](bukti-cli-paas.txt) | Output CLI: resource + tag, plan F1, konfigurasi Web App, App Settings (password disamarkan), Deployment Center, Flexible Server, firewall, TLS |

## Bukti CI/CD

| Titik | Waktu (UTC) |
| --- | --- |
| Push commit `73bffd1` "Tampilkan versi 1.0.1 di footer" ke `main` | 12:17:18 |
| Run GitHub Actions dibuat (jam GitHub) | 12:17:11 |
| Job build (Ruff + pytest + artefak) | 12:17:14 → 12:17:33 (19 dtk) |
| Job deploy (OIDC login + webapps-deploy + build Oryx) | 12:17:36 → 12:18:46 (70 dtk) |
| "Versi 1.0.1" pertama terlihat di situs | 12:19:12 |
| **Push sampai live** | **114 detik** (jam laptop, untuk push maupun live) |

Run dibuat 7 detik "sebelum" push karena jam laptop dan jam GitHub berselisih beberapa detik. Durasi push sampai live diukur dengan satu jam yang sama, sehingga tetap akurat.

## Uji fitur dan aturan bisnis di URL Azure

| Uji | Hasil |
| --- | --- |
| Pencarian `q=Design` | 2 lowongan relevan |
| Lowongan kedaluwarsa tidak tampil di daftar | 0 hasil |
| Lamaran dengan CV PDF | 201, status `DIKIRIM` |
| Lamaran duplikat (email beda kapitalisasi) | 409 "Pelamar sudah melamar lowongan ini" |
| CV bukan PDF | 400 "CV harus berupa file PDF" |
| Lamar ke lowongan kedaluwarsa | 409 "Lowongan sudah kedaluwarsa" |
| Status `DIKIRIM → DITERIMA` | 409 "Transisi status lamaran tidak valid" |
| Status `DIKIRIM → DITINJAU → DITERIMA` | 200, 200 |

Data uji (perusahaan "K09 Uji PaaS 191432") dihapus setelah pengujian. Pada pengujian fase 2 ada empat lowongan contoh. Fase 3 menambahkan lowongan uji SAS.

## Migrasi dan seeder

- Migrasi Alembic berjalan otomatis saat app start (`lifespan`). Buktinya `/health` mengembalikan `database: ok` dan `/api/v1/jobs` merespons.
- Seeder dijalankan sekali lewat **startup command** sementara: `python -m app.seed; python -m uvicorn ...`. Startup command lalu dikembalikan ke `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`. Firewall database tidak pernah dibuka ke IP laptop.

## Screenshot Portal yang masih perlu diambil manual

Ambil gambar dari akun masing-masing saat masuk ke Portal. [bukti-cli-paas.txt](bukti-cli-paas.txt) berisi data yang sama dalam bentuk teks.

- [ ] `web-k09-kerjayuk` → **Deployment Center** (sumber GitHub `garda05/KerjaYuk`, branch `main`)
- [ ] `web-k09-kerjayuk` → **Settings → Environment variables** (nilai password tetap tersembunyi)
- [ ] `asp-k09-kerjayuk` → **Overview** (Linux, F1)
- [ ] `db-k09-kerjayuk` → **Overview** (B1ms, 32 GB) dan **Networking** (hanya rule layanan Azure)
- [ ] `rg-k09-kerjayuk` → **Overview** dengan kolom tag
