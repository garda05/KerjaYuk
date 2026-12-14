# Indeks bukti pengujian

Bukti ini berasal dari sesi pengujian 14 Desember 2026. Angka biaya adalah estimasi pada saat itu. Klik nama fase untuk rincian dan daftar bukti yang masih harus dilengkapi untuk penilaian.

| Fase | Bukti utama |
| --- | --- |
| [IaaS](fase1/README.md) | [Container dan health](fase1/perintah-wajib.txt) · [Port](fase1/uji-port-dari-laptop.txt) · [Persistensi](fase1/uji-persistensi.txt) · [Sebelum](fase1/uji-restart-sebelum.txt) dan [sesudah restart](fase1/uji-restart-sesudah.txt) |
| [PaaS](fase2/README.md) | [Lowongan](fase2/01-portal-beranda.png) · [Health](fase2/02-health.png) · [Konfigurasi](fase2/bukti-cli-paas.txt) |
| CI/CD | [Sebelum](fase2/04-footer-SEBELUM.png) · [Deployment](fase2/05-github-actions-run-cicd.png) · [Sesudah](fase2/07-footer-SESUDAH.png) |
| [Blob privat](fase3/README.md) | [Uji aplikasi](fase3/uji-cv-sas-app.txt) · [Tanpa SAS](fase3/03-tanpa-sas-ditolak-409.png) · [Kedaluwarsa](fase3/05-sas-kedaluwarsa-403.png) |
| [Biaya](tahap4/README.md) | [Harga acuan](tahap4/harga-retail-api-indonesiacentral.txt) dan dua skenario perhitungan |
| [Akses tim](tahap5/README.md) | [Penghentian layanan dan budget](tahap5/stop-malam.txt) |

## Batas arsip publik

- Alamat IP publik, alamat email kampus, NIM, ID akun dan URL akses privat dihilangkan atau disamarkan. Dua screenshot VM dengan IP, data akses mentah serta log instalasi lengkap tetap berada di arsip lokal.
- Gambar yang menampilkan CV memakai dokumen sintetis. Tanda tangan SAS pada gambar sudah disamarkan saat pengambilan.
- Untuk pengumpulan, lengkapi [draf laporan](../laporan/README.md) di salinan privat. Periksa setiap gambar sebelum dibagikan. Jangan pernah memasukkan kredensial, bahkan dalam laporan kelas.
