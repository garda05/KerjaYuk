"""Satu commit berkas hasil dan PR ke branch dokumentasi, tanpa merge."""
import base64
import json

from periksa import TIM, cli, wajib

REPO = "garda05/KerjaYuk"
BASE = "docs/tb2-k09-kerjayuk"
PREFIX = "repos/" + REPO


def gh(path, method="GET", **body):
    args = ["gh", "api", "--hostname", "github.com", "-X", method, path]
    if body:
        args += ["--input", "-"]
    return json.loads(cli(*args, data=json.dumps(body) if body else None))


def identitas():
    user = gh("user")
    for nama, (uid, login, _) in TIM.items():
        if (user["id"], user["login"].lower()) == (uid, login.lower()):
            return nama
    raise RuntimeError("Akun GitHub aktif tidak terdaftar di tim K09.")


class Publikasi:
    def __init__(self, nama):
        self.nama = nama
        self.branch = f"kontribusi-{nama}"
        self.file = f"docs/TB2/tim/{nama}.md"
        self.ref = f"refs/heads/{self.branch}"
        self.uid, self.login, _ = TIM[nama]
        repo = gh(PREFIX)
        wajib(repo["id"] == 1459695785 and repo["permissions"]["push"], "Periksa akses Write di GitHub.")
        self.base = gh(f"{PREFIX}/git/ref/heads/{BASE}")["object"]["sha"]
        wajib(cli("git", "rev-parse", "HEAD") == self.base and
              not cli("git", "status", "--porcelain", "--untracked-files=no"),
              "Gunakan clone baru dari branch dokumentasi terbaru.")
        refs = gh(f"{PREFIX}/git/matching-refs/heads/{self.branch}")
        self.head = next((r["object"]["sha"] for r in refs if r["ref"] == self.ref), None)
        prs = gh(f"{PREFIX}/pulls?state=all&head=garda05%3A{self.branch}")
        self.pr = prs[0] if prs else None
        if self.pr:
            wajib(self.pr["base"]["ref"] == BASE and self.pr["user"]["id"] == self.uid,
                  "PR lama tidak sesuai. Periksa manual.")
            wajib(self.pr["state"] == "open" and self.pr["head"]["sha"] == self.head,
                  f"PR #{self.pr['number']} sudah ditutup atau branch berubah. Tinjau di GitHub.")
        self.committed = self.head is not None and self.head != self.base
        if self.committed:
            self.verifikasi()
        wajib(not self.pr or self.committed, "PR lama perlu diperiksa.")

    def verifikasi(self):
        commit = gh(f"{PREFIX}/commits/{self.head}")
        wajib((commit.get("author") or {}).get("id") == self.uid
              and [f["filename"] for f in commit["files"]] == [self.file]
              and len(commit["parents"]) == 1
              and commit["parents"][0]["sha"] == self.base,
              "Riwayat branch pribadi berbeda. Tidak menimpa pekerjaan yang ada.")

    def terbitkan(self, teks):
        wajib(identitas() == self.nama, "Akun GitHub berubah.")
        title = f"Verifikasi TB2 K09 oleh {self.nama.title()}"
        if not self.head:
            gh(f"{PREFIX}/git/refs", "POST", ref=self.ref, sha=self.base)
        if not self.committed:
            person = {"name": self.login, "email": f"{self.uid}+{self.login}@users.noreply.github.com"}
            response = gh(f"{PREFIX}/contents/{self.file}", "PUT", branch=self.branch,
                          content=base64.b64encode(teks.encode()).decode(), message=title,
                          author=person, committer=person)
            self.head = response["commit"]["sha"]
            self.verifikasi()
            self.committed = True
        if not self.pr:
            self.pr = gh(f"{PREFIX}/pulls", "POST", base=BASE, head=self.branch, title=title,
                         body=f"Periksa hasil di `{self.file}`. Bukti layar dan identitas Azure disimpan pribadi.")
        wajib(self.pr["head"]["sha"] == self.head and self.pr["base"]["ref"] == BASE
              and self.pr["user"]["id"] == self.uid, "Tinjau PR di GitHub.")
        print(f"Commit https://github.com/{REPO}/commit/{self.head}")
        print(f"PR https://github.com/{REPO}/pull/{self.pr['number']}")
