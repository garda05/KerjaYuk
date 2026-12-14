# Laporan Tugas Besar 2 Komputasi Awan — Kelompok K09 KerjaYuk

> **Draf publik, 14 Desember 2026.** Lengkapi NIM, URL VM, sisa kredit, bukti Portal, estimasi biaya dan kontribusi tiap anggota di salinan privat untuk LMS.

---

## Bab 1. Identitas Kelompok

| Item | Isi |
| --- | --- |
| Kelompok | K09 |
| Aplikasi | **KerjaYuk**: portal lowongan magang dan kerja paruh waktu (FastAPI + PostgreSQL 16 + frontend statis) |
| Repository | https://github.com/garda05/KerjaYuk |
| Langganan | Azure for Students, Resource Group `rg-k09-kerjayuk`, region `indonesiacentral` |
| URL IaaS | Gunakan IP publik `vm-k09-kerjayuk` dari Portal pada laporan kelas. |
| URL PaaS | https://web-k09-kerjayuk.azurewebsites.net |

| Anggota | Peran | Tanggung jawab utama |
| --- | --- | --- |
| Ahmad | PaaS Engineer | App Service Plan Linux F1 + Web App (Publish: Code), Deployment Center/GitHub Actions, Flexible Server B1ms + firewall, App Settings tanpa `.env` di repo, migrasi + seeder, `/health`, bukti CI/CD |
| Naufal | IaaS Engineer | VM Ubuntu + SSH key ed25519 (B2ats v2 + swap 2 GB), NSG hanya 22/80/443, Docker Compose dari image Docker Hub TB1 (pull lalu up -d), port database tidak publik, uji persistensi + restart, deallocate VM |
| Pasya | Azure Challenge Engineer & Tech Writer | Tantangan K09 (Blob privat + SAS 15 menit, bukti SAS kedaluwarsa ditolak), tabel IaaS vs PaaS, estimasi biaya Pricing Calculator, diagram arsitektur, laporan PDF |
| Brilliant | Cloud Lead | Cek kesiapan Azure for Students (region, kredit, ukuran VM), resource group + tag, IAM Contributor, budget alert US$10 (50% & 90%), koordinasi, rekomendasi IaaS vs PaaS, penghapusan resource setelah penilaian |

---

## Bab 2. Diagram Arsitektur

```mermaid
flowchart LR
    Dev[Developer] -- git push / merge PR --> GH[GitHub garda05/KerjaYuk]
    GH -->|Jenkins TB1 build dan push image| DH[(Docker Hub<br/>garda05/kerjayuk-api<br/>garda05/kerjayuk-nginx)]
    GH -->|GitHub Actions dan OIDC| WEB

    subgraph RG["rg-k09-kerjayuk · indonesiacentral"]
      subgraph IaaS[Jalur IaaS]
        NSG[nsg-k09-kerjayuk<br/>22 IP laptop /32, 80, 443] --> VM
        VM[vm-k09-kerjayuk B2ats v2<br/>Ubuntu 24.04 + Docker Compose<br/>nginx → api → db postgres:16]
        PIP[pip-vm-k09-kerjayuk<br/>IP statis] --- VM
      end
      subgraph PaaS[Jalur PaaS]
        WEB[web-k09-kerjayuk<br/>App Service Linux F1, Python 3.12] -- TLS PGSSLMODE=require --> DB[(db-k09-kerjayuk<br/>PostgreSQL Flexible B1ms 32 GB)]
        WEB -- upload CV, buat SAS --> ST[(stk09kerjayuk<br/>container privat cv-pelamar)]
        MSI[oidc-msi-k09-kerjayuk<br/>federated credential GitHub] -. Website Contributor .-> WEB
      end
    end

    DH -- docker compose pull --> VM
    User[Pengguna] -- HTTP --> VM
    User -- HTTPS --> WEB
    User -->|Unduh CV via SAS 15 menit| ST
```


Kedua jalur memakai kode aplikasi KerjaYuk. VM mengambil image dari Docker Hub. App Service menjalankan kode yang dikirim GitHub Actions. Saat uji PaaS, aplikasi menyimpan CV sintetis di Blob Storage privat.

---

## Bab 3. Tata Kelola (Governance)

### 3.1 Resource Group, region, dan tag

- Semua resource berada di **satu** Resource Group `rg-k09-kerjayuk` dan satu region `indonesiacentral`, yang lolos policy *Allowed resource deployment regions* (eastasia, malaysiawest, indiasouthcentral, indonesiacentral, japaneast).
- Ke-11 resource bertag `kelompok=K09` dan `matakuliah=komputasi-awan`: VM, OS disk, NIC, NSG, IP publik, VNet, App Service Plan, Web App, Flexible Server, Storage Account, dan Managed Identity.

- [ ] Policy → Assignments → Allowed resource deployment regions → Parameters
- [ ] rg-k09-kerjayuk → Overview dengan kolom tag kelompok dan matakuliah

### 3.2 Pemilihan tier (sesuai aturan biaya)

| Layanan | Tier | Alasan |
| --- | --- | --- |
| VM | Standard_B2ats_v2 (2 vCPU, 1 GB) | B1s dan B2s berstatus *NotAvailableForSubscription* di `indonesiacentral`. B2ats v2 hanya dibatasi di zona 1 dan 3, sehingga VM non-zonal bisa dibuat. Image KerjaYuk hanya linux/amd64, jadi seri ARM (B2pts v2) tidak dipakai |
| App Service Plan | Linux **F1** | Gratis |
| PostgreSQL | Flexible Server **Burstable B1ms**, storage minimum 32 GB, HA nonaktif, auto-grow nonaktif | Hanya **1** Flexible Server di seluruh tugas |
| Storage | Standard_LRS StorageV2 Hot | Kapasitas CV kecil |

### 3.3 Akses (IAM) dan anggaran

- Langganan Azure for Students terdaftar pada akun Ahmad (Owner langganan). Cloud Lead Brilliant diberi peran **Owner** pada scope `rg-k09-kerjayuk`, sehingga dapat mengelola IAM, budget, dan penghapusan resource di RG tersebut.
- Naufal dan Pasya memiliki peran **Contributor** pada RG. [Hasil pemeriksaan akses](../bukti/tahap5/README.md) menunjukkan Brilliant memegang **Owner** di RG, lebih luas daripada Contributor yang diminta untuk anggota lain. Tinjau kembali sebelum pengumpulan.
- Budget `budget-k09-kerjayuk`: US$10/bulan, scope RG, periode Des 2026–Mar 2027, alert **Actual 50% dan 90%** ke email pemilik akun langganan (dipasang 14 Des 2026).
- Tim menghentikan Flexible Server dan melakukan deallocate VM setelah pengujian. Lihat [status akhir saat pengujian](../bukti/tahap5/stop-malam.txt).

- [ ] IAM → Role assignments dengan role aktual, scope RG dan identitas sensitif disamarkan
- [ ] Cost Management → Budgets → budget-k09-kerjayuk

### 3.4 Pengelolaan rahasia

- Aplikasi membaca kredensial PostgreSQL dan koneksi Storage dari App Settings. Nilai sensitif harus tetap tersembunyi saat merekam layar.
- Di VM, password database dibuat acak oleh `setup-vm.sh` dan tersimpan di `/opt/kerjayuk/.env` dengan mode 600.
- GitHub Actions login ke Azure memakai **OIDC (federated credential)** tanpa password atau publish profile. Basic auth SCM/FTP tetap **dimatikan**.
- SSH VM memakai key **ed25519** tanpa login password. Port 22 hanya dibuka untuk satu IP laptop tim (`/32`).
- Di branch `main` saat pemeriksaan, file konfigurasi contoh adalah `.env.example` dan `.env.server.example`. File `.env` tidak tercatat di pohon file Git.

---

## Bab 4. Jalur IaaS (Azure VM + Docker Compose)

### 4.1 Langkah

1. Buat SSH key ed25519 di laptop.
2. Buat NSG `nsg-k09-kerjayuk` dengan inbound hanya 22 (IP laptop /32), 80, dan 443. Port lain ditolak `DenyAllInBound`. Port 5432 **tidak** dibuka.
3. `az vm create`: Ubuntu 24.04, B2ats v2, IP publik statis Standard, StandardSSD 30 GB, dengan tag.
4. Salin `setup-vm.sh`, `test-iaas.sh`, dan `compose.azure.yaml`, lalu jalankan `sudo bash setup-vm.sh`. Skrip ini membuat swap 2 GB (RAM 887 MiB), memasang Docker Engine 29.10 + Compose v5.8, clone repo, membuat `.env`, menjalankan **`docker compose pull && docker compose up -d`**, lalu mengisi data contoh.

Waktu dari `az vm create` sampai `/health` 200: **± 2 menit 47 detik** (12:37:29 → 12:40:16 UTC).

- [ ] VM → Overview (Running, B2ats v2, Ubuntu 24.04, tag). Cantumkan IP hanya pada laporan kelas.
- [ ] nsg-k09-kerjayuk → Inbound security rules (22, 80, 443, DenyAllInBound)
[Bukti pull, tiga container dan health](../bukti/fase1/perintah-wajib.txt) · [Docker Hub API](../bukti/fase1/03-dockerhub-api-tags.png) · [Docker Hub Nginx](../bukti/fase1/04-dockerhub-nginx-tags.png)

- [ ] gunakan dua gambar VM asli dari arsip privat untuk beranda dan /health.

### 4.2 Keamanan jaringan

- `ss -tlnp` di VM hanya menampilkan port 22 dan 80.
- Container `db` tidak punya port host dan berada di network internal `backend`.
- Uji dari laptop berhasil pada port 80 dan gagal pada port 5432. [Hasil pengujian](../bukti/fase1/uji-port-dari-laptop.txt)


### 4.3 Uji persistensi dan restart

| Uji | Hasil |
| --- | --- |
| `docker compose down` → `up -d` | **LULUS**: baris lowongan + lamaran tetap ada; SHA-256 file CV di volume sama |
| Restart VM dari Azure (`az vm restart`, 12:41:56–12:43:11 UTC) | **LULUS**: boot_id berubah; ketiga container hidup otomatis (`restart: unless-stopped`, `docker.service` enabled); data tetap ada |

[Uji persistensi](../bukti/fase1/uji-persistensi.txt) · [Sebelum restart](../bukti/fase1/uji-restart-sebelum.txt) · [Sesudah restart](../bukti/fase1/uji-restart-sesudah.txt)

- [ ] rg-k09-kerjayuk → Activity log, operasi Restart Virtual Machine
- [ ] VM → Overview berstatus Stopped (deallocated) setelah pengujian

---

## Bab 5. Jalur PaaS (App Service + PostgreSQL Flexible Server)

### 5.1 Konfigurasi

- **Web App `web-k09-kerjayuk`:**
  - Plan Linux F1, runtime Python 3.12.
  - Startup command `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`.
  - `SCM_DO_BUILD_DURING_DEPLOYMENT=true` (build Oryx).
  - HTTPS-only, TLS minimum 1.2, FTPS dinonaktifkan.
- **Frontend:** FastAPI kini juga menyajikan folder `web/`, karena di App Service tidak ada Nginx. Route API tetap diprioritaskan (PR #16).
- **`db-k09-kerjayuk`:**
  - PostgreSQL 16, B1ms, 32 GB, backup 7 hari.
  - `require_secure_transport=on`; aplikasi memaksa TLS lewat `PGSSLMODE=require`.
  - Firewall hanya berisi rule *Allow Azure services* (0.0.0.0). IP laptop tidak pernah dibuka.
- **Migrasi dan seeder:** migrasi Alembic berjalan otomatis saat aplikasi start. Seeder dijalankan sekali lewat startup command sementara, lalu startup command dikembalikan.

- [ ] asp-k09-kerjayuk → Overview (Linux, F1)
- [ ] web-k09-kerjayuk → Settings → Environment variables (nilai tersembunyi)
- [ ] db-k09-kerjayuk → Overview (B1ms, 32 GB) dan Networking (hanya rule layanan Azure)
[Tampilan KerjaYuk](../bukti/fase2/01-portal-beranda.png) · [Respons health](../bukti/fase2/02-health.png) · [Konfigurasi dari CLI](../bukti/fase2/bukti-cli-paas.txt)

### 5.2 Uji aturan bisnis di URL Azure

| Uji | Hasil |
| --- | --- |
| Pencarian `q=Design` | 2 lowongan relevan |
| Lowongan kedaluwarsa disembunyikan | 0 hasil |
| Lamaran dengan CV PDF | 201 `DIKIRIM` |
| Lamaran duplikat | 409 |
| CV bukan PDF | 400 |
| Lamar ke lowongan kedaluwarsa | 409 |
| Transisi status tidak valid `DIKIRIM → DITERIMA` | 409 |
| `DIKIRIM → DITINJAU → DITERIMA` | 200, 200 |

---

## Bab 6. Bukti CI/CD

**Pipeline:** workflow `.github/workflows/main_web-k09-kerjayuk.yml` dari Deployment Center.

1. **Job build:** Python 3.12, `pip install`, **Ruff**, **pytest**, lalu unggah artefak.
2. **Job deploy:** environment `Production`, `azure/login@v2` lewat OIDC, lalu `azure/webapps-deploy@v3`.

Deploy hanya berjalan jika lint dan seluruh tes lulus.

**Demonstrasi perubahan kode → live** (commit `73bffd1`, menambah "Versi 1.0.1" di footer):

| Titik | Waktu (UTC) |
| --- | --- |
| Push ke `main` | 12:17:18 |
| Build (Ruff + pytest) | 19 detik |
| Deploy (OIDC + webapps-deploy + Oryx) | 70 detik |
| Footer baru terlihat di situs | 12:19:12 |
| **Push sampai live** | **114 detik** |

Deploy kedua (merge PR #17, fitur tantangan K09) berjalan 88 detik (build 22 dtk, deploy 60 dtk), dari merge pukul 12:28:01 sampai run selesai pukul 12:29:31 UTC.

[Footer sebelum perubahan](../bukti/fase2/04-footer-SEBELUM.png) · [Run #2](../bukti/fase2/05-github-actions-run-cicd.png) · [Footer sesudah perubahan](../bukti/fase2/07-footer-SESUDAH.png)

GitHub mencatat durasi run #2 sebesar **95 detik**. Pengukuran 114 detik menggunakan jam laptop saat push dan saat versi baru muncul. [Rincian waktu](../bukti/fase2/README.md)

- [ ] web-k09-kerjayuk → Deployment Center (GitHub garda05/KerjaYuk, branch main)

---

## Bab 7. Tantangan Azure K09: CV Privat dengan SAS Berbatas Waktu

**Kebutuhan:** CV pelamar bersifat rahasia. CV disimpan di container Blob **privat** dan hanya bisa diunduh lewat **SAS URL yang berlaku 15 menit**. Akses tanpa SAS atau dengan SAS kedaluwarsa harus ditolak.

### 7.1 Implementasi

**Storage:**
- `stk09kerjayuk` (StorageV2, Standard_LRS) dengan `allowBlobPublicAccess=false`, HTTPS-only, dan TLS 1.2.
- Container `cv-pelamar` dengan akses publik `None`. Nama `cv` ditolak Azure karena nama container minimal 3 karakter.

**Kode (PR #17):**
- `app/storage.py`: CV diunggah ke Blob saat lamaran dikirim.
- Endpoint baru `GET /api/v1/applications/{id}/cv-url?minutes=`. Endpoint ini membuat **service SAS** dengan izin baca saja, HTTPS saja, dan berlaku 15 menit (bisa lebih pendek, tidak bisa melebihi `CV_SAS_MINUTES`).
- Connection string hanya ada di App Setting `AZURE_STORAGE_CONNECTION_STRING`.
- 9 tes unit baru; total 33 tes lulus.

- [ ] stk09kerjayuk → Settings → Configuration (Allow Blob anonymous access: Disabled)
- [ ] Containers → cv-pelamar (Anonymous access level: Private, berisi blob .pdf)

### 7.2 Hasil uji di Azure (`scripts/uji-cv-sas.sh` terhadap URL produksi, 14 Des 2026)

| Akses | HTTP | Kode error Azure | Hasil |
| --- | --- | --- | --- |
| SAS 15 menit | 200 | – (SHA-256 unduhan = CV asli) | Diizinkan |
| Tanpa SAS | **409** | `PublicAccessNotPermitted` | Ditolak |
| SAS dengan `sig` diubah | **403** | `AuthenticationFailed` (*Signature did not match*) | Ditolak |
| SAS 1 menit, sebelum habis | 200 | – | Diizinkan |
| SAS 1 menit, setelah habis | **403** | `AuthenticationFailed` (*Signature not valid in the specified time frame*) | Ditolak |

**Mengapa tanpa SAS hasilnya 409, bukan 403.** Akses anonim dimatikan di tingkat **akun**. Karena itu Azure menolak permintaan anonim sebelum memeriksa container. Ini proteksi yang lebih kuat daripada container privat saja, karena tidak ada container yang bisa dijadikan publik. Kode **403 `AuthenticationFailed`** muncul pada SAS yang kedaluwarsa atau dipalsukan, sesuai syarat tantangan.

[Masa berlaku](../bukti/fase3/01-api-cv-url-json.png) · [CV sintetis](../bukti/fase3/02-pdf-lewat-sas.png) · [Akses anonim](../bukti/fase3/03-tanpa-sas-ditolak-409.png) · [SAS kedaluwarsa](../bukti/fase3/05-sas-kedaluwarsa-403.png)

**Catatan keamanan dan rencana perbaikan:**
- Gunakan CV sintetis selama pengujian. Autentikasi dan otorisasi akses CV harus tersedia sebelum menerima data pelamar nyata.
- Rencana: endpoint dibatasi untuk akun perusahaan pemilik lowongan, dan SAS diganti **user delegation SAS** dengan managed identity agar account key tidak diperlukan.

---

## Bab 8. Perbandingan IaaS vs PaaS dan Estimasi Biaya

### 8.1 Perbandingan berdasarkan pengalaman K09

| Aspek | IaaS (`vm-k09-kerjayuk`) | PaaS (`web-k09-kerjayuk` + `db-k09-kerjayuk`) |
| --- | --- | --- |
| Komponen yang dikelola tim | OS Ubuntu (patch keamanan), Docker Engine + Compose, swap, Nginx, container PostgreSQL (backup, upgrade, password), volume data, NSG, SSH key, disk | Kode aplikasi, App Settings, startup command. OS, runtime Python, sertifikat HTTPS, patch dan backup database dikelola Azure |
| Langkah deploy awal | 4 langkah (SSH key → NSG + 3 rule → `az vm create` → `setup-vm.sh`) | ± 9 langkah satu kali (Flexible Server, database, plan, Web App, App Settings, startup command, managed identity OIDC + federated credential, secret GitHub, Deployment Center) |
| Langkah deploy perubahan | 2: pipeline Jenkins TB1 build + push image, lalu SSH `docker compose pull && docker compose up -d` (manual) | 1: `git push` / merge PR ke `main`; lint, tes, dan deploy otomatis |
| Waktu nyata yang diukur | Dari nol sampai live **± 2 m 47 s** (VM 72 s + setup ± 95 s) | Push sampai live **114 s**; merge PR #17 sampai deploy selesai **90 s** |
| Cara melihat log | SSH, lalu `docker compose logs -f api` / `nginx`, `journalctl -u docker` | `az webapp log tail`, Portal *Log stream*, log run GitHub Actions per langkah |
| Cara scaling | Vertikal: `az vm resize` (VM restart, ada downtime). Horizontal: harus membangun VM Scale Set + Load Balancer dan memindahkan database keluar VM | Vertikal: ganti tier plan (F1 → B1 → S1) satu perintah. Horizontal: tambah instance / autoscale mulai S1. Database: ubah compute Flexible Server. F1 tidak bisa scale-out |
| Ketersediaan & data | Satu VM: database dan file di disk yang sama; backup manual | Backup otomatis 7 hari; CV di Blob terpisah dari server aplikasi |
| Kendala yang ditemui | B1s/B2s tidak tersedia untuk langganan di `indonesiacentral` → B2ats v2; RAM 887 MiB → perlu swap 2 GB; image hanya amd64 (ARM tidak bisa); port SSH perlu dibatasi IP | Batas F1 (60 menit CPU/hari, tanpa Always On, cold start); App Service tidak memakai Nginx → FastAPI harus menyajikan frontend; basic auth SCM dimatikan → pakai OIDC; error AADSTS700213 karena format subject OIDC baru GitHub; provider `Microsoft.DBforPostgreSQL` harus diregistrasi; beberapa flag Azure CLI 2.94 berubah |

### 8.2 Estimasi biaya bulanan

Estimasi berdasarkan [data Azure Retail Prices API](../bukti/tahap4/harga-retail-api-indonesiacentral.txt) tanggal 14 Desember 2026 untuk `indonesiacentral`, USD pay-as-you-go, 730 jam/bulan. Lihat [isian untuk dua simulasi](../bukti/tahap4/README.md).

- [ ] Azure Pricing Calculator — Skenario A (Skala Praktikum) + link estimasi
- [ ] Azure Pricing Calculator — Skenario B (Skala Produksi Kecil) + link estimasi

**Skenario A: Skala Praktikum** (konfigurasi yang benar-benar dipakai, menyala 24/7)

| Komponen | Harga satuan | Per bulan |
| --- | --- | --- |
| VM B2ats v2 Linux | $0,0107/jam | $7,81 |
| (alternatif VM B1s) | $0,0119/jam | ($8,69) |
| OS disk Standard SSD E4 (32 GB) | $2,40/bulan | $2,40 |
| IP publik Standard statis | $0,005/jam | $3,65 |
| App Service Linux F1 | gratis | $0,00 |
| PostgreSQL Flexible B1ms | $0,0234/jam | $17,08 |
| Storage database 32 GB | $0,1242/GB | $3,97 |
| Blob Hot LRS (1 GB + ± 2K operasi) | $0,018/GB | $0,02 |
| **Total jalur IaaS** | | **$13,86** |
| **Total jalur PaaS + Blob** | | **$21,08** |
| **Total keduanya** | | **± $34,94** |

Penghematan saat tidak dipakai:
- **VM deallocated:** compute berhenti ditagih; disk + IP tetap **$6,05/bulan**.
- **Flexible Server di-stop:** hanya storage **$3,97/bulan**. Server otomatis menyala lagi setelah 7 hari.

Simulasi 730 jam menghasilkan biaya disk, IP dan penyimpanan database sekitar US$10,02 per bulan meski compute dihentikan. Periksa durasi pemakaian, manfaat langganan dan biaya aktual di Cost Management. Peringatan US$10 tidak membatasi pemakaian.

**Skenario B: Skala Produksi Kecil** (24/7)

| Opsi | Komponen | Per bulan |
| --- | --- | --- |
| **B-IaaS** | VM B2s ($34,67) + Premium SSD P6 64 GB ($10,21) + IP statis ($3,65), PostgreSQL tetap di container + Blob 10 GB ($0,26) | **$48,79** |
| **B-PaaS hemat** | App Service B1 ($12,41) + Flexible B1ms 32 GB ($21,06) + Blob ($0,26) | **$33,73** |
| **B-PaaS tumbuh** | App Service S1 ($81,14) + Flexible B2s 32 GB ($72,30) + Blob ($0,26) | **$153,70** |

Biaya tersembunyi B-IaaS (tidak masuk kalkulator): waktu tim untuk patch OS, backup database manual, dan pemulihan bila VM rusak. Database berada di disk yang sama dengan aplikasi.

### 8.3 Rekomendasi arsitektur untuk startup KerjaYuk

Untuk tahap awal, KerjaYuk sebaiknya memakai **jalur PaaS: App Service Linux B1 + PostgreSQL Flexible Server B1ms + Blob Storage privat untuk CV**. Biayanya ± **$34/bulan**, lebih murah dari opsi VM B2s (± $49/bulan). Dengan biaya itu, tim mendapat backup database otomatis 7 hari, TLS ke database, sertifikat HTTPS bawaan, dan pipeline CI/CD yang sudah terbukti: perubahan kode sampai di pengguna dalam ± 2 menit tanpa SSH, dan deploy otomatis batal bila lint atau tes gagal. Tim kecil yang belum punya engineer operasional tidak perlu mengurus patch OS, swap, dan Docker seperti pada VM 1 GB yang kami jalankan. Kendala utama PaaS selama tugas ini (OIDC, registrasi provider, batas F1) hanya terjadi sekali saat setup, sedangkan beban operasional IaaS berulang setiap bulan.

Saat trafik tumbuh, jalur PaaS bisa dinaikkan bertahap tanpa mengubah arsitektur:
- App Service ke **S1** untuk autoscale dan *deployment slot* (deploy tanpa downtime).
- Flexible Server ke **B2s**, atau General Purpose bila CPU burst habis.

Jalur IaaS tetap berguna untuk lingkungan demo atau staging berbiaya rendah (B2ats v2 ± $14/bulan, dan hanya ± $6 saat deallocated), atau bila suatu saat butuh kontrol penuh atas OS. Sebelum produksi, dua hal wajib diperbaiki:
- Menambah autentikasi pada endpoint `cv-url`.
- Beralih ke user delegation SAS dengan managed identity.

---

## Bab 9. Kontribusi Anggota dan Kendala

### 9.1 Kontribusi

| Anggota (peran) | Jejak Azure (Activity Log `rg-k09-kerjayuk`) | Jejak Git |
| --- | --- | --- |
| Ahmad (PaaS) | Web App, PostgreSQL dan konfigurasi deployment. Cocokkan kontribusi lain dengan Activity log. | [PR #16](https://github.com/garda05/KerjaYuk/pull/16) dan [run footer](https://github.com/garda05/KerjaYuk/actions/runs/49284249256) |
| Naufal (IaaS) | Lengkapi bukti pekerjaan VM dan NSG dari Activity log. | Tambahkan commit atau PR setelah verifikasi. |
| Pasya (Azure Challenge dan laporan) | Lengkapi bukti pekerjaan Blob Storage dari Activity log. | Tambahkan commit atau PR setelah verifikasi. |
| Brilliant (Cloud Lead) | Lengkapi bukti pengelolaan resource group dari Activity log. | Tambahkan commit atau PR setelah verifikasi. |

- [ ] rg-k09-kerjayuk → Activity log, terlihat nama setiap anggota
- [ ] GitHub → Insights → Contributors atau daftar commit dengan nama setiap anggota

### 9.2 Kendala dan solusi

| Kendala | Solusi |
| --- | --- |
| B1s/B2s *NotAvailableForSubscription* di `indonesiacentral` | Cek `az vm list-skus`, pilih B2ats v2 (x86, non-zonal) |
| RAM VM 887 MiB untuk 3 container | Swap 2 GB + `vm.swappiness=10` di `setup-vm.sh` |
| `MissingSubscriptionRegistration` saat membuat Flexible Server | `az provider register -n Microsoft.DBforPostgreSQL --wait` |
| Flag Azure CLI 2.94 berubah (`--high-availability`, `--database-name`, `--public-access None`) | Pakai `--zonal-resiliency Disabled`, `db create`, `--public-access off` |
| Deploy GitHub Actions gagal AADSTS700213 | Subject federated credential disesuaikan ke format baru GitHub (`repo:owner@id/repo@id:environment:Production`) |
| App Service tidak memakai Nginx, frontend tidak tersaji | FastAPI me-mount folder `web/`, dengan route API tetap diprioritaskan |
| Nama container `cv` ditolak | Ganti `cv-pelamar` (minimal 3 karakter) |
| Git Bash mengubah path `/home/data/cv` menjadi path Windows | `MSYS_NO_PATHCONV=1` |
| Izin tim berbeda menurut lingkup | Cocokkan peran pada RG dengan akses yang diwarisi dari langganan. |

### 9.3 Lampiran bukti

[Indeks bukti K09](../bukti/README.md) memuat hasil IaaS, PaaS, tantangan Blob, simulasi biaya dan pemeriksaan akses.
