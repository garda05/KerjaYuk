# Fase 2 · Jalur PaaS K09 KerjaYuk (App Service F1 + PostgreSQL Flexible Server B1ms)

> Untuk mengecek deployment yang sudah ada, mulai dari [10 pemeriksaan manual](cek-manual.md). Catatan pembuatan berikut hanya untuk referensi. Menjalankannya lagi dapat mengganti konfigurasi dan rahasia.

Region `indonesiacentral` (lihat [hasil cek kesiapan](../panduan/kesiapan.md)). Perintah ditulis untuk Bash (Git Bash di laptop atau Cloud Shell Bash). Jalankan per blok dalam sesi yang sama.

> **Git Bash di Windows:** jalankan `export MSYS_NO_PATHCONV=1` lebih dulu. Tanpa itu, nilai seperti `/home/data/cv` diubah menjadi `C:/Program Files/Git/home/data/cv` sebelum sampai ke Azure (terjadi saat setup K09).

## 1. Kesiapan kode

| Pertanyaan | Hasil | Tindakan |
| --- | --- | --- |
| TLS ke Flexible Server | Driver `psycopg` (libpq) default `sslmode=prefer`. Teruji: dengan `PGSSLMODE=require`, koneksi tanpa TLS **ditolak**. | App Setting `PGSSLMODE=require` tanpa perubahan kode. Flexible Server juga mewajibkan TLS (`require_secure_transport=ON`). |
| Konfigurasi DB | `app/database.py` membaca `POSTGRES_HOST/PORT/DB/USER/PASSWORD` (atau `DATABASE_URL`) lewat `URL.create`, sehingga karakter khusus pada password aman. | Diisi di App Settings, tidak ada `.env` di repo. |
| Port | Aplikasi tidak mengikat port sendiri; port ditentukan perintah uvicorn. Image Python App Service meneruskan trafik ke port **8000** (default `PORT`/`WEBSITES_PORT`). | Startup command di bawah. |
| Startup command | Tanpa command, Oryx mencari `app.py`/`application.py` untuk Gunicorn+Flask. FastAPI butuh perintah eksplisit. | `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000` |
| Migrasi | Berjalan **otomatis saat start** (`lifespan` → `upgrade_database`), dan path Alembic dihitung dari `__file__`. | Cek di Log stream: `Running upgrade -> 0001_initial`. |
| Frontend | Di Docker, `web/` disajikan Nginx. App Service tidak punya Nginx, sehingga URL Web App hanya berisi API. | **Sudah diperbaiki** di branch `feature/app-service`: FastAPI menyajikan `web/` bila folder ada. Image Docker API tidak membawa `web/`, sehingga VM tetap memakai Nginx. Tes baru lulus (24/24). |
| Penyimpanan CV | `CV_STORAGE_PATH` default relatif ke folder app yang tidak permanen. | `CV_STORAGE_PATH=/home/data/cv` (`/home` persisten). Fase 3 memindahkannya ke Blob. |

## 2. Buat resource

```bash
RG=rg-k09-kerjayuk; LOC=indonesiacentral; TAGS="kelompok=K09 matakuliah=komputasi-awan"
DB=db-k09-kerjayuk; ASP=asp-k09-kerjayuk; WEB=web-k09-kerjayuk
read -rp 'Nama admin database baru: ' DBUSER
DBPASS=$(python -c 'import secrets; print(secrets.token_urlsafe(24) + "aA9!")')   # tidak pernah dicetak
```

**a. Flexible Server B1ms, storage minimum 32 GB, hanya layanan Azure (±5–10 menit)**

```bash
az postgres flexible-server create -g $RG -n $DB -l $LOC \
  --tier Burstable --sku-name Standard_B1ms --storage-size 32 --version 16 \
  --admin-user $DBUSER --admin-password "$DBPASS" \
  --public-access 0.0.0.0 --zonal-resiliency Disabled --storage-auto-grow Disabled \
  --backup-retention 7 --tags $TAGS --yes -o none
az postgres flexible-server db create -g $RG -s $DB --name kerjayuk -o none   # --database-name di create hanya untuk elastic cluster (CLI 2.94)
az postgres flexible-server firewall-rule list -g $RG -s $DB -o table
az postgres flexible-server parameter show -g $RG -s $DB -n require_secure_transport --query value -o tsv
```

`--public-access 0.0.0.0` hanya membuat rule *Allow public access from any Azure service*, tanpa IP lain.

**b. App Service Plan F1 Linux + Web App Python 3.12 (Publish: Code)**

```bash
az appservice plan create -g $RG -n $ASP -l $LOC --is-linux --sku F1 --tags $TAGS -o none
az webapp create -g $RG -p $ASP -n $WEB --runtime "PYTHON:3.12" --tags $TAGS --query defaultHostName -o tsv
az webapp update -g $RG -n $WEB --https-only true -o none
az webapp config set -g $RG -n $WEB --ftps-state Disabled --min-tls-version 1.2 \
  --startup-file "python -m uvicorn app.main:app --host 0.0.0.0 --port 8000" -o none
```

**c. App Settings (semua konfigurasi dan secret)**

```bash
az webapp config appsettings set -g $RG -n $WEB -o none --settings \
  POSTGRES_HOST=$DB.postgres.database.azure.com POSTGRES_PORT=5432 POSTGRES_DB=kerjayuk \
  POSTGRES_USER=$DBUSER "POSTGRES_PASSWORD=$DBPASS" PGSSLMODE=require \
  CV_STORAGE_PATH=/home/data/cv SCM_DO_BUILD_DURING_DEPLOYMENT=true
unset DBPASS
az webapp config appsettings list -g "$RG" -n "$WEB" --query "[].name" -o tsv
```

Simpan rahasia di App Settings. Tampilkan hanya nama pengaturan saat merekam layar.

## 3. Deployment Center + GitHub Actions (OIDC, dijalankan lewat CLI)

PR #16 (`feature/app-service`) di-merge ke `main` lebih dulu, agar run pertama sudah menyajikan frontend. Langkah berikut sama dengan opsi Portal **Deployment Center → GitHub Actions → User-assigned identity**, tetapi dijalankan dari terminal. Cara ini tidak membutuhkan publish profile atau basic auth SCM, yang tetap **nonaktif**.

```bash
ID=oidc-msi-k09-kerjayuk
az identity create -g $RG -n $ID -l $LOC --tags $TAGS
PRINCIPAL=$(az identity show -g $RG -n $ID --query principalId -o tsv)
az role assignment create --assignee-object-id $PRINCIPAL --assignee-principal-type ServicePrincipal \
  --role "Website Contributor" --scope $(az webapp show -g $RG -n $WEB --query id -o tsv)
az identity federated-credential create -g $RG --identity-name $ID -n github-kerjayuk-production \
  --issuer https://token.actions.githubusercontent.com \
  --subject "repo:garda05@42490125/KerjaYuk@1459695785:environment:Production" --audiences api://AzureADTokenExchange

# Operator yang mengelola workflow harus memiliki izin menulis GitHub Actions secrets.
az identity show -g $RG -n $ID --query clientId -o tsv | gh secret set AZUREAPPSERVICE_CLIENTID -R garda05/KerjaYuk
az account show --query tenantId -o tsv | gh secret set AZUREAPPSERVICE_TENANTID -R garda05/KerjaYuk
az account show --query id -o tsv       | gh secret set AZUREAPPSERVICE_SUBSCRIPTIONID -R garda05/KerjaYuk

# Workflow .github/workflows/main_web-k09-kerjayuk.yml (template Azure) di-push ke main, lalu sumbernya didaftarkan:
az webapp deployment source config -g $RG -n $WEB --repo-url https://github.com/garda05/KerjaYuk \
  --branch main --repository-type github --github-action true
```

**Subject OIDC:** GitHub kini mengirim subject berformat `repo:<owner>@<owner_id>/<repo>@<repo_id>:environment:Production`. Run pertama gagal dengan `AADSTS700213` karena credential masih memakai format lama `repo:garda05/KerjaYuk:...`. Salin subject persis dari log langkah `azure/login` (*Federated token details*), lalu jalankan `az identity federated-credential update`.

`--manual-integration` ditolak Azure untuk GitHub Actions, jadi flag itu tidak dipakai. Halaman **Deployment Center** di Portal menampilkan sumber GitHub `garda05/KerjaYuk`, branch `main`, build provider GitHub Actions. Ambil screenshot halaman ini.

**Review workflow `main_web-k09-kerjayuk.yml`:**

- [x] Trigger `push` ke `main` + `workflow_dispatch`.
- [x] `actions/setup-python` versi `3.12`, sama dengan runtime Web App.
- [x] Job build menjalankan Ruff + pytest. Deploy (`needs: build`) hanya jalan bila lulus.
- [x] Artefak tanpa `venv/` dan `tests/`, tetapi tetap memuat `app/`, `web/`, `migrations/`, `alembic.ini`, `requirements.txt`. File tersembunyi (`.git`, `.github`) tidak ikut.
- [x] Deploy memakai `azure/login@v2` (OIDC, `id-token: write`) + `azure/webapps-deploy@v3` dengan `app-name: web-k09-kerjayuk`.
- [x] Tidak ada secret/password di YAML, hanya `${{ secrets.AZUREAPPSERVICE_* }}`.
- [x] Tidak menyentuh `Dockerfile`, `compose*.yaml`, `nginx/`, `Jenkinsfile`, sehingga jalur IaaS dan Jenkins tidak berubah.

## 4. Migrasi dan seeder

**Migrasi** berjalan sendiri saat app start. Bukti: **Log stream** menampilkan `Running upgrade -> 0001_initial`, lalu `/health` mengembalikan `{"status":"ok","database":"ok"}`.

Pada pengujian K09, tim menjalankan `python -m app.seed` sekali lewat startup command sementara di App Service, lalu memulihkan perintah Uvicorn di bagian 2. Tidak perlu menambah IP laptop ke firewall. Untuk memeriksa hasilnya, buka daftar lowongan dan cari **Product Design Intern**.


## 5. Uji fitur dan bukti CI/CD

- `https://web-k09-kerjayuk.azurewebsites.net/health` → 200. Halaman `/` menampilkan portal dan lowongan contoh. Uji cari, kirim lamaran PDF, tolak duplikat, tolak lowongan kedaluwarsa, alur status, dan `/docs`.
- **CI/CD** — Bandingkan [sebelum](../bukti/fase2/04-footer-SEBELUM.png), [run GitHub Actions](https://github.com/garda05/KerjaYuk/actions/runs/49284249256) dan [sesudah](../bukti/fase2/07-footer-SESUDAH.png). Merge ke `main` memicu deployment otomatis.

## 6. Tata kelola dan biaya

```bash
az resource list -g $RG --query "[].id" -o tsv | while read -r id; do az tag update --resource-id "$id" --operation Merge --tags $TAGS -o none; done
az resource list -g $RG --query "[].{Nama:name, Tipe:type, Tag:tags}" -o table
```

- F1 gratis, tetapi kuota CPU 60 menit/hari, tanpa Always On (cold start lambat), tanpa slot.
- Periksa biaya dan sisa kredit di akun kelompok. Setelah pengujian, ikuti [prosedur penghentian](../panduan/demo.md).
- Jangan membuat Flexible Server kedua.
