"""Pemeriksaan K09. Hanya hasil terpilih yang boleh masuk ke Markdown publik."""
import hashlib
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUKTI = ROOT / "docs/TB2/bukti"
RG = "rg-k09-kerjayuk"
RG_HASH = "47b2950b64989aef0cc5afdfe2efa4d029dec40c132ce3b5d412a7fa2d326a13"
TAGS = {"kelompok": "K09", "matakuliah": "komputasi-awan"}
VM, NSG, STORAGE = "vm-k09-kerjayuk", "nsg-k09-kerjayuk", "stk09kerjayuk"
# GitHub ID, login dan sidik jari object ID di tenant kelompok.
TIM = {
    "naufal": (90295359, "MNaufalDany", "d98a9c2e5536f4c527bd614c64361a933ad6c047c63059cbb3ab7baf0dc48e6d"),
    "pasya": (144733499, "PasyaAyy", "c8fe565540d629fdcaea9d340ac4f469f3feca4018c243bf9b79b92667b802d8"),
    "brilliant": (248408759, "brilliantagung", "1c2a4b2405e114483dd2155c359a8316a5e944fab6da4d5c422a0fd6abfc2192"),
    "ahmad": (42490125, "garda05", "f3404623a481c1d43598b8f4952d3df9626dd42bb771bfdd1851c5da500288eb"),
}


def wajib(kondisi, pesan):
    if not kondisi:
        raise RuntimeError(pesan)


def sidik(nilai):
    return hashlib.sha256(("K09:" + nilai.lower()).encode()).hexdigest()


def cli(app, *args, data=None, env=None, timeout=120):
    exe = shutil.which(app)
    wajib(exe, f"Pasang {app} dan periksa PATH.")
    p = subprocess.run([exe, *args], cwd=ROOT, capture_output=True, timeout=timeout, check=False,
                       env=env, input=data, encoding="utf-8", errors="replace")
    # Jangan teruskan stderr yang mungkin berisi identitas, URI atau token.
    if p.returncode:
        if app == "az":
            raise RuntimeError(f"az {' '.join(args[:2])} gagal. Periksa az login, tenant dan izin.")
        if app == "gh":
            status = re.search(r"HTTP \d{3}", p.stderr)
            kode = status[0] if status else "periksa gh auth login dan izin"
            raise RuntimeError(f"GitHub API gagal ({kode}).")
        raise RuntimeError("Uji lokal gagal. Periksa uv, Python 3.12 dan requirements-dev.txt.")
    return p.stdout.strip()


class Azure:
    def __init__(self, anggota):
        daftar = json.loads(cli("az", "account", "list", "-o", "json", "--only-show-errors"))
        for sub in daftar:
            rg = f"/subscriptions/{sub['id']}/resourceGroups/{RG}"
            if sub["state"] == "Enabled" and sidik(rg) == RG_HASH:
                self.sub = sub["id"]
                self.email = sub["user"]["name"]
                break
        else:
            raise RuntimeError("Langganan K09 tidak ditemukan. Login ulang di tenant kelompok.")
        self.oid = self.get("rest", "--method", "get", "--url", "https://graph.microsoft.com/v1.0/me",
                            "--query", "id")
        wajib(sidik(self.oid) == TIM[anggota][2], "Pasangan akun Azure dan GitHub tidak cocok.")
        self.rg = self.get("group", "show", "-n", RG, "--query", "id")
        wajib(sidik(self.rg) == RG_HASH, "Resource group tidak sesuai.")

    def get(self, *args):
        out = cli("az", *args, "--subscription", self.sub, "--only-show-errors", "-o", "json")
        return json.loads(out) if out else None


def arsip(path):
    return (BUKTI / path).read_text(encoding="utf-8-sig")


def cek_restart():
    awal = arsip("fase1/uji-restart-sebelum.txt")
    akhir = arsip("fase1/uji-restart-sesudah.txt")
    volume = arsip("fase1/uji-persistensi.txt")
    ids = re.findall(r"boot_id\s+\w+:\s*(boot-\w+)", akhir)
    wajib(len(ids) == 2 and ids[0] in awal and ids[0] != ids[1], "Periksa boot ID di arsip.")
    for service in ("api", "db", "nginx"):
        wajib(re.search(rf"^kerjayuk-{service}-1 .*\(healthy\)", akhir, re.MULTILINE),
              f"Status {service} di arsip perlu diperiksa.")
    def hashes(teks):
        return re.findall(r"SHA-256\s+([0-9a-f]{64})", teks)
    h, v = hashes(awal) + hashes(akhir), hashes(volume)
    wajib(hashes(awal) and hashes(akhir) and len(set(h)) == 1
          and len(v) >= 2 and len(set(v)) == 1 and "LULUS" in volume,
          "Periksa SHA-256 dokumen uji sebelum dan sesudah pengujian.")


def naufal(az):
    vm = az.get("vm", "show", "-d", "-g", RG, "-n", VM)
    nsg = az.get("network", "nsg", "show", "-g", RG, "-n", NSG)
    size, state = vm["hardwareProfile"]["vmSize"], vm["powerState"]
    wajib(re.fullmatch(r"Standard_[A-Za-z0-9_]+", size) and re.fullmatch(r"VM [a-z ]+", state),
          "Status VM tidak dikenal.")
    ports = set()
    for rule in nsg["securityRules"]:
        if rule["direction"] != "Inbound" or rule["access"] != "Allow":
            continue
        ps = rule.get("destinationPortRanges") or [rule.get("destinationPortRange")]
        wajib(rule["protocol"].lower() == "tcp" and set(ps) <= {"22", "80", "443"},
              "Ada izin inbound tambahan pada NSG. Tinjau aturan tanpa mengubahnya.")
        if "22" in ps:
            sources = rule.get("sourceAddressPrefixes") or [rule.get("sourceAddressPrefix")]
            wajib(len(sources) == 1 and sources[0] and ipaddress.ip_network(sources[0]).prefixlen == 32,
                  "Periksa pembatasan sumber SSH.")
        ports.update(ps)
    wajib(ports == {"22", "80", "443"}, "Port inbound tidak sesuai.")
    cek_restart()
    return [
        f"Azure saat diperiksa · `{VM}`, `{size}`, status `{state}`.",
        f"Aturan kustom inbound Allow di `{NSG}` hanya mencakup TCP 22, 80 dan 443. Sumber SSH dibatasi ke /32.",
        "Audit [arsip restart](../bukti/fase1/uji-restart-sesudah.txt) dan [persistensi](../bukti/fase1/uji-persistensi.txt) · boot ID berubah, API, DB dan Nginx healthy. SHA-256 CV konsisten di tiap pengujian.",
        "Pemeriksaan ini tidak menyalakan VM atau mengulang restart.",
    ]


def biaya():
    harga = {}
    for line in arsip("tahap4/harga-retail-api-indonesiacentral.txt").splitlines():
        cols = [s.strip() for s in line.split("|")]
        if len(cols) == 4 and re.match(r"^\d+\.\d+", cols[-1]):
            harga.setdefault(cols[2], Decimal(cols[3].split()[0]))
    iaas = 730 * (harga["B2ats v2"] + harga["Standard IPv4 Static Public IP"]) + harga["E4 LRS Disk"]
    paas = 730 * harga["B1MS"] + 32 * harga["Storage Data Stored"] + harga["Hot LRS Data Stored"]
    return f"USD {iaas:.2f}", f"USD {paas:.2f}"


def uji_cv():
    env = dict(os.environ, DATABASE_URL="sqlite://", AZURE_STORAGE_CONNECTION_STRING="",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONDONTWRITEBYTECODE="1")
    cmd = (["uv", "run", "--no-project", "--python", "3.12", "--with-requirements",
            "requirements-dev.txt", "python"] if shutil.which("uv") else [sys.executable])
    txt = cli(*cmd, "-m", "pytest", "-q", "tests/test_cv_storage.py", "--disable-warnings",
              "-p", "no:cacheprovider", "--tb=no", env=env, timeout=360)
    result = re.search(r"(\d+) passed", txt)
    wajib(result and int(result[1]) > 0, "Jumlah tes CV tidak terbaca.")
    return int(result[1])


def pasya(az):
    account = az.get("storage", "account", "show", "-g", RG, "-n", STORAGE)
    cont = az.get("storage", "container-rm", "show", "-g", RG, "--storage-account",
                  STORAGE, "-n", "cv-pelamar")
    wajib(account["allowBlobPublicAccess"] is False and account["enableHttpsTrafficOnly"] is True
          and account["minimumTlsVersion"] == "TLS1_2" and cont["publicAccess"] == "None",
          "Periksa privasi Blob, HTTPS dan TLS di Azure.")
    summary = arsip("fase3/uji-cv-sas-app.txt").rsplit("==> Ringkasan", 1)[-1]
    wajib(re.findall(r"HTTP (\d+).*LULUS", summary) == ["200", "409", "403", "200", "403"],
          "Periksa hasil SAS pada arsip.")
    iaas, paas = biaya()
    tests = uji_cv()
    return [
        f"Azure saat diperiksa · `{STORAGE}` mewajibkan HTTPS, TLS minimal 1.2 dan menolak akses publik. Container `cv-pelamar` privat.",
        f"Tes lokal · {tests} tes di `tests/test_cv_storage.py` lulus dengan SQLite dan simulasi Blob.",
        "Audit [arsip SAS](../bukti/fase3/uji-cv-sas-app.txt) · SAS 15 menit 200, anonim 409, tanda tangan diubah 403, SAS uji singkat 200 sebelum dan 403 sesudah kedaluwarsa. Tidak membuat SAS baru.",
        f"Estimasi bulanan dari [harga arsip Indonesia Central](../bukti/tahap4/harga-retail-api-indonesiacentral.txt) untuk 730 jam · IaaS {iaas} (B2ats v2, E4, IPv4) dan PaaS {paas} (F1, B1MS, 32 GB basis data, 1 GB Blob Hot LRS). Tanpa transaksi dan transfer data. Biaya aktual bergantung pada pemakaian.",
    ]


def brilliant(az):
    items = az.get("resource", "list", "-g", RG, "--query", "[].{tags:tags}")
    wajib(items and all(TAGS.items() <= (t.get("tags") or {}).items() for t in items),
          "Periksa tag kelompok dan matakuliah semua resource.")
    roles = az.get("role", "assignment", "list", "--scope", az.rg, "--include-inherited",
                   "--fill-principal-name", "false")
    hasil = []
    for nama, (_, _, fp) in TIM.items():
        rights = {r.get("roleDefinitionName") for r in roles if sidik(r["principalId"]) == fp}
        wajib(rights & {"Owner", "Contributor"}, f"Periksa akses {nama} di IAM.")
        hasil.append(f"{nama.title()} ({'Owner' if 'Owner' in rights else 'Contributor'})")
    url = (f"https://management.azure.com{az.rg}/providers/Microsoft.Consumption/"
           "budgets/budget-k09-kerjayuk?api-version=2023-11-01")
    budget = az.get("rest", "--method", "get", "--url", url, "--query", "properties")
    thresholds = {n["threshold"] for n in budget["notifications"].values()
                  if n["enabled"] and n.get("thresholdType") == "Actual" and n.get("contactEmails")}
    wajib(budget["amount"] == 10 and budget["timeGrain"] == "Monthly"
          and {50, 90} <= thresholds, "Periksa nominal, periode dan notifikasi budget.")
    return [
        f"Azure saat diperiksa · {len(items)} resource di `{RG}` memiliki tag `kelompok=K09` dan `matakuliah=komputasi-awan`.",
        "Akses di cakupan grup termasuk warisan · " + ", ".join(hasil) + ".",
        "Tinjau kebutuhan akses Owner bersama pemilik langganan karena haknya lebih luas dari Contributor. IAM tidak diubah.",
        "Budget grup bulanan 10 dengan notifikasi biaya aktual pada 50% dan 90% aktif. Penerima email terisi. Pengiriman email tidak diuji.",
    ]


CEK = {"naufal": naufal, "pasya": pasya, "brilliant": brilliant}
