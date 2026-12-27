# Verifikasi TB2 K09 oleh Pasya

2026-12-27 10:40 UTC

- Azure saat diperiksa · `stk09kerjayuk` mewajibkan HTTPS, TLS minimal 1.2 dan menolak akses publik. Container `cv-pelamar` privat.
- Tes lokal · 9 tes di `tests/test_cv_storage.py` lulus dengan SQLite dan simulasi Blob.
- Audit [arsip SAS](../bukti/fase3/uji-cv-sas-app.txt) · SAS 15 menit 200, anonim 409, tanda tangan diubah 403, SAS uji singkat 200 sebelum dan 403 sesudah kedaluwarsa. Tidak membuat SAS baru.
- Estimasi bulanan dari [harga arsip Indonesia Central](../bukti/tahap4/harga-retail-api-indonesiacentral.txt) untuk 730 jam · IaaS USD 13.86 (B2ats v2, E4, IPv4) dan PaaS USD 21.07 (F1, B1MS, 32 GB basis data, 1 GB Blob Hot LRS). Tanpa transaksi dan transfer data. Biaya aktual bergantung pada pemakaian.
- Tag terverifikasi · `penanggung-jawab=pasya` di stk09kerjayuk.
- Bukti pelaku perubahan diperiksa terpisah di Azure Activity Log.
