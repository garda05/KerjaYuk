# Fase 3 · Tantangan Azure K09 KerjaYuk (Blob Storage privat + SAS)

> **Pasya** dapat [membuka hasil pengujian](../bukti/fase3/README.md) tanpa membuat ulang Storage. Uji otomatis menambah data pada target. Gunakan hanya lingkungan uji yang disepakati.

**Kebutuhan bisnis:** CV pelamar bersifat rahasia. CV disimpan di container Blob **privat** dan hanya bisa diunduh lewat **SAS URL berbatas waktu** (15 menit). URL tanpa SAS dan SAS yang sudah kedaluwarsa harus ditolak.

> **Nama container `cv-pelamar`, bukan `cv`.** Azure mewajibkan nama container 3–63 karakter, sehingga `cv` ditolak dengan `OutOfRangeInput`. Hal ini sudah terbukti saat diuji. Tulis alasan ini di laporan. Jika asprak tetap meminta nama lain, ubah App Setting `AZURE_STORAGE_CV_CONTAINER`.

## 0. Perubahan kode (repo KerjaYuk, branch `feature/cv-blob-sas-v2`)

| File | Isi |
| --- | --- |
| `app/storage.py` | Backend CV: folder lokal (default) atau Azure Blob bila `AZURE_STORAGE_CONNECTION_STRING` terisi. SAS dibuat dengan `generate_blob_sas`: hanya blob itu, hanya baca (`sp=r`), hanya HTTPS (`spr=https`), toleransi jam 5 menit di `st`. |
| `app/routes.py` | Upload lamaran memakai backend tersebut (blob dihapus lagi bila simpan ke database gagal). Endpoint baru `GET /api/v1/applications/{id}/cv-url?minutes=` mengembalikan `url`, `expires_at`, dan `valid_minutes`. |
| `requirements.txt` | `azure-storage-blob==12.31.1` |
| `compose.yaml`, `.env.example` | Meneruskan `AZURE_STORAGE_CONNECTION_STRING`, `AZURE_STORAGE_CV_CONTAINER`, `CV_SAS_MINUTES` (kosong = tetap volume lokal, sehingga VM tidak berubah). |
| `tests/test_cv_storage.py` | 9 tes: upload ke blob, default 15 menit, `minutes=1`, tolak `0`/`16`, 404, 501 tanpa Azure, isi query SAS, connection string tanpa AccountKey. |
| `scripts/uji-cv-sas.sh` | Skenario pembuktian (bagian 3). |

Konfigurasi produksi: `CV_SAS_MINUTES=15` menjadi masa berlaku default **sekaligus batas atas**. Untuk bukti kedaluwarsa, uji memakai `?minutes=1` tanpa mengubah App Settings. Connection string hanya ada di App Settings. `.env` sudah masuk `.gitignore`.

Integrasi sudah masuk ke `main` melalui [PR #17](https://github.com/garda05/KerjaYuk/pull/17). Gunakan data sintetis untuk semua pengujian.

## 1. Storage account dan container privat (Cloud Shell, PowerShell)

```powershell
$rg = 'rg-k09-kerjayuk'
$region = az group show -n $rg --query location -o tsv
$st = 'stk09kerjayuk'   # nama yang dipakai K09 (sudah dibuat 14 Des 2026); 3–24 huruf kecil/angka, unik global
$container = 'cv-pelamar'
az storage account check-name -n $st --query "{Nama:'$st',Tersedia:nameAvailable,Alasan:reason}" -o table

az storage account create -g $rg -n $st -l $region `
  --sku Standard_LRS --kind StorageV2 --access-tier Hot `
  --https-only true --min-tls-version TLS1_2 --allow-blob-public-access false `
  --tags kelompok=K09 matakuliah=komputasi-awan -o table

az storage container-rm create -g $rg --storage-account $st -n $container --public-access off -o none
```

Verifikasi (simpan output):

```powershell
az storage account show -g $rg -n $st --query "{Nama:name,AksesAnonimBlob:allowBlobPublicAccess,HttpsOnly:enableHttpsTrafficOnly,TLS:minimumTlsVersion,Tag:tags}" -o jsonc
az storage container-rm show -g $rg --storage-account $st -n $container --query "{Container:name,AksesPublik:publicAccess}" -o table
```

Hasil yang benar: `AksesAnonimBlob: false`, `HttpsOnly: true`, `AksesPublik: None`. `--allow-blob-public-access false` mematikan akses anonim untuk seluruh akun, sehingga container tidak bisa diubah menjadi publik secara tidak sengaja.

## 2. App Settings Web App (Cloud Shell, PowerShell)

Nilai connection string langsung dikirim ke App Settings tanpa pernah dicetak.

```powershell
$web = 'web-k09-kerjayuk'
$cs = az storage account show-connection-string -g $rg -n $st --query connectionString -o tsv
az webapp config appsettings set -g $rg -n $web -o none --settings "AZURE_STORAGE_CONNECTION_STRING=$cs" AZURE_STORAGE_CV_CONTAINER=$container CV_SAS_MINUTES=15
Remove-Variable cs

az webapp config appsettings list -g $rg -n $web --query "[?starts_with(name,'AZURE_STORAGE') || name=='CV_SAS_MINUTES'].name" -o tsv
```

Mengubah App Settings membuat Web App restart. Tunggu `/health` 200 sebelum menguji.

**VM (opsional):** agar jalur IaaS juga menyimpan CV di Blob, tambahkan tiga baris yang sama ke `/opt/kerjayuk/.env`, lalu jalankan `docker compose up -d`. Langkah ini membutuhkan image `build-*` yang sudah memuat kode ini. Jika baris tersebut tidak ditambahkan, VM tetap memakai volume `cv_data_volume`.

## 3. Skenario pengujian cepat

**a. Otomatis (Git Bash di laptop atau Cloud Shell Bash, dari root repo KerjaYuk)**

```bash
BASE_URL=https://web-k09-kerjayuk.azurewebsites.net bash scripts/uji-cv-sas.sh
```

Durasi sekitar 1,5 menit. Nilai `sig=` di output disamarkan.

| Langkah | Yang dilakukan | Hasil wajib |
| --- | --- | --- |
| 1 | Membuat lowongan dan mengirim lamaran dengan CV PDF sintetis | Lamaran dibuat, nama blob tercetak |
| 2 | `cv-url` default (15 menit) lalu unduh | **200**, SHA-256 unduhan = CV asli |
| 3 | URL blob yang sama **tanpa SAS** | **Ditolak 4xx**. Di akun K09 hasilnya **409 `PublicAccessNotPermitted`** (lihat catatan di bawah tabel) |
| 4 | SAS dengan signature diubah | **403 AuthenticationFailed** |
| 5 | `cv-url?minutes=1`, diunduh langsung | **200** |
| 6 | SAS **yang sama** diakses lagi setelah `expires_at` + 15 detik | **403 AuthenticationFailed**; detail error menyebut waktu kedaluwarsa SAS |

Skrip sudah dijalankan penuh dengan emulator Azurite dan semua langkah LULUS. Azurite mengembalikan kode `AuthorizationFailure` di tempat `AuthenticationFailed`, dan skrip mencatat perbedaan ini. Hasil di Azure asli dari langkah 3 dan 6 inilah yang menjadi bukti laporan.

**Hasil di Azure asli (uji langsung ke `stk09kerjayuk`, 14 Des 2026 19:26 WIB, file [hasil uji langsung](../bukti/fase3/uji-sas-langsung-storage.txt)):**

| Akses | HTTP | Kode error | Hasil |
| --- | --- | --- | --- |
| Tanpa SAS | 409 | `PublicAccessNotPermitted` — *Public access is not permitted on this storage account.* | Ditolak |
| SAS 15 menit | 200 | – (SHA-256 cocok) | Diizinkan |
| SAS dengan `sig` diubah | 403 | `AuthenticationFailed` | Ditolak |
| SAS 1 menit, sebelum habis | 200 | – | Diizinkan |
| SAS 1 menit, 15 detik sesudah habis | 403 | `AuthenticationFailed` — *Signature not valid in the specified time frame* | Ditolak |

**Mengapa tanpa SAS hasilnya 409, bukan 403.** Akses anonim dimatikan di tingkat **akun** (`allowBlobPublicAccess=false`). Azure menolak permintaan anonim sebelum memeriksa container atau blob, dengan kode `PublicAccessNotPermitted` (409). Ini lapisan proteksi yang lebih kuat daripada container privat saja (yang memberi 403/404), karena container tidak bisa dijadikan publik sama sekali. Kode **403 `AuthenticationFailed`** muncul pada SAS yang kedaluwarsa atau dipalsukan, sesuai syarat tantangan.

**b. Manual lewat browser (untuk screenshot)**

1. Gunakan lamaran sintetis milik tim dari sesi pengujian. Minta URL untuk data tersebut lewat endpoint `cv-url` pada halaman `/docs`.
2. Buka `url` di tab baru: PDF tampil.
3. Hapus semua bagian setelah `?` lalu Enter: XML error, akses ditolak.
4. Ulangi langkah 1 dengan `minutes = 1`, buka URL-nya (PDF tampil), tunggu sampai lewat `expires_at`, lalu **refresh**: XML `<Code>AuthenticationFailed</Code>` dengan detail waktu kedaluwarsa.

**Samarkan nilai `sig=` di address bar dan di respons Swagger sebelum screenshot masuk laporan.** SAS token yang terlihat mengurangi nilai Tata kelola & keamanan hingga 50%.

## 4. Bukti yang disimpan

- [ ] **Storage account → Overview**: nama `stk09kerjayuk`, region `indonesiacentral`, tag `kelompok=K09` dan `matakuliah=komputasi-awan`.
- [ ] **Storage account → Settings → Configuration**: *Allow Blob anonymous access* **Disabled**, *Secure transfer required* **Enabled**, TLS 1.2.
- [ ] **Containers**: `cv-pelamar` dengan *Anonymous access level* **Private**, berisi blob `<uuid>.pdf` hasil uji.
- [ ] **Web App → Environment variables → App settings**: tiga setting di atas dengan connection string **disembunyikan** (jangan klik *Show value*).
- [x] Output verifikasi bagian 1 dan 2 (connection string tampil sebagai `<disamarkan>`).
- [x] Output lengkap `scripts/uji-cv-sas.sh` sampai `LULUS` dan tabel ringkasan.
- [x] Screenshot browser bagian 3b: PDF terbuka lewat SAS, error tanpa SAS, dan `AuthenticationFailed` setelah kedaluwarsa (address bar disamarkan, jam terlihat).
- [x] Run GitHub Actions hijau yang men-deploy commit ini (run 49286201685) dan link PR #17 `feature/cv-blob-sas-v2`. Bukti otomatis lain ada di [folder bukti](../bukti/fase3/README.md).

**Batasan demo.** Gunakan data sintetis. Sebelum menerima CV nyata, batasi akses unduhan ke pihak yang berhak dan pertimbangkan user delegation SAS melalui managed identity.

**Microsoft Learn**: [Storage account CLI](https://learn.microsoft.com/en-us/cli/azure/storage/account#az-storage-account-create) · [Container naming](https://learn.microsoft.com/en-us/rest/api/storageservices/naming-and-referencing-containers--blobs--and-metadata) · [Cegah akses anonim](https://learn.microsoft.com/en-us/azure/storage/blobs/anonymous-read-access-prevent) · [Service SAS](https://learn.microsoft.com/en-us/rest/api/storageservices/create-service-sas) · [App settings](https://learn.microsoft.com/en-us/azure/app-service/configure-common)
