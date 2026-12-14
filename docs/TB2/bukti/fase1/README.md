# Bukti Fase 1 — Jalur IaaS K09 (Azure VM + Docker Compose)

**URL VM** — Baca IP dari `pip-vm-k09-kerjayuk` di Portal. Alamat dan gambar yang memuat IP disimpan untuk laporan kelas.

| Item | Nilai |
| --- | --- |
| VM | `vm-k09-kerjayuk`, **Standard_B2ats_v2** (2 vCPU AMD, 1 GB RAM), Ubuntu 24.04.5 LTS, x86_64 |
| Region / RG | `indonesiacentral` / `rg-k09-kerjayuk`, semua 11 resource bertag `kelompok=K09`, `matakuliah=komputasi-awan` |
| Disk | `osdisk-vm-k09-kerjayuk` StandardSSD_LRS 30 GB |
| Jaringan | `vnet-k09-kerjayuk` / `snet-k09-kerjayuk`, NSG `nsg-k09-kerjayuk`: 22 (hanya IP laptop /32), 80, 443; lainnya `DenyAllInBound` |
| SSH | Ed25519, autentikasi dengan kunci |
| Image | `garda05/kerjayuk-api:latest` `sha256:4502c534b9bc…`, `garda05/kerjayuk-nginx:latest` `sha256:b8bfb9185d87…` (cocok dengan Docker Hub, screenshot 03/04), `postgres:16-alpine` |
| Docker | Engine 29.10.2, Compose v5.8.1, `docker.service` enabled |
| Swap | 2 GB `/swapfile` (RAM 887 MiB) |

## Waktu (UTC, 14 Des 2026)

| Langkah | Waktu |
| --- | --- |
| `az vm create` mulai → selesai | 12:37:29 → 12:38:41 (72 detik) |
| `setup-vm.sh` selesai, `/health` 200 | 12:40:16 |
| **Total dari nol sampai aplikasi live** | **± 2 menit 47 detik** (tidak termasuk membuat NSG ± 1 menit) |

## Hasil uji

| Uji | File | Hasil |
| --- | --- | --- |
| Perintah wajib `docker compose pull && docker compose up -d` | [perintah-wajib.txt](perintah-wajib.txt) | Pulled dari `garda05/...`, tanpa *Building*; 3 service healthy; `db` tanpa port host |
| Port 5432 tertutup | [perintah-wajib.txt](perintah-wajib.txt), [uji-port-dari-laptop.txt](uji-port-dari-laptop.txt) | `ss -tlnp` hanya 22 dan 80; dari laptop port 80 `True`, 5432 `False` |
| Persistensi `down` → `up -d` | [uji-persistensi.txt](uji-persistensi.txt) | **LULUS**: baris PostgreSQL dan SHA-256 CV sama |
| Restart VM (`az vm restart`, 12:41:56–12:43:11) | [uji-restart-sebelum.txt](uji-restart-sebelum.txt), [uji-restart-sesudah.txt](uji-restart-sesudah.txt) | **LULUS**: boot_id berubah, ketiga container hidup sendiri, data tetap ada |

Catatan waktu tersedia di [waktu.txt](waktu.txt). Log instalasi lengkap dan keluaran pembuatan VM tetap di arsip lokal.

## Screenshot

| File | Isi |
| --- | --- |
| [03-dockerhub-api-tags.png](03-dockerhub-api-tags.png), [04-dockerhub-nginx-tags.png](04-dockerhub-nginx-tags.png) | Tab Tags Docker Hub, digest `latest` cocok dengan VM |

## Masih manual (butuh sesi login Portal)

- [ ] VM → Overview (status, ukuran, IP, tag) dan VM → Networking (rule NSG).
- [ ] RG → Activity log: operasi *Restart Virtual Machine* 12:41 UTC.
- [ ] RG → Overview dengan kolom tag.
- [ ] Setelah deallocate (Tahap 5): VM → Overview *Stopped (deallocated)*.

Bila alamat laptop berubah, koordinasikan dengan pengelola VM untuk membatasi SSH pada alamat baru dengan prefiks `/32`.
