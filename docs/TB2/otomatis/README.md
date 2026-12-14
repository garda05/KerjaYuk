# Satu prompt untuk anggota K09

Buka Codex yang punya akses terminal di laptop sendiri, salin seluruh [PROMPT.txt](PROMPT.txt), lalu kirim satu kali. **Tidak perlu isi nama**. Jika diminta login atau MFA, selesaikan sendiri di halaman resmi. Jangan kirim kode login ke chat.

## Apa yang dikerjakan

Skrip mencocokkan akun GitHub yang aktif dengan identitas Azure di langganan K09. Satu orang menjalankan satu baris di bawah. Ahmad hanya bisa meninjau ketiganya melalui `--review`.

| Akun | Pemeriksaan baru | Perubahan Azure setelah cek lulus |
| --- | --- | --- |
| Naufal · `MNaufalDany` | Status dan ukuran VM, port inbound NSG, pembatasan SSH, konsistensi bukti restart dan persistensi | `penanggung-jawab=naufal` di VM dan NSG |
| Pasya · `PasyaAyy` | Privasi Blob, HTTPS dan TLS, tes penyimpanan CV lokal, pemeriksaan arsip SAS dan hitung ulang biaya | `penanggung-jawab=pasya` di Storage Account |
| Brilliant · `brilliantagung` | Tag grup dan resource, role termasuk warisan, budget bulanan 10 dan notifikasi aktual 50% serta 90% | `cloud-lead=brilliant` di resource group |

Semua perubahan tag memakai operasi Merge pada resource yang sudah ada di `rg-k09-kerjayuk`. Jika tag penanggung jawab sudah sesuai, skrip melewati penulisan. Jika nilainya berbeda, skrip berhenti. Tag yang sudah ada sendiri tidak membuktikan siapa yang memasangnya.

Hasil yang dibagikan ke GitHub **bersifat publik**. Skrip hanya menulis satu berkas `docs/TB2/tim/<nama>.md` melalui GitHub API pada branch `kontribusi-<nama>` dan membuka PR ke `docs/tb2-k09-kerjayuk`. Branch lokal tetap di dokumentasi. Bukti layar disimpan pribadi. Tidak ada perubahan pada `main`, IAM, budget, jaringan atau status layanan.

## Langkah untuk Codex

1. Pakai folder clone baru. Jika folder bernama sama sudah ada, pilih nama baru. Jangan ubah clone lama. Periksa Git, GitHub CLI (`gh`), Azure CLI (`az`), serta Python 3.11 atau lebih baru. Untuk Pasya gunakan `uv` agar tes berjalan di lingkungan Python 3.12 terpisah. Bila alat belum ada, bantu pasang dari sumber resmi sesuai izin perangkat. Jangan mengubah konfigurasi Git global.
2. Periksa sesi melalui `gh api --hostname github.com user --jq .login` dan `az account list --query "length(@)" -o tsv`. Jika perlu bantu pengguna menjalankan `gh auth login --hostname github.com --web` atau `az login` di tenant kampus. Minta pengguna menyelesaikan login atau MFA sendiri. Jangan membaca, mencetak atau menyimpan token. Saat ada beberapa akun, cocokkan akun milik pengguna. Jangan memakai akun anggota lain.
3. Tinjau skrip dan jalankan dari root clone. Jika Python dijalankan melalui `py` atau `uv run --python 3.12 python`, ganti pemanggil `python` sesuai lingkungan. Gunakan `--apply` hanya bila pengguna mengizinkan tag dan publikasi melalui prompt.

```sh
python -B docs/TB2/otomatis/k09.py --apply
```

4. Periksa link commit dan PR yang dicetak. Jika perintah terputus, cek efek yang sudah terjadi dan ulangi perintah yang sama setelah penyebabnya diperbaiki. Skrip menggunakan kembali commit dan PR yang sesuai. Jika branch divergen, akses ditolak atau akun tidak cocok, laporkan kendalanya. Jangan memaksa push, mengubah izin, atau membuat data pengganti.
5. Periksa **Activity Log**. Jika belum terlihat, tunggu sebentar dan cek lagi dengan perintah baca saja berikut. Jika masih tertunda, laporkan status sebenarnya. Jangan menulis ulang tag untuk memancing event.

```sh
python -B docs/TB2/otomatis/k09.py --status
```

6. Jika tersedia akses browser, buka [Azure Portal](https://portal.azure.com) pada grup `rg-k09-kerjayuk` dan arahkan pengguna ke halaman bukti di bawah. Jangan mengunggah screenshot ke repositori. Berikan ringkasan hasil, tautan PR, bukti yang belum tersedia, dan apa yang perlu dijelaskan pengguna saat demo.

## Bukti pribadi

Semua anggota perlu memeriksa **Activity Log** untuk akun sendiri, target yang tepat, waktu dan status Succeeded. Periksa juga tab **Files changed** pada PR pribadi. Jika log belum muncul, [periksa kembali di Portal](https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/activity-log). Simpan bukti berisi identitas hanya untuk kelompok dan pengajar.

| Anggota | Layar yang perlu disimpan | Bukti dan batas pemeriksaan |
| --- | --- | --- |
| Naufal | VM → Overview dan NSG → Inbound security rules | [Uji restart dan persistensi](../bukti/fase1/README.md) dibaca dari arsip. Untuk uji ulang langsung, koordinasikan [jadwal demo](../panduan/demo.md). |
| Pasya | Storage → Containers → cv-pelamar (Private), ringkasan tes lokal dan [dua estimasi biaya](../bukti/tahap4/README.md) | Hasil HTTP memakai [arsip SAS](../bukti/fase3/uji-cv-sas-app.txt). Tes lokal memakai simulasi. Ambil tangkapan kalkulator secara terpisah. |
| Brilliant | RG → Tags, IAM → Role assignments dan Cost Management → Budgets → budget-k09-kerjayuk | Tinjau [panduan fase 0](../panduan/fase-0.md) dan selisih role Owner dengan target Contributor bersama pemilik langganan. |

Untuk meninjau tanpa menambah tag, commit, atau PR, jalankan `python -B docs/TB2/otomatis/k09.py --review`. Simulasi tanpa akses akun tersedia melalui `python -B docs/TB2/otomatis/uji_alur.py`.
