# Tahap 4 — Isian Azure Pricing Calculator

> Angka di bawah adalah catatan simulasi per 14 Desember 2026. Periksa ulang estimasi dan mata uang di kalkulator sebelum pengumpulan.

Semua item: **Region = Indonesia Central**, mata uang USD, 730 jam/bulan, pay-as-you-go (tanpa Savings plan/Reserved). Angka "Target" berasal dari Retail Prices API ([harga-retail-api-indonesiacentral.txt](harga-retail-api-indonesiacentral.txt)). Hasil kalkulator bisa berbeda beberapa sen.

Kalkulator: https://azure.microsoft.com/en-us/pricing/calculator/ → buat **2 estimate** lewat tab *Your Estimate* → *+ New estimate*, lalu klik **Rename**: `K09 Skala Praktikum` dan `K09 Produksi Kecil`.

## Estimate 1: `K09 Skala Praktikum`

| # | Produk (cari di kotak search) | Isian | Target/bulan |
| --- | --- | --- | --- |
| 1 | Virtual Machines | OS Linux, Ubuntu, Tier Standard, Instance **B2ats v2** (2 vCPU, 1 GB), 1 VM × 730 jam; Managed Disks: Standard SSD **E4** 32 GB × 1; tanpa Savings plan | VM $7,81 + disk $2,40 |
| 2 | IP Addresses | Standard (ARM), IPv4 Static, 1 × 730 jam | $3,65 |
| 3 | App Service | OS Linux, Tier **Free**, Instance **F1**, 1 instance | $0,00 |
| 4 | Azure Database for PostgreSQL | Deployment **Flexible Server**, Tier **Burstable**, Instance **B1MS**, 1 server × 730 jam, HA off, Storage **32 GB**, Backup 0 GB tambahan | $17,08 + $3,97 |
| 5 | Storage Accounts | Type Block Blob Storage, Performance Standard, Account kind General Purpose V2, Hierarchical namespace off, Access tier **Hot**, Redundancy **LRS**, Capacity **1 GB**, Write ops 1 (×10K), Read ops 1 (×10K), lainnya 0 | ± $0,05 |
|  | **Total** | | **± $34,9** |

## Estimate 2: `K09 Produksi Kecil`

Masukkan ketiga opsi dalam satu estimate. Ganti nama tiap kartu (ikon pensil di judul kartu) dengan awalan `[IaaS]`, `[PaaS-B1]`, `[PaaS-S1]` agar mudah dibaca. Laporan membandingkan subtotal tiap opsi, bukan total estimate.

| # | Opsi | Produk | Isian | Target/bulan |
| --- | --- | --- | --- | --- |
| 1 | [IaaS] | Virtual Machines | Linux Ubuntu, **B2s** (2 vCPU, 4 GB), 730 jam; Managed Disks Premium SSD **P6** 64 GB | $34,67 + $10,21 |
| 2 | [IaaS] | IP Addresses | Standard IPv4 Static, 730 jam | $3,65 |
| 3 | [PaaS-B1] | App Service | Linux, Tier **Basic**, **B1**, 1 instance | $12,41 |
| 4 | [PaaS-B1] | Azure Database for PostgreSQL | Flexible, Burstable **B1MS**, 32 GB | $21,06 |
| 5 | [PaaS-S1] | App Service | Linux, Tier **Standard**, **S1**, 1 instance | $81,14 |
| 6 | [PaaS-S1] | Azure Database for PostgreSQL | Flexible, Burstable **B2S**, 32 GB | $72,30 |
| 7 | semua | Storage Accounts | Block Blob, GPv2, Hot, LRS, **10 GB**, Write 1 (×10K), Read 10 (×10K) | ± $0,26 |

Subtotal: [IaaS] + Blob **± $48,8** · [PaaS-B1] + Blob **± $33,7** · [PaaS-S1] + Blob **± $153,7**

## Setelah selesai

1. Di bagian bawah tiap estimate, klik **Share** → **Copy** (link publik estimate). Tempel link-nya ke Bab 8.2 laporan.
2. Screenshot bagian ringkasan (daftar item + *Estimated monthly cost*) untuk kedua estimate.
3. Opsional: **Export** → Excel, simpan ke folder ini.

Catatan: harga B1s/B2s tetap muncul di kalkulator walaupun untuk langganan K09 ukuran itu *NotAvailableForSubscription* di Indonesia Central. Kalkulator tidak mengecek ketersediaan per langganan.
