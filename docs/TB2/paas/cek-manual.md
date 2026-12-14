# Pengecekan PaaS · KerjaYuk

Buka [Portal Azure](https://portal.azure.com), lalu cari `rg-k09-kerjayuk`. Untuk uji langsung, ikuti [persiapan demo](../panduan/demo.md) sampai PostgreSQL menampilkan **Ready**. Hasil di bawah merujuk pada pengujian 14 Desember 2026.

| Tab | Halaman | Hal yang diperiksa |
| --- | --- | --- |
| 1 | `asp-k09-kerjayuk` → Overview | Linux dan F1 |
| 2 | `web-k09-kerjayuk` → Overview | Running, Code dan Python 3.12 |
| 3 | Web App → Deployment Center → Settings | GitHub, `garda05/KerjaYuk`, branch `main`, GitHub Actions |
| 4 | [Run deployment PR #17](https://github.com/garda05/KerjaYuk/actions/runs/49286201685) | Dua job hijau, `build` dan `deploy`. Durasi run ini 1 menit 28 detik. Untuk perubahan berikutnya cek [Actions](https://github.com/garda05/KerjaYuk/actions). |
| 5 | `db-k09-kerjayuk` → Overview | Ready saat pengujian, Burstable B1ms, 32 GiB |
| 6 | Database → Networking | Akses layanan Azure dicentang. Tidak ada aturan IP laptop. |
| 7 | Web App → Settings → Environment variables | Nama `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `PGSSLMODE` tersedia. Biarkan nilai tersembunyi. [Bukti konfigurasi TLS](../bukti/fase2/bukti-cli-paas.txt) |
| 8 | [Lowongan](https://web-k09-kerjayuk.azurewebsites.net/#lowongan) | Lowongan seeder seperti **Product Design Intern** tampil. |
| 9 | [Health](https://web-k09-kerjayuk.azurewebsites.net/health) | HTTP 200 dengan `{"status":"ok","database":"ok"}` |
| 10 | [Run perubahan footer](https://github.com/garda05/KerjaYuk/actions/runs/49284249256) | Commit `73bffd1`. Durasi run 1 menit 35 detik. Pengukuran tim dari push hingga live 114 detik. |

**Dua tab pendukung** — Bandingkan [footer](https://web-k09-kerjayuk.azurewebsites.net/#cara-kerja) dengan [bukti versi 1.0.1](../bukti/fase2/07-footer-SESUDAH.png). Periksa [isi branch main](https://github.com/garda05/KerjaYuk/tree/main) untuk contoh konfigurasi `.env.example` dan `.env.server.example` tanpa `.env`.

Sesudah pengujian, [hentikan database](../panduan/demo.md). Saat database mati, daftar lowongan dan `/health` dapat gagal. Gunakan [bukti yang sudah disimpan](../bukti/fase2/README.md) jika hanya ingin meninjau hasil.
