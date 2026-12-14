# Fase 0 · K09 KerjaYuk

> **Panduan untuk setup awal.** RG sudah ada. Untuk akses saat ini lihat [hasil pemeriksaan IAM](../bukti/tahap5/README.md). Tidak perlu mengulang pembuatan atau pemberian role.

Pemilik langganan masuk sebagai **Owner** di [Azure Portal](https://portal.azure.com) → **Cloud Shell** → **PowerShell**. Saat pertama kali, pilih **No storage account required**. Jalankan per blok dalam sesi yang sama. Jika ada error, perbaiki sebelum lanjut.

## 1. Cek region Azure for Students

```powershell
az account list -o table
$sub = Read-Host 'Subscription ID Azure for Students'
az account set --subscription $sub
az account show --query "{Nama:name,ID:id,Status:state}" -o table
az policy assignment list --filter "atScope()" --query "[?displayName=='Allowed resource deployment regions'].parameters" -o jsonc
```

Pastikan ID benar dan status **Enabled**. Jika hasil policy kosong, cek **Policy → Assignments** pada langganan tadi → **Allowed resource deployment regions → Parameters → Allowed locations**. Pilih kode region dari daftar yang mendukung ukuran VM tim, App Service Linux F1, dan Flexible Server B1ms. Cek ketersediaan di formulir pembuatan tiap layanan.

## 2. Buat resource group (RG)

```powershell
$rg = 'rg-k09-kerjayuk'
$region = Read-Host 'Kode region yang diizinkan'
az group create -n $rg -l $region --tags kelompok=K09 matakuliah=komputasi-awan
```

**Portal** → Resource groups → Create → pilih langganan, nama, dan region → Tags → Review + create → Create.

Uji dengan membuat satu Storage Account sementara di RG dan region itu. Jika berhasil, hapus **hanya akun uji**. Pasang kedua tag pada setiap resource yang mendukung tag. Tag RG tidak diwariskan otomatis.

## 3. Beri tiga anggota akses Contributor

Masukkan alamat login kampus (UPN) yang dikenali Microsoft Entra di direktori langganan.

```powershell
$scope = az group show -n $rg --query id -o tsv
foreach ($nama in 'Brilliant','Naufal','Pasya') {   # Ahmad adalah Owner langganan
    $upn = Read-Host "Email kampus $nama"
    az role assignment create --assignee $upn --role Contributor --scope $scope -o none
}
az role assignment list --scope $scope --role Contributor -o table
```

**Portal** → buka RG → Access control (IAM) → Add → Add role assignment → Contributor → Members → Select members → pilih tiga akun → Review + assign. Pastikan ketiganya bisa membuka RG. Jika akun tak ditemukan, cek direktori dan UPN. Jika akses tamu diblokir kampus, hubungi asprak.

## 4. Pasang budget US$10

Buka **rg-k09-kerjayuk → Cost Management → Budgets → + Add**. Pastikan scope hanya RG ini.

1. Beri nama `budget-k09-kerjayuk`. Pilih **Monthly** (saran), mulai bulan ini hingga lewat demo. Isi **10** jika mata uang USD.
2. Pilih **Next**. Buat dua baris **Actual** dengan ambang **50% (US$5)** dan **90% (US$9)**.
3. Isi **Alert recipients** dengan email pemilik langganan → **Create**. Buka lagi untuk memastikan kedua ambang tersimpan.

Budget mengirim peringatan dan tidak menghentikan layanan. Biaya dievaluasi harian. Pada langganan baru, Cost Management bisa memerlukan hingga 48 jam untuk aktif.

## 5. Tiga tangkapan layar utama

- [ ] **RG → Overview** menampilkan `rg-k09-kerjayuk`, region dan kedua tag. Ambil ulang setelah deployment agar daftar resource dan tag tiap resource terlihat. Tambahkan kolom tag bila perlu.
- [ ] **IAM → Role assignments** menampilkan ketiga anggota beserta role aktual dan scope **This resource**. Target tugas adalah Contributor. Cocokkan dengan [hasil IAM](../bukti/tahap5/README.md).
- [ ] **Budgets → budget-k09-kerjayuk** menampilkan scope RG, US$10, kedua ambang Actual dan penerima email. Buka pengaturan alert bila detail tersembunyi.

Pastikan nama `k09-kerjayuk` terlihat di setiap gambar. Catat pemilik, seluruh region yang diizinkan, region pilihan, dan sisa kredit dari **Education → Overview** di README privat dan laporan kelas. Jangan tampilkan password, connection string, atau token SAS di laporan maupun repositori.

**Acuan tugas** — Panduan Tugas Besar 2, hlm. 3–4 dan 10. Rubrik menilai isi bukti, tanpa menentukan jumlah gambar.

**Microsoft Learn** — [Cloud Shell](https://learn.microsoft.com/en-us/azure/cloud-shell/get-started/ephemeral) · [Policy](https://learn.microsoft.com/en-us/cli/azure/policy/assignment#az-policy-assignment-list) · [RG](https://learn.microsoft.com/en-us/cli/azure/group#az-group-create) · [Tag](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources) · [IAM](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments-cli) · [Budget](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets) · [Kredit](https://learn.microsoft.com/en-us/azure/education-hub/navigate-costs)
