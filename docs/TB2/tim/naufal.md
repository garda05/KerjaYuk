# Verifikasi TB2 K09 oleh Naufal

2026-12-15 02:22 UTC

- Azure saat diperiksa · `vm-k09-kerjayuk`, `Standard_B2ats_v2`, status `VM deallocated`.
- Aturan kustom inbound Allow di `nsg-k09-kerjayuk` hanya mencakup TCP 22, 80 dan 443. Sumber SSH dibatasi ke /32.
- Audit [arsip restart](../bukti/fase1/uji-restart-sesudah.txt) dan [persistensi](../bukti/fase1/uji-persistensi.txt) · boot ID berubah, API, DB dan Nginx healthy. SHA-256 CV konsisten di tiap pengujian.
- Pemeriksaan ini tidak menyalakan VM atau mengulang restart.
- Tag terverifikasi · `penanggung-jawab=naufal` di vm-k09-kerjayuk, nsg-k09-kerjayuk.
- Bukti pelaku perubahan diperiksa terpisah di Azure Activity Log.
