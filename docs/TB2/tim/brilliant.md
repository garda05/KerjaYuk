# Verifikasi TB2 K09 oleh Brilliant

2026-12-25 14:51 UTC

- Azure saat diperiksa · 11 resource di `rg-k09-kerjayuk` memiliki tag `kelompok=K09` dan `matakuliah=komputasi-awan`.
- Akses di cakupan grup termasuk warisan · Naufal (Contributor), Pasya (Contributor), Brilliant (Owner), Ahmad (Owner).
- Tinjau kebutuhan akses Owner bersama pemilik langganan karena haknya lebih luas dari Contributor. IAM tidak diubah.
- Budget grup bulanan 10 dengan notifikasi biaya aktual pada 50% dan 90% aktif. Penerima email terisi. Pengiriman email tidak diuji.
- Tag terverifikasi · `cloud-lead=brilliant` di rg-k09-kerjayuk.
- Bukti pelaku perubahan diperiksa terpisah di Azure Activity Log.
