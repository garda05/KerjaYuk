"""Simulasi tanpa koneksi atau kredensial, termasuk kasus coba ulang."""
import base64
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock, patch

import k09
import periksa
import publikasi
from periksa import TAGS, TIM


class Simulasi(unittest.TestCase):
    def test_akun_github(self):
        for nama, (uid, login, _) in TIM.items():
            with patch("publikasi.gh", return_value={"login": login, "id": uid}):
                self.assertEqual(publikasi.identitas(), nama)
        with patch("publikasi.gh", return_value={"login": "MNaufalDany", "id": 0}), self.assertRaises(RuntimeError):
            publikasi.identitas()

    def test_ahmad_tidak_bisa_apply(self):
        with patch("k09.identitas", return_value="ahmad"), patch("k09.Azure") as az:
            with self.assertRaises(RuntimeError):
                k09.jalankan("apply")
            az.assert_not_called()

    def test_pasangan_akun_salah(self):
        group = "/subscriptions/test/resourceGroups/" + periksa.RG
        data = '[{"state":"Enabled","id":"test","user":{"name":"test"}}]'
        with patch("periksa.RG_HASH", periksa.sidik(group)), patch("periksa.cli", return_value=data), \
                patch.object(periksa.Azure, "get", return_value="akun-lain") as get:
            with self.assertRaisesRegex(RuntimeError, "Pasangan"):
                periksa.Azure("naufal")
            self.assertEqual(get.call_count, 1)

    def test_konflik_tag_kedua_tidak_mengubah_vm(self):
        az = Mock(rg="/rg")
        with patch("k09.tags", side_effect=[TAGS, TAGS | {"penanggung-jawab": "lain"}]), \
                self.assertRaisesRegex(RuntimeError, "berbeda"):
            k09.rencana(az, "naufal")
        az.get.assert_not_called()

    def test_arsip(self):
        periksa.cek_restart()
        self.assertEqual(periksa.biaya(), ("USD 13.86", "USD 21.07"))

    def test_aktivitas_harus_sesuai_akun_dan_target(self):
        az = Mock(rg="/rg", oid="benar", email="user")
        event = {"operationName": {"value": "Microsoft.Resources/tags/write"},
                 "resourceId": "/rg/providers/Microsoft.Resources/tags/default"}
        for oid, rid, expected in [("salah", "/rg", False), ("benar", "/lain", False), ("benar", "/rg", True)]:
            az.get.return_value = [event | {"claims": {"oid": oid}}]
            with redirect_stdout(StringIO()) as log:
                k09.aktivitas(az, {rid: TAGS}, "brilliant")
            self.assertEqual("ada catatan sukses" in log.getvalue(), expected)

    def test_cek_gagal_tidak_ada_tulisan(self):
        az = Mock(rg="/rg")
        with patch("k09.identitas", return_value="pasya"), patch("k09.Azure", return_value=az), \
                patch("k09.tags", return_value=TAGS), patch("k09.Publikasi") as pub, \
                patch.dict(k09.CEK, pasya=Mock(side_effect=RuntimeError("uji gagal"))), \
                redirect_stdout(StringIO()):
            pub.return_value.committed = False
            with self.assertRaisesRegex(RuntimeError, "uji gagal"):
                k09.jalankan("apply")
            pub.return_value.terbitkan.assert_not_called()
            az.get.assert_not_called()

    def test_satu_commit_satu_pr_per_orang(self):
        for nama, count in [("naufal", 2), ("pasya", 1), ("brilliant", 1)]:
            with self.subTest(nama=nama):
                self.simulasi(nama, count)

    def simulasi(self, nama, count):
        uid, login, _ = TIM[nama]
        branch = "kontribusi-" + nama
        file = "docs/TB2/tim/" + nama + ".md"
        state = {"refs": [], "prs": [], "writes": [], "tags": {}, "updates": []}

        def azure(*args):
            if args[0] == "monitor":
                return []
            self.assertEqual(args[0], "tag")
            rid = args[args.index("--resource-id") + 1]
            tags = state["tags"].setdefault(rid, TAGS | {"lain": "tetap"})
            if args[1] == "update":
                self.assertEqual(args[args.index("--operation") + 1], "Merge")
                key, val = args[-1].split("=")
                self.assertEqual(val, nama)
                state["updates"].append(rid)
                tags[key] = val
            return {"properties": {"tags": tags.copy()}}

        def api(path, method="GET", **body):
            if method != "GET":
                state["writes"].append(method)
            if path == "user":
                return {"login": login, "id": uid}
            if path == publikasi.PREFIX:
                return {"id": 1459695785, "permissions": {"push": True}}
            if "/git/ref/heads/" in path:
                return {"object": {"sha": "base"}}
            if "/git/matching-refs/" in path:
                return state["refs"]
            if "/pulls?" in path:
                return state["prs"]
            if path.endswith("/git/refs"):
                self.assertEqual(body["ref"], "refs/heads/" + branch)
                state["refs"].append({"ref": body["ref"], "object": {"sha": "base"}})
                return {}
            if "/contents/" in path:
                self.assertTrue(path.endswith(file))
                self.assertEqual(body["branch"], branch)
                self.assertEqual(body["author"]["name"], login)
                self.assertIn("hasil simulasi", base64.b64decode(body["content"]).decode())
                state["refs"][0]["object"]["sha"] = "new"
                return {"commit": {"sha": "new"}}
            if path.endswith("/commits/new"):
                return {"author": {"id": uid}, "files": [{"filename": file}], "parents": [{"sha": "base"}]}
            if path.endswith("/pulls"):
                self.assertEqual(body["base"], "docs/tb2-k09-kerjayuk")
                self.assertEqual(body["head"], branch)
                pr = {"head": {"sha": "new"}, "base": {"ref": body["base"]}, "number": 1,
                      "state": "open", "user": {"id": uid}}
                state["prs"].append(pr)
                return pr
            self.fail(path)

        az = Mock(rg="/rg", get=azure)
        with patch("k09.Azure", return_value=az), patch("publikasi.gh", side_effect=api), \
                patch("publikasi.cli", side_effect=["base", "", "base", ""]), \
                patch.dict(k09.CEK, {nama: lambda _: ["hasil simulasi"]}), redirect_stdout(StringIO()):
            k09.jalankan("apply")
            k09.jalankan("apply")
        self.assertEqual(len(state["updates"]), count)
        self.assertTrue(all(tags["lain"] == "tetap" for tags in state["tags"].values()))
        self.assertEqual(state["writes"], ["POST", "PUT", "POST"])


if __name__ == "__main__":
    unittest.main()
