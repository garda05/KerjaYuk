# KerjaYuk · Tugas Besar 2 · K09

Aplikasi lowongan magang dan kerja paruh waktu ini menggunakan FastAPI dan PostgreSQL. Kelompok K09 menjalankan versi IaaS di Azure VM dan versi PaaS di App Service. Semua resource tugas berada di `rg-k09-kerjayuk`, region `indonesiacentral`.

**Naufal, Pasya, dan Brilliant** dapat menyalin [satu prompt untuk Codex](otomatis/PROMPT.txt) dari laptop masing-masing. [Panduan otomatis](otomatis/README.md) menjelaskan pemeriksaan, tag yang ditambahkan, dan PR pribadi.

Untuk mengerjakan secara manual, pilih panduan sesuai peran. [Indeks bukti](bukti/README.md) bisa dibaca saat VM dan database mati.

| Anggota | Bagian | Mulai dari sini |
| --- | --- | --- |
| Brilliant | Tata kelola dan biaya | [Kesiapan](panduan/kesiapan.md) · [Fase 0](panduan/fase-0.md) · [IAM dan anggaran](bukti/tahap5/README.md) |
| Naufal | IaaS | [Setup VM dan Docker](iaas/README.md) · [Persistensi dan restart](bukti/fase1/README.md) |
| Ahmad | PaaS | [App Service dan PostgreSQL](paas/README.md) · [10 cek manual](paas/cek-manual.md) |
| Pasya | Tantangan dan laporan | [Blob dan SAS](challenge/README.md) · [Estimasi biaya](bukti/tahap4/README.md) · [Draf laporan](laporan/README.md) |

## Ambil proyek dari GitHub

Branch `docs/tb2-k09-kerjayuk` memuat kode aplikasi dari `main` pada commit [2390a92](https://github.com/garda05/KerjaYuk/commit/2390a92) beserta dokumentasi ini. Jalankan salah satu cara di PowerShell.

**Pertama kali mengambil proyek**

```powershell
git clone --branch docs/tb2-k09-kerjayuk https://github.com/garda05/KerjaYuk.git KerjaYuk-TB2
Set-Location KerjaYuk-TB2
```

**Sudah punya clone TB1**

Jalankan dari folder clone lama. Cek `git status` dan simpan pekerjaan yang belum selesai sebelum berpindah branch. Untuk tetap bekerja di TB1, gunakan cara pertama di folder terpisah.

```powershell
git status --short
git fetch origin
git switch docs/tb2-k09-kerjayuk
git pull --ff-only origin docs/tb2-k09-kerjayuk
```

## Jalankan aplikasi lokal

Aktifkan Docker dengan Compose v2 atau lebih baru. Dari root proyek, buat konfigurasi lokal hanya jika belum ada. Periksa `.env` lama dan pastikan tidak menunjuk ke database atau Storage Azure. Gunakan password lokal sendiri.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

```powershell
docker compose up --build -d --wait
docker compose exec api python -m app.seed
Invoke-RestMethod http://localhost:8000/health
```

Buka [daftar lowongan](http://localhost:8000/#lowongan) dan cari **Product Design Intern**. Hasil `/health` yang diharapkan adalah `{"status":"ok","database":"ok"}`. Gunakan `docker compose down` untuk berhenti dengan mempertahankan volume. Pengujian SAS membutuhkan konfigurasi Azure tersendiri.

## Kerja kelompok

1. Masuk [Azure Portal](https://portal.azure.com) memakai akun kampus masing-masing. Cari `rg-k09-kerjayuk` dan pastikan direktori yang aktif sesuai. Untuk demo, ikuti [urutan menyalakan dan menghentikan layanan](panduan/demo.md).
2. Gunakan branch pribadi untuk perubahan. Contoh berikut menambahkan catatan uji IaaS. Sesuaikan nama branch dan berkas dengan pekerjaan sendiri.

```powershell
git switch -c docs/naufal-uji-vm
# Edit catatan uji terlebih dahulu
git add -- docs/TB2/bukti/fase1/README.md
git diff --cached
git commit -m "Catat hasil pengujian ulang VM"
git push -u origin docs/naufal-uji-vm
```

3. Selama dokumentasi belum digabung, buat pull request perubahan dokumentasi ke `docs/tb2-k09-kerjayuk`. Setiap push ke `main` memicu [workflow Azure](../../.github/workflows/main_web-k09-kerjayuk.yml). Koordinasikan merge dengan tim.
4. Gunakan data sintetis. Tinjau perubahan sebelum push. Simpan bukti dengan identitas lengkap, alamat IP, kredit akun, serta laporan final di tempat privat. Jangan pernah membagikan `.env`, kunci SSH privat, connection string atau SAS yang masih bisa digunakan.
