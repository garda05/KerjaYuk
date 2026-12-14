# Hasil Cek Kesiapan Azure for Students · K09 KerjaYuk

Dicek lewat Azure CLI 2.94.1 pada 14 Desember 2026. Semua perintah hanya membaca data.

## Langganan

| Item | Hasil |
| --- | --- |
| Pemilik langganan | Ahmad |
| Langganan | Azure for Students, status **Enabled** |
| Sisa kredit | Cantumkan dari Education → Overview di README privat dan laporan kelas. |
| Policy | `Allowed resource deployment regions` pada scope langganan |
| Region yang diizinkan | `eastasia`, `malaysiawest`, `indiasouthcentral`, `indonesiacentral`, `japaneast` |

## Ketersediaan tier wajib per region

| Region | VM B2ats v2 (x86) | VM B1s / B2s | App Service F1 Linux | PostgreSQL Flexible B1ms |
| --- | --- | --- | --- | --- |
| **indonesiacentral** | Ya, tanpa zona (zona 1 dan 3 dibatasi) | Tidak (`Location` restricted) | Ya | Ya |
| malaysiawest | Ya, tanpa zona (zona 2 dibatasi) | Tidak | Ya | Ya |
| eastasia | Ya | Tidak | Ya | Ya |
| japaneast | Ya, tanpa zona (zona 1 dan 2 dibatasi) | Tidak | Ya | Ya |
| indiasouthcentral | Ya | Ya | Ya | Ya |

B2pts v2 tersedia di beberapa region, tetapi ukuran ini ARM dan tidak cocok untuk image KerjaYuk yang `linux/amd64`.

## Region terpilih: `indonesiacentral`

Ketiga tier wajib tersedia di satu region: VM B2ats v2 tanpa zona, App Service Plan Linux F1, dan PostgreSQL Flexible Server Burstable B1ms. Region ini paling dekat dengan pengguna di Indonesia, dan resource praktikum sebelumnya juga berada di region yang sama. Cadangannya `indiasouthcentral`, satu-satunya region yang menyediakan ketiga ukuran VM.

## Uji pembuatan resource (14 Desember 2026)

- `az group create -n rg-k09-kerjayuk -l indonesiacentral --tags kelompok=K09 matakuliah=komputasi-awan`: **Succeeded**.
- Pembuatan satu akun Storage sementara berhasil. Tim menghapus akun uji setelah pengecekan.

## Screenshot yang masih perlu diambil di Portal

- [ ] **Subscriptions → Azure for Students → Overview** dengan ID disamarkan.
- [ ] **Policy → Assignments → Allowed resource deployment regions → Parameters**: kelima region.
- [ ] **Education → Overview** untuk mencatat sisa kredit di dokumen privat.
