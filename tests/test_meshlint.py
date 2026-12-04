import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import meshlint  # noqa: E402
import render_card  # noqa: E402
from miniyaml import YamlError, parse  # noqa: E402

BAD = os.path.join(ROOT, "samples", "bad")


class Tree:
    """A temp copy of docs, parts, and configs that a test can change."""

    def __init__(self):
        self.tmp = tempfile.mkdtemp()
        for d in ("docs", "parts", "configs"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(self.tmp, d))

    def path(self, *p):
        return os.path.join(self.tmp, *p)

    def read(self, *p):
        with open(self.path(*p), encoding="utf-8") as f:
            return f.read()

    def write(self, text, *p):
        with open(self.path(*p), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def edit(self, old, new, *p):
        t = self.read(*p)
        assert old in t, old
        self.write(t.replace(old, new, 1), *p)

    def lint(self, strict=False):
        _, found = meshlint.run(self.path("docs"), self.path("parts"), self.path("configs"), strict)
        return found

    def ids(self):
        return sorted({f["id"] for f in self.lint()})

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.t = Tree()
        self.addCleanup(self.t.cleanup)

    def assertOnly(self, fid):
        self.assertEqual(self.t.ids(), [fid])


class ParserTests(unittest.TestCase):
    def test_nested_blocks(self):
        data, lines = parse('a: "x"\nb:\n  c: 1\n  d:\n    e: true\n')
        self.assertEqual(data, {"a": "x", "b": {"c": 1, "d": {"e": True}}})
        self.assertEqual(lines[("b", "d", "e")], 5)

    def test_inline_map_and_comments(self):
        data, _ = parse("# note\nlora: {region: US, hop_limit: 3, tx_enabled: false}\n")
        self.assertEqual(data["lora"], {"region": "US", "hop_limit": 3, "tx_enabled": False})

    def test_unclosed_brace_reports_line(self):
        with self.assertRaises(YamlError) as cm:
            parse("a: 1\nlora: {region: US\n")
        self.assertEqual(cm.exception.line, 2)

    def test_bad_indent_and_duplicate(self):
        with self.assertRaises(YamlError):
            parse("a:\n    b: 1\n  c: 2\n")
        with self.assertRaises(YamlError):
            parse("a: 1\na: 2\n")


class ConfigRuleTests(Base):
    def cfg(self, old, new, name="client.yaml"):
        self.t.edit(old, new, "configs", name)

    def test_good_configs_pass(self):
        self.assertEqual(self.t.lint(), [])

    def test_cfg001(self):
        self.cfg("region: US", "region: EU_868")
        self.assertOnly("CFG001")

    def test_cfg002(self):
        self.cfg("modem_preset: LONG_FAST", "modem_preset: NOPE")
        self.assertOnly("CFG002")
        self.t.edit("    modem_preset: NOPE\n", "", "configs", "client.yaml")
        self.assertOnly("CFG002")

    def test_cfg003_error_and_warning(self):
        self.cfg("hop_limit: 3", "hop_limit: 8")
        self.assertOnly("CFG003")
        self.assertEqual(self.t.lint()[0]["severity"], "error")
        self.cfg("hop_limit: 8", "hop_limit: 5")
        f = self.t.lint()
        self.assertEqual([(x["id"], x["severity"]) for x in f], [("CFG003", "warning")])

    def test_cfg004(self):
        self.cfg("tx_power: 20", "tx_power: 21")
        self.assertOnly("CFG004")
        self.cfg("tx_power: 21", "tx_power: 31")
        self.assertOnly("CFG004")
        self.cfg("tx_power: 31", "tx_power: 20")
        self.assertEqual(self.t.lint(), [])

    def test_cfg005(self):
        self.cfg('"PLACEHOLDER"', '"https://example.invalid/x"')
        self.assertOnly("CFG005")

    def test_cfg006(self):
        self.cfg("role: CLIENT", "role: ROUTER")
        self.assertOnly("CFG006")
        self.cfg("role: ROUTER", "role: TRACKER")
        self.assertOnly("CFG006")

    def test_cfg006_router_allowed_in_fixed_router(self):
        self.assertEqual(self.t.lint(), [])
        self.assertIn("role: ROUTER", self.t.read("configs", "fixed-router.yaml"))

    def test_cfg007(self):
        self.cfg("mode: RANDOM_PIN", "mode: NO_PIN")
        self.assertOnly("CFG007")
        self.cfg("mode: NO_PIN", "mode: FIXED_PIN")
        self.assertOnly("CFG007")
        self.cfg("mode: FIXED_PIN", "mode: FIXED_PIN\n    fixed_pin: 482913")
        self.assertEqual(self.t.lint(), [])

    def test_cfg008_duplicate_and_length(self):
        self.cfg('"K01"', '"K02"')
        self.assertOnly("CFG008")
        self.cfg('"K02"', '"K0001"')
        self.assertOnly("CFG008")

    def test_cfg009(self):
        self.cfg("lora:\n", "lora: {region: US\n")
        f = self.t.lint()
        self.assertEqual([x["id"] for x in f], ["CFG009"])
        self.assertEqual(f[0]["line"], 9)


class SampleTests(Base):
    def test_each_bad_config_gives_its_id(self):
        for n in range(1, 10):
            fid = f"CFG00{n}"
            with self.subTest(fid):
                t = Tree()
                self.addCleanup(t.cleanup)
                shutil.copy(os.path.join(BAD, "configs", fid + ".yaml"), t.path("configs"))
                found = t.lint()
                self.assertEqual({f["id"] for f in found}, {fid})
                self.assertTrue(all(f["file"].endswith(fid + ".yaml") for f in found))

    def test_each_bad_doc_gives_its_id(self):
        for fid in ("DOC003", "DOC004", "DOC005", "DOC006", "DOC007", "DOC008", "DOC012"):
            with self.subTest(fid):
                t = Tree()
                self.addCleanup(t.cleanup)
                folder = os.path.join(BAD, "docs", fid)
                for name in os.listdir(folder):
                    shutil.copy(os.path.join(folder, name), t.path("docs", name))
                self.assertEqual(t.ids(), [fid])


class NodeCardTests(unittest.TestCase):
    def test_card_has_six_lines(self):
        with open(os.path.join(ROOT, "configs", "client.yaml"), encoding="utf-8") as f:
            card = render_card.render(f.read())
        self.assertEqual(card, ["Kit 01 (K01)", "Role: CLIENT", "Region: US", "Preset: LONG_FAST",
                                "Channel: Demo Mesh", "Short text messages only. Not for emergencies."])

    def test_card_for_router(self):
        with open(os.path.join(ROOT, "configs", "fixed-router.yaml"), encoding="utf-8") as f:
            card = render_card.render(f.read())
        self.assertEqual(card[0], "Kit 03 (K03)")
        self.assertEqual(card[1], "Role: ROUTER")

    def test_card_fallbacks_and_errors(self):
        card = render_card.render('owner: "Kit 09"\n')
        self.assertEqual(card[1:5], ["Role: (not set)", "Region: (not set)", "Preset: (not set)", "Channel: (not set)"])
        with self.assertRaises(YamlError):
            render_card.render("lora: {region: US\n")


class DocRuleTests(Base):
    def d(self, old, new, name):
        self.t.edit(old, new, "docs", name)

    def test_good_docs_pass(self):
        self.assertEqual(self.t.lint(), [])

    def test_doc001(self):
        self.d("Revision: A\n", "", "01-concepts.md")
        self.assertOnly("DOC001")
        self.d("Doc-ID: MRK-01", "Doc-ID: X1", "01-concepts.md")
        self.assertOnly("DOC001")

    def test_doc002(self):
        self.d("Status: draft", "Status: reviewed", "01-concepts.md")
        self.assertOnly("DOC002")
        self.d("Reviewed-By: none", "Reviewed-By: A. Reviewer", "01-concepts.md")
        self.d("Reviewed-Date: none", "Reviewed-Date: 2026-12-01", "01-concepts.md")
        self.assertEqual(self.t.lint(), [])

    def test_doc003(self):
        self.d("## Steps\n", "## Do it\n", "04-configure.md")
        self.assertOnly("DOC003")

    def test_doc003_order(self):
        self.d("## Purpose", "## References", "05-placement.md")
        self.d("\n## References\n- Document 01", "\n## Purpose\n- Document 01", "05-placement.md")
        self.assertIn("DOC003", self.t.ids())

    def test_doc004(self):
        self.d("WARNING: Do not place", "Do not place", "05-placement.md")
        self.assertOnly("DOC004")

    def test_doc005(self):
        self.d("1. Safety: Choose", "1. Choose", "05-placement.md")
        self.assertOnly("DOC005")

    def test_doc006(self):
        self.d("\n3. Keep the kit away", "\n4. Keep the kit away", "05-placement.md")
        self.assertOnly("DOC006")

    def test_doc007(self):
        self.d("[P-006]", "[P-042]", "05-placement.md")
        self.assertEqual(self.t.ids(), ["DOC007"])

    def test_doc008(self):
        self.d("| [P-008] |", "| P-008 |", "02-parts-and-tools.md")
        self.assertOnly("DOC008")

    def test_doc009(self):
        p = ("parts", "parts.csv")
        self.t.edit("P-004,USB cable,USB-C; 0.3 to 1 m; data and power,1,each,none,yes",
                    "P-004,USB cable,USB-C; 0.3 to 1 m; data and power,0,each,none,yes", *p)
        self.assertIn("DOC009", self.t.ids())
        self.t.edit(",0,each,none,yes", ",1,each,none,yes", *p)
        self.t.edit("P-008,", "P-007,", *p)
        self.assertIn("DOC009", self.t.ids())
        self.t.edit("P-007,Resealable", "P-009,Resealable", *p)
        self.assertIn("DOC009", self.t.ids())
        self.t.edit("P-009,Resealable", "P-008,Resealable", *p)
        self.t.edit("Do not stick it to a hot surface", "", *p)
        self.assertIn("DOC009", self.t.ids())
        self.t.edit("part_id,name", "id,name", *p)
        self.assertIn("DOC009", self.t.ids())

    def test_doc010(self):
        self.d("Keep the antenna upright", "Plug it in an outlet. Keep the antenna upright", "05-placement.md")
        self.assertOnly("DOC010")
        self.d("Plug it in an outlet. ", "", "05-placement.md")
        self.d("## Purpose", "WARNING: never use an inverter.\n\n## Purpose", "05-placement.md")
        self.assertEqual(self.t.lint(), [])

    def test_doc011(self):
        self.d("3. Screw", "3. Charge the bare cell. Screw", "03-assemble.md")
        self.assertOnly("DOC011")
        self.d("Charge the bare cell.", "Do not charge a bare cell.", "03-assemble.md")
        self.assertEqual(self.t.lint(), [])

    def test_doc012(self):
        self.d("Not for emergency calls. Call the emergency number.\n", "", "00-read-first.md")
        self.assertOnly("DOC012")

    def test_doc013(self):
        self.d("It gives no promise", "It is certified. It gives no promise", "00-read-first.md")
        self.assertOnly("DOC013")
        self.d("It is certified.", "It is not certified.", "00-read-first.md")
        self.assertEqual(self.t.lint(), [])

    def test_doc014(self):
        self.t.write(self.t.read("docs", "07-test-record.md").replace("snr", "xxx"), "docs", "07-test-record.md")
        found = self.t.lint()
        self.assertEqual({f["id"] for f in found}, {"DOC014"})
        self.assertIn("snr", found[0]["message"])


class CliTests(Base):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = meshlint.main(list(args))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def dirs(self):
        return [self.t.path(d) for d in ("docs", "parts", "configs")]

    def test_exit_codes(self):
        code, out = self.run_cli(*self.dirs())
        self.assertEqual(code, 0)
        self.assertIn("files=14 findings=0 errors=0 warnings=0", out)
        self.t.edit("region: US", "region: EU_868", "configs", "client.yaml")
        code, out = self.run_cli(*self.dirs())
        self.assertEqual(code, 1)
        self.assertRegex(out, r"client\.yaml:\d+ CFG001 ")
        self.assertEqual(self.run_cli("only-one")[0], 2)
        self.assertEqual(self.run_cli("a", "b", "c")[0], 2)

    def test_json_output(self):
        self.t.edit("hop_limit: 3", "hop_limit: 5", "configs", "client.yaml")
        code, out = self.run_cli(*self.dirs(), "--json")
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual(len(rows), 1)
        self.assertEqual(set(rows[0]), {"id", "severity", "file", "line", "message"})
        self.assertEqual(rows[0]["severity"], "warning")

    def test_strict_counts_warnings(self):
        self.t.edit("hop_limit: 3", "hop_limit: 5", "configs", "client.yaml")
        self.assertEqual(self.run_cli(*self.dirs(), "--strict")[0], 1)


class RealRepoTests(unittest.TestCase):
    def test_real_repository_has_zero_errors(self):
        _, found = meshlint.run(os.path.join(ROOT, "docs"), os.path.join(ROOT, "parts"),
                                os.path.join(ROOT, "configs"))
        self.assertEqual(found, [])

    def test_placeholder_everywhere(self):
        for folder in (os.path.join(ROOT, "configs"), os.path.join(BAD, "configs")):
            for name in os.listdir(folder):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    text = f.read()
                if "CFG005" in name:
                    continue
                self.assertIn('channel_url: "PLACEHOLDER"', text, name)

    def test_demo_cli_and_card_exit_zero(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(render_card.main([os.path.join(ROOT, "configs", "client.yaml")]), 0)
        self.assertEqual(len(out.getvalue().splitlines()), 6)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(render_card.main([]), 2)
            self.assertEqual(render_card.main(["no-such-file.yaml"]), 1)


if __name__ == "__main__":
    unittest.main()
