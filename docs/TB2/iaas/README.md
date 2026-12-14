# Fase 1 · Jalur IaaS K09 KerjaYuk (Azure VM + Docker Compose)

> **Naufal** dapat langsung [meninjau hasil IaaS](../bukti/fase1/README.md). Jalankan provisioning hanya untuk VM baru. Uji persistensi menghentikan container sementara dan uji restart memulai ulang VM.

VM `vm-k09-kerjayuk` berada di `rg-k09-kerjayuk`. Image berasal dari pipeline Jenkins TB1 di Docker Hub. Salin ketiga file berikut ke folder yang sama di VM.

| File | Fungsi | Dijalankan di |
| --- | --- | --- |
| [iaas/compose.azure.yaml](compose.azure.yaml) | Override Compose: Nginx dibuka di port 80 publik | VM (disalin oleh `setup-vm.sh`) |
| [iaas/setup-vm.sh](setup-vm.sh) | Swap 2 GB, Docker, clone repo, `.env`, `docker compose pull && docker compose up -d`, seeder | VM, sekali |
| [iaas/test-iaas.sh](test-iaas.sh) | Uji persistensi dan uji restart VM | VM |

## 0. Hasil inspeksi repository

- Repo: `https://github.com/garda05/KerjaYuk` (publik). Stack: FastAPI (`api`), PostgreSQL 16 (`db`), Nginx + frontend (`nginx`).
- Image Docker Hub dari stage **Push Image** Jenkins: `garda05/kerjayuk-api` dan `garda05/kerjayuk-nginx`, tag `latest` dan `build-<no>-<sha8>`. Tag saat pengujian: `build-28-750933ba` (= `latest`). Keduanya **linux/amd64**, jadi pilih ukuran VM x86 dan **jangan pilih B2pts v2 (ARM)**.
- `compose.yaml` sendiri masih memakai `build:`. Pengganti image Docker Hub ada di `compose.deploy.yaml` (`build: !reset null`), yang juga menaruh `db` di network `backend` internal tanpa port host. Di `compose.yaml`, Nginx hanya terbuka di `127.0.0.1:8000`. Karena itu `compose.azure.yaml` mengganti port Nginx menjadi `80:80`.
- Di VM, `.env` berisi `COMPOSE_FILE=compose.yaml:compose.deploy.yaml:compose.azure.yaml`, sehingga perintah wajib `docker compose pull && docker compose up -d` dapat dijalankan apa adanya.
- Data persisten: volume `postgres_data` (database) dan `cv_data_volume` (CV PDF). Semua service memakai `restart: unless-stopped`.

## 1. Buat SSH key ed25519 (di laptop, PowerShell)

Private key tetap di laptop. Cloud Shell tanpa storage bersifat sementara, sehingga key yang dibuat di sana akan hilang.

```powershell
ssh-keygen -t ed25519 -a 100 -f "$HOME\.ssh\id_ed25519_k09" -C "k09-kerjayuk"
ssh-keygen -lf "$HOME\.ssh\id_ed25519_k09.pub"          # harus tertulis (ED25519)
Get-Content "$HOME\.ssh\id_ed25519_k09.pub" | Set-Clipboard
```

## 2. Buat NSG dan VM (Azure Cloud Shell, PowerShell)

Jalankan per blok dalam sesi yang sama.

**a. Variabel dan cek ukuran VM**

```powershell
$rg = 'rg-k09-kerjayuk'
$region = az group show -n $rg --query location -o tsv
$vm = 'vm-k09-kerjayuk'
$nsg = 'nsg-k09-kerjayuk'
$size = 'Standard_B2ats_v2'        # alternatif: Standard_B1s, Standard_B2s
$diskSku = 'StandardSSD_LRS'       # Premium_LRS + 64 GB bila jatah gratis P6 masih berlaku
$pub = Read-Host 'Tempel isi id_ed25519_k09.pub'
$sshSource = Read-Host 'Alamat IPv4 publik laptop tanpa prefiks'
if ($sshSource -notmatch '^\d{1,3}(\.\d{1,3}){3}$') { throw 'Masukkan satu alamat IPv4' }
$sshSource = "$sshSource/32"

az vm list-skus -l $region --size Standard_B --query "[?name=='Standard_B2ats_v2'||name=='Standard_B1s'||name=='Standard_B2s'].{Ukuran:name,Batasan:join(',',restrictions[].reasonCode)}" -o table
```

Ukuran dengan kolom **Batasan** kosong berarti tersedia. Jika `$size` dibatasi, ganti dengan ukuran lain dari tabel.

**b. NSG: hanya 22, 80, 443**

```powershell
az network nsg create -g $rg -n $nsg -l $region --tags kelompok=K09 matakuliah=komputasi-awan -o none
az network nsg rule create -g $rg --nsg-name $nsg -n Allow-SSH   --priority 100 --direction Inbound --access Allow --protocol Tcp --source-address-prefixes $sshSource --destination-port-ranges 22  -o none
az network nsg rule create -g $rg --nsg-name $nsg -n Allow-HTTP  --priority 110 --direction Inbound --access Allow --protocol Tcp --source-address-prefixes Internet   --destination-port-ranges 80  -o none
az network nsg rule create -g $rg --nsg-name $nsg -n Allow-HTTPS --priority 120 --direction Inbound --access Allow --protocol Tcp --source-address-prefixes Internet   --destination-port-ranges 443 -o none
az network nsg rule list -g $rg --nsg-name $nsg --include-default -o table
```

Tidak ada rule untuk 5432. Rule bawaan `DenyAllInBound` menolak port lainnya.

**c. VM Ubuntu 24.04 + IP publik statis**

```powershell
az vm create -g $rg -n $vm -l $region `
  --image Ubuntu2404 --size $size `
  --admin-username azureuser --authentication-type ssh --ssh-key-values $pub `
  --nsg $nsg --vnet-name vnet-k09-kerjayuk --subnet snet-k09-kerjayuk `
  --public-ip-address pip-vm-k09-kerjayuk --public-ip-sku Standard --public-ip-address-allocation static `
  --nic-delete-option Delete --os-disk-name osdisk-vm-k09-kerjayuk --storage-sku $diskSku --os-disk-delete-option Delete `
  --tags kelompok=K09 matakuliah=komputasi-awan -o table
```

IP statis tetap sama setelah VM di-deallocate, sehingga URL VM di laporan tetap berlaku saat penilaian.

**d. Tag semua resource, lalu catat IP**

```powershell
az resource list -g $rg --query "[].id" -o tsv | ForEach-Object { az tag update --resource-id $_ --operation Merge --tags kelompok=K09 matakuliah=komputasi-awan -o none }
az resource list -g $rg --query "[].{Nama:name,Tipe:type,Tag:tags}" -o table
$ip = az vm show -d -g $rg -n $vm --query publicIps -o tsv
"URL VM: http://$ip   SSH: ssh -i ~/.ssh/id_ed25519_k09 azureuser@$ip"
```

Opsional, untuk menghemat kredit: `az vm auto-shutdown -g $rg -n $vm --time 1600` (16.00 UTC = 23.00 WIB).

## 3. Setup VM dan pengujian

**a. Salin skrip lalu SSH (di laptop, PowerShell)**

```powershell
Set-Location docs/TB2/iaas   # dari root clone KerjaYuk
$ip = '<IP_PUBLIK_VM>'
$key = "$HOME\.ssh\id_ed25519_k09"
scp -i $key setup-vm.sh test-iaas.sh compose.azure.yaml "azureuser@${ip}:~/"
ssh -i $key "azureuser@$ip"
```

**b. Setup (di VM)**

```bash
sudo bash ~/setup-vm.sh
exit
```

Setelah login ulang, gunakan grup Docker untuk mencoba langkah di bawah. File shell dalam repository memakai LF.

**c. Perintah wajib dan bukti dasar (di VM)**

```bash
cd /opt/kerjayuk
docker compose pull && docker compose up -d
docker compose ps
docker compose images
curl -i http://127.0.0.1/health
sudo ss -tlnp | grep -E ':(22|80|443|5432)\b'      # 5432 tidak boleh muncul
```

**d. Uji persistensi (di VM)**

```bash
bash ~/test-iaas.sh persist
```

Skrip membuat perusahaan, lowongan, dan lamaran dengan CV PDF, lalu menjalankan `docker compose down`, kemudian `docker compose up -d`. Setelah itu skrip memastikan baris PostgreSQL dan SHA-256 file CV tetap sama. Hasil yang diharapkan diakhiri `LULUS:`.

**e. Uji restart VM**

```bash
bash ~/test-iaas.sh before-reboot      # di VM, catat data penanda + boot_id
```

Restart dari **Portal → vm-k09-kerjayuk → Restart** (lebih baik, karena tercatat di Activity log) atau dari Cloud Shell: `az vm restart -g $rg -n $vm`. Jangan menjalankan perintah docker setelah VM menyala. SSH lagi, lalu:

```bash
bash ~/test-iaas.sh after-reboot       # boot_id harus berubah, 3 container hidup sendiri, data tetap ada
```

**f. Stop (deallocate) setelah semua bukti tersimpan (Cloud Shell)**

```powershell
az vm deallocate -g $rg -n $vm
az vm get-instance-view -g $rg -n $vm --query "instanceView.statuses[1].displayStatus" -o tsv   # VM deallocated
```

Untuk penilaian, jalankan `az vm start -g $rg -n $vm`. Container hidup otomatis, sama seperti pada uji restart.

## 4. Bukti yang wajib disimpan sebelum deallocate

Simpan output terminal sebagai teks (salin ke `.txt`) **dan** screenshot. Pastikan `k09-kerjayuk` terlihat di setiap screenshot. Jangan tampilkan isi `.env` atau password.

**Screenshot Portal / browser**

- [ ] **VM → Overview**: nama `vm-k09-kerjayuk`, status Running, ukuran, Ubuntu 24.04, region, IP publik, tag.
- [ ] **VM → Networking → Network settings** (atau **nsg-k09-kerjayuk → Inbound security rules**): hanya 22, 80, 443, ditambah rule bawaan `DenyAllInBound`.
- [ ] **Browser `http://<IP>/`**: portal KerjaYuk dengan lowongan contoh, dengan address bar terlihat.
- [ ] **Browser `http://<IP>/health`**: `{"status":"ok","database":"ok"}`.
- [ ] **Docker Hub → garda05/kerjayuk-api dan kerjayuk-nginx → Tags**: digest cocok dengan output digest dari `setup-vm.sh`.
- [ ] **RG → Activity log**: operasi *Restart Virtual Machine* (bukti uji restart) beserta pelakunya.
- [ ] **RG → Overview** dengan kolom tag: VM, disk, NIC, NSG, IP publik, dan VNet beserta kedua tag.
- [ ] Setelah deallocate: **VM → Overview** berstatus *Stopped (deallocated)*.

**Output terminal**

- [ ] `ssh-keygen -lf ...pub` yang menunjukkan `(ED25519)` dan output tabel `az vm create`.
- [ ] `az network nsg rule list ... --include-default -o table`.
- [ ] Log `setup-vm.sh`: blok swap (`free -h`, `swapon --show` menunjukkan 2 GB), versi Docker/Compose, dan digest image.
- [ ] `docker compose pull && docker compose up -d`: terlihat *Pulled* dari `garda05/...`, tanpa baris *Building*.
- [ ] `docker compose ps` (tiga service *healthy*; `db` tanpa kolom PORTS) dan `docker compose images`.
- [ ] `sudo ss -tlnp` tanpa 5432. Dari laptop, `Test-NetConnection <IP> -Port 5432` menghasilkan `TcpTestSucceeded : False`, sedangkan `-Port 80` menghasilkan `True`.
- [ ] Output penuh `test-iaas.sh persist` sampai `LULUS`.
- [ ] Output penuh `test-iaas.sh before-reboot` dan `after-reboot` sampai `LULUS` (boot_id berbeda, `docker.service enabled`).
- [ ] `az vm deallocate` + `displayStatus` = `VM deallocated`.

**Catat untuk laporan kelas dan tabel IaaS vs PaaS**: IP publik/URL VM, ukuran VM dan region, tag image yang berjalan (`build-…`), waktu dari `az vm create` sampai `/health` 200, jumlah langkah deploy, cara melihat log (`docker compose logs`), dan biaya per jam VM + disk + IP publik. IP publik dan disk tetap ditagih saat VM deallocated.

> Gunakan data sintetis untuk demo dan simpan IP serta bukti akses lengkap di arsip internal kelas.

**Microsoft Learn**: [VM CLI](https://learn.microsoft.com/en-us/cli/azure/vm#az-vm-create) · [SSH key](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/create-ssh-keys-detailed) · [NSG rule](https://learn.microsoft.com/en-us/cli/azure/network/nsg/rule) · [Deallocate](https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing) · [Docker Engine Ubuntu](https://docs.docker.com/engine/install/ubuntu/) · [Compose merge](https://docs.docker.com/reference/compose-file/merge/)
