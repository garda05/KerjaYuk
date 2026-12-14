# Demo dan penghematan

Tentukan siapa yang menyalakan setiap layanan. Umumkan di grup sebelum menghentikannya. Gunakan akun sendiri agar setiap operasi muncul di Activity log.

## Periksa kondisi

Buka PowerShell dengan Azure CLI yang sudah login, atau Cloud Shell PowerShell. Pastikan kamu berada di langganan kelompok.

```powershell
$rg = 'rg-k09-kerjayuk'
$db = 'db-k09-kerjayuk'
$web = 'web-k09-kerjayuk'
$vm = 'vm-k09-kerjayuk'
az account show --query name -o tsv
az group show -n $rg --query "{Nama:name,Region:location}" -o table
az postgres flexible-server show -g $rg -n $db --query state -o tsv
az vm get-instance-view -g $rg -n $vm --query "instanceView.statuses[?starts_with(code, 'PowerState/')].displayStatus" -o tsv
```

Hentikan langkah jika langganan atau resource group salah. Jalankan hanya bagian yang akan didemokan. Compute aktif memakai kredit.

## PaaS

Jika PostgreSQL berstatus **Stopped**, jalankan perintah berikut. Tunggu **Ready** sebelum melanjutkan. Restart Web App memutus layanan sebentar.

```powershell
az postgres flexible-server start -g $rg -n $db --only-show-errors -o none
az postgres flexible-server show -g $rg -n $db --query state -o tsv
```

```powershell
az webapp restart -g $rg -n $web
Invoke-RestMethod "https://$web.azurewebsites.net/health"
```

Ikuti [daftar cek PaaS](../paas/cek-manual.md). Siapkan tangkapan layar status Ready dan respons health saat layanan masih aktif. Untuk tantangan Blob, gunakan [bukti SAS](../bukti/fase3/README.md).

## IaaS

Jika VM belum menyala, jalankan blok ini. Tunggu container siap. Catat alamat VM di salinan laporan privat.

```powershell
az vm start -g $rg -n $vm
$ip = az vm show -g $rg -n $vm -d --query publicIps -o tsv
Invoke-RestMethod "http://$ip/health"
```

Jangan menjalankan ulang setup pada VM untuk sekadar demo. Akses SSH memerlukan kunci pribadi yang sesuai dan IP yang diizinkan. Hubungi pengelola VM bila akses belum tersedia.

## Selesai

Pastikan anggota lain sudah selesai, lalu hentikan layanan yang digunakan. Jalankan kembali bagian **Periksa kondisi** untuk memastikan hasilnya **Stopped** dan **VM deallocated**.

```powershell
az postgres flexible-server stop -g $rg -n $db -o none
az vm deallocate -g $rg -n $vm
```

Disk, IP dan penyimpanan tetap dapat memakan kredit. Pantau Cost Management dan pastikan layanan tersedia lagi saat penilaian. Koordinasikan penghapusan RG dengan pemilik langganan setelah nilai diumumkan.
