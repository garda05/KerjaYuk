"""Kontribusi individu TB2. Default hanya membaca Azure dan GitHub."""
import argparse
import subprocess
import sys
from datetime import UTC, datetime

from periksa import CEK, NSG, STORAGE, TAGS, VM, Azure, wajib
from publikasi import Publikasi, identitas

TARGET = {
    "naufal": ("penanggung-jawab", [f"/providers/Microsoft.Compute/virtualMachines/{VM}",
                                    f"/providers/Microsoft.Network/networkSecurityGroups/{NSG}"]),
    "pasya": ("penanggung-jawab", [f"/providers/Microsoft.Storage/storageAccounts/{STORAGE}"]),
    "brilliant": ("cloud-lead", [""]),
}
LAYAR = {
    "naufal": "VM > Overview dan NSG > Inbound security rules. Samarkan IP.",
    "pasya": "Containers > cv-pelamar (Private) dan ringkasan tes lokal. Jangan buka CV atau SAS.",
    "brilliant": "RG > Tags, IAM > Role assignments dan Cost Management > Budgets > budget-k09-kerjayuk. Samarkan email.",
}


def tags(az, rid):
    data = az.get("tag", "list", "--resource-id", rid)
    return {k.lower(): v for k, v in data["properties"]["tags"].items()}


def rencana(az, nama):
    key, paths = TARGET[nama]
    plan = {}
    for path in paths:
        rid = az.rg + path
        before = tags(az, rid)
        wajib(TAGS.items() <= before.items(), "Tag kelompok atau matakuliah perlu ditinjau.")
        wajib(before.get(key, nama) == nama, "Ada penanggung jawab yang berbeda. Tidak ditimpa.")
        plan[rid] = before
    return key, plan


def terapkan(az, nama, key, plan):
    for rid, original in plan.items():
        if key not in original:
            wajib(tags(az, rid) == original, "Tag berubah sejak pemeriksaan. Jalankan ulang.")
            az.get("tag", "update", "--operation", "Merge", "--resource-id", rid,
                   "--tags", f"{key}={nama}")
            print("Tag ditambahkan ke", rid.split("/")[-1])
        else:
            print("Tag sudah sesuai di", rid.split("/")[-1])
        wajib((original | {key: nama}).items() <= tags(az, rid).items(),
              "Hasil tag belum sesuai. Periksa di Portal.")


def aktivitas(az, plan, nama):
    try:
        events = az.get("monitor", "activity-log", "list", "-g", az.rg.split("/")[-1],
                        "--offset", "7d", "--max-events", "1000", "--status", "Succeeded")
        found = set()
        for event in events:
            claims = event.get("claims") or {}
            oid = claims.get("http://schemas.microsoft.com/identity/claims/objectidentifier") or claims.get("oid")
            if oid:
                if oid.lower() != az.oid.lower():
                    continue
            elif (event.get("caller") or "").lower() != az.email.lower():
                continue
            if (event.get("operationName") or {}).get("value", "").lower() == "microsoft.resources/tags/write":
                found.add(event["resourceId"].lower().removesuffix("/providers/microsoft.resources/tags/default"))
        for rid in plan:
            status = "ada catatan sukses 7 hari terakhir" if rid.lower() in found else "belum terlihat"
            print(f"Activity Log {rid.split('/')[-1]} · {status}")
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired):
        print("Activity Log belum dapat dibaca. Periksa langsung di Azure Portal.")
    print("Bukti pribadi · Activity Log > filter akun sendiri > Tags Write > Succeeded.")
    print("Ambil juga", LAYAR[nama])


def jalankan(mode):
    nama = identitas()
    wajib(nama in CEK or mode == "review", "Akun Ahmad hanya boleh menjalankan --review.")
    print("Identitas GitHub K09 ·", nama.title(), flush=True)
    az = Azure(nama)
    print("Identitas Azure dan grup K09 cocok.", flush=True)
    for anggota in (CEK if nama == "ahmad" else [nama]):
        print("Pemeriksaan", anggota.title(), flush=True)
        key, plan = rencana(az, anggota)
        if mode == "status":
            aktivitas(az, plan, anggota)
            return
        pub = Publikasi(anggota) if mode == "apply" else None
        if pub and pub.committed:
            print("Menggunakan commit yang sudah ada. Tidak mengulang penulisan tag atau commit.")
            pub.terbitkan(None)
            aktivitas(az, plan, anggota)
            return
        hasil = CEK[anggota](az)
        for line in hasil:
            print("-", line)
        targets = ", ".join(rid.split("/")[-1] for rid in plan)
        print(f"Tag {key}={anggota} · {targets}", flush=True)
        if mode == "review":
            continue
        terapkan(az, anggota, key, plan)
        waktu = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
        lines = [f"# Verifikasi TB2 K09 oleh {anggota.title()}", "", waktu, ""]
        lines.extend("- " + line for line in hasil)
        lines += [f"- Tag terverifikasi · `{key}={anggota}` di {targets}.",
                  "- Bukti pelaku perubahan diperiksa terpisah di Azure Activity Log.", ""]
        pub.terbitkan("\n".join(lines))
        aktivitas(az, plan, anggota)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    for mode in ("review", "apply", "status"):
        flags.add_argument("--" + mode, dest="mode", action="store_const", const=mode)
    try:
        jalankan(parser.parse_args().mode or "review")
    except RuntimeError as exc:
        sys.exit(f"Berhenti · {exc}")
    except (KeyError, IndexError, ValueError, TypeError, AttributeError, OSError,
            subprocess.TimeoutExpired) as exc:
        sys.exit(f"Berhenti · {type(exc).__name__}. Cek CLI, koneksi dan berkas bukti sebelum mengulang.")
