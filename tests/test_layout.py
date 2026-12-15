"""Run with python -m unittest discover -s tests from the checkout."""

import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

SKILL = Path(__file__).resolve().parents[1] / "01-wechat-layout"
sys.path.insert(0, str(SKILL / "scripts"))
from editorial import read_article, review
from render_longimage import block_html, browser_path, image_uri, path_for, validate
from themes import THEMES, choose


class Editorial(unittest.TestCase):
    def test_evidence_preserved(self):
        m = read_article(
            "# 只排版\n\n大家一致认为，这是里程碑。\n原样保留 5.1%。\n\n## 复测\n尚未结束。"
        )
        before = json.dumps(m)
        self.assertEqual({"归因", "拔高"}, {v["issue"] for v in review(m)})
        self.assertEqual(before, json.dumps(m))
        self.assertIn("。\n原样保留 5.1%。", m["sections"][0]["blocks"][1]["text"])

    def test_chat_requires_confirmation_and_escapes_text(self):
        b = {"type": "wechat_text", "text": "<b>大家一致</b>"}
        with self.assertRaises(ValueError):
            block_html(b, {}, SKILL, 750)
        b["verified"] = True
        self.assertIn("&lt;b&gt;", block_html(b, {}, SKILL, 750))
        self.assertFalse(review({"sections": [{"id": "chat", "blocks": [b]}]}))

    def test_whole_paragraph_review_and_quotes(self):
        m = read_article(
            "# 合作记录\n\n「大家一致认为，这是一座里程碑。」\n\n这次试用换了一种办法。\n\n这次试用留下了一条记录。\n\n这次试用大家都在现场。\n\n这说明所有人都能独立完成这项工作。"
        )
        issues = review(m)
        self.assertFalse(any(row["block"] == 2 for row in issues))
        self.assertTrue(
            {"连续起句", "推论范围"}.issubset({row["issue"] for row in issues})
        )

    def test_protect_words_and_orientation(self):
        markup = block_html(
            {"type": "body", "runs": [{"text": "地球 Online", "keep": True}]},
            {},
            SKILL,
            750,
        )
        self.assertIn('class="tail">地球 Online', markup)
        with tempfile.TemporaryDirectory() as d:
            exif = Image.Exif()
            exif[274] = 6
            exif[315] = "private author"
            Image.new("RGB", (22, 12), "red").save(Path(d) / "phone.jpg", exif=exif)
            for spec, size in [
                ({"src": "phone.jpg"}, (12, 22)),
                ({"src": "phone.jpg", "crop": [14, 2, 20, 9]}, (6, 7)),
            ]:
                data = image_uri(spec, Path(d)).split(",")[1]
                with Image.open(io.BytesIO(base64.b64decode(data))) as im:
                    self.assertEqual(im.size, size)
                    self.assertFalse(im.getexif())

    def test_selection(self):
        self.assertEqual(len(choose({}, "all")), 10)
        self.assertEqual(len(choose({"genre": "essay"})), 3)
        self.assertEqual(choose({"themes": ["grove"]}, "beam"), ["beam"])
        for bad in ["a,b", "orbit,orbit", "../orbit"]:
            with self.assertRaises(ValueError):
                choose({}, bad)

    def test_unsafe_names_and_markup(self):
        with self.assertRaises(ValueError):
            path_for("@skill/../x", SKILL)
        for bad in ["# X\n![y](https://example.com/a.png)", "# A\n# B", "## X"]:
            with self.assertRaises(ValueError):
                read_article(bad)
        m = read_article("# A\n@signoff")
        with self.assertRaises(ValueError):
            validate(m, ["arch"], SimpleNamespace(prefix="../out", slice_height=100))

    def test_redaction_then_crop_and_protect(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGB", (20, 16), "#1e1e1f").save(Path(d) / "source.png")
            spec = {
                "src": "source.png",
                "crop": [2, 2, 16, 16],
                "page_color": "#1e1e1f",
                "redactions": [{"rect": [6, 6, 9, 9], "fill": "#223344"}],
            }
            with self.assertRaises(ValueError):
                image_uri(spec, Path(d))
            spec["protect"] = [[1, 1, 3, 3]]
            data = image_uri(spec, Path(d)).split(",")[1]
            with Image.open(io.BytesIO(base64.b64decode(data))) as im:
                self.assertEqual(im.size, (14, 14))
                self.assertEqual(im.getpixel((0, 0))[3], 0)
                self.assertEqual(im.getpixel((2, 2)), (30, 30, 31, 255))
                self.assertEqual(im.getpixel((4, 4)), (34, 51, 68, 255))


class Browser(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def export(self, m, *opts):
        path = self.out / "input.json"
        path.write_text(json.dumps(m), encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts/render_longimage.py"),
                "--manifest",
                str(path),
                "--out",
                str(self.out),
                *opts,
            ],
            check=True,
            stdout=subprocess.PIPE,
        )
        return json.loads(
            (self.out / "longimage-render-report.json").read_text(encoding="utf-8")
        )

    def assert_footer(self, im, row, light):
        # Test final pixels, not just CSS. The English source is white on black.
        top = round(row["layout"][-1]["y"])
        paper = im.getpixel((10, top - 20))[:3] if light else (0, 0, 0)
        self.assertEqual(
            row["signature_color"], "rgb(0, 0, 0)" if light else "rgb(255, 255, 255)"
        )
        self.assertEqual(im.getpixel((10, im.height - 10))[:3], paper)
        for start, end in [(71, 130), (149, 172)]:
            area = im.crop((54, top + start, 650, top + end)).convert("RGB")
            self.assertGreater(
                sum(n for n, rgb in area.getcolors(65536) if rgb == paper),
                area.width * area.height * 0.35,
            )
            lo, hi = area.convert("L").getextrema()
            self.assertEqual(lo, 0)
            self.assertGreater(hi, 215)

    def test_signed_footer(self):
        m = read_article("# 试读\n\n文末也有署名。")
        m["scale"] = 1
        m["sections"][0]["blocks"].append({"type": "signature"})
        m["credits"] = {"content": "甲", "review": "乙"}
        for row in self.export(m, "--themes", "grove,orbit")["checks"]:
            with Image.open(self.out / row["image"]) as im:
                self.assert_footer(im, row, row["variant"] == "grove")
            self.assertEqual(row["credits"], ["内容：甲", "审核：乙"])

    def test_word_boundaries_and_long_cover(self):
        title = "我想请你陪我穿过图书馆前的那片树林，再去看看那个没画完的院子"
        m = read_article(
            "# "
            + title
            + "\n\n@intro 这一次，我想把零一玩家的故事说给第一次来的队友听。\n\n看一看，\n别急着下结论。"
        )
        m["keep_phrases"] = ["图书馆前"]
        m["scale"] = 1
        report = self.export(m, "--themes", "folio,grove")
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=browser_path(p, os.getenv("LONGIMAGE_BROWSER"))
            )
            page = browser.new_page(
                viewport={"width": 750, "height": 1024}, java_script_enabled=False
            )
            for row in report["checks"]:
                self.assertEqual(row["cover_composition"], "cover stock long")
                page.goto((self.out / row["html"]).as_uri())
                self.assertEqual(page.locator("h1").text_content(), title)
                lines = page.locator("h1 .typeset-line").all_text_contents()
                self.assertTrue(any("图书馆前" in line for line in lines))
                self.assertEqual(
                    page.locator(".body").inner_text(), "看一看，\n别急着下结论。"
                )
                self.assertFalse(page.locator("script").count())
            browser.close()

    def test_portable_gallery_works_without_its_folder(self):
        m = read_article(
            "# 旧时光\n\n## 试读\n\n"
            + "\n\n".join(["看一看树下的长椅，留一点空位给第一次来的读者。"] * 7)
        )
        m["scale"] = 1
        report = self.export(m, "--themes", "folio,arch,tide,grove", "--portable")
        self.assertEqual(
            report["checks"][0]["cover_composition"], "cover stock vertical"
        )
        detached = self.out / "detached"
        detached.mkdir()
        single = detached / "proof.html"
        (self.out / "longimage-preview.html").rename(single)
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=browser_path(p, os.getenv("LONGIMAGE_BROWSER"))
            )
            page = browser.new_page(
                viewport={"width": 375, "height": 790}, offline=True
            )
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(single.as_uri())
            self.assertEqual(page.locator(".poster:visible").count(), 4)
            self.assertTrue(
                page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            )
            self.assertTrue(
                page.locator("article img").evaluate_all(
                    "els=>els.every(e=>e.src.startsWith('data:image/jpeg;'))"
                )
            )
            page.locator(".poster").first.click()
            page.locator("#enlarged").evaluate("e=>e.decode()")
            self.assertIn("银盐画册", page.locator("#readerTitle").inner_text())
            page.locator("#paper").evaluate("el=>el.scrollTop=600")
            page.keyboard.press("ArrowRight")
            page.locator("#enlarged").evaluate("e=>e.decode()")
            self.assertIn("建筑档案", page.locator("#readerTitle").inner_text())
            self.assertGreater(page.locator("#paper").evaluate("e=>e.scrollTop"), 300)
            page.keyboard.press("Escape")
            page.locator("#mode").click()
            self.assertEqual(page.locator(".preview:visible").count(), 4)
            self.assertFalse(errors)
            browser.close()

    def test_themes_gallery_slices(self):
        m = read_article((SKILL / "examples/player.md").read_text(encoding="utf-8"))
        m["scale"] = 1
        report = self.export(m, "--themes", "all", "--slice-height", "1180")
        self.assertTrue(report["content_identical"])
        self.assertEqual(
            len(THEMES), len({r["layout_sha256"] for r in report["checks"]})
        )
        for row in report["checks"]:
            self.assertTrue((self.out / row["cover"]).exists())
            self.assertFalse(row["overflow"])
            paper = row["variant"] in {"folio", "cobalt", "arch"}
            self.assertEqual(row["logo_inks"], ["black" if paper else "white"])
            if paper:
                # The letterforms sit on the actual paper, including counters and
                # spaces. A white-on-black plaque inverts the dominant color.
                with Image.open(self.out / row["cover"]) as cover:
                    mark = cover.crop((54, 54, 248, 104)).convert("L")
                    hist = mark.histogram()
                    self.assertGreater(sum(hist[:16]), 1000)
                    self.assertGreater(sum(hist[200:]), mark.width * mark.height * 0.5)
            with Image.open(self.out / row["image"]) as im:
                self.assert_footer(im, row, paper or row["variant"] == "grove")
                y = 0
                for f in row["slices"]:
                    with Image.open(self.out / f) as part:
                        area = im.crop((0, y, im.width, y + part.height))
                        self.assertIsNone(ImageChops.difference(area, part).getbbox())
                        y += part.height
                        self.assertFalse(
                            any(
                                g["y"] + 1 < y < g["y"] + g["h"] - 1
                                for g in row["layout"]
                            )
                        )
                self.assertEqual(y, im.height)
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=browser_path(p, os.getenv("LONGIMAGE_BROWSER"))
            )
            page = browser.new_page(viewport={"width": 1280, "height": 780})
            page.goto((self.out / "longimage-gallery.html").as_uri())
            for i in (0, 2):
                page.locator("input").nth(i).check()
            page.locator("#shortlist").click()
            self.assertEqual(page.locator("article:visible").count(), 2)
            page.locator("#sync").click()
            panels = page.locator("article:visible .preview")
            panels.first.focus()
            panels.first.evaluate("el=>el.scrollTop=300")
            page.wait_for_function(
                "document.querySelectorAll('article:not([hidden]) .preview')[1].scrollTop>10",
                timeout=3000,
            )
            page.locator("#jump").select_option(label="02　往回走几步")
            errors = panels.evaluate_all("""els=>els.map(el=>{
              const i=Number(document.querySelector('#jump').value);
              return Math.abs(JSON.parse(el.dataset.y)[i]*el.clientWidth - el.scrollTop);
            })""")
            self.assertLess(max(errors), 2)
            page.locator("#shortlist").click()
            self.assertEqual(page.locator("article:visible").count(), 10)
            page.set_viewport_size({"width": 375, "height": 730})
            self.assertTrue(
                page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            )
            page.goto((self.out / "longimage-cobalt.html").as_uri())
            self.assertEqual(
                page.locator("h2").evaluate_all("els=>els.map(h=>h.dataset.number)"),
                ["01", "02", "03"],
            )
            browser.close()

    def test_own_cover_and_inline_plate(self):
        m = read_article(
            "@logo\n@cover ![门口](@skill/examples/side-door.jpg)\n# 拐个弯\n\n@intro 在院子里。\n\n@plate ![另一张图](@skill/assets/backgrounds/grove.jpg)\n@caption 树影\n\n@coda 门开着。"
        )
        m["scale"] = 1
        report = self.export(m, "--themes", "grove,beam", "--slice-height", "880")
        self.assertTrue(report["content_identical"])
        for row in report["checks"]:
            self.assertEqual(
                row["logo_inks"], ["black" if row["variant"] == "grove" else "white"]
            )
            self.assertEqual(len(row["image_scales"]), 2)
            self.assertTrue((self.out / row["cover"]).exists())
            src = (self.out / row["html"]).read_text(encoding="utf-8")
            self.assertIn('alt="门口"', src)
            self.assertIn('class="block coda"', src)

    def test_logo_reads_local_background_and_respects_user_image(self):
        m = read_article("@logo\n# 门口")
        m["scale"] = 1
        first = m["sections"][0]
        first["background"] = {
            "src": "paper.png",
            "opacity": 1,
            "top": -150,
            "height": 600,
        }
        for background, theme, expected in [
            ("white", "orbit", "black"),
            ("black", "arch", "white"),
        ]:
            Image.new("RGB", (50, 50), background).save(self.out / "paper.png")
            row = self.export(m, "--themes", theme)["checks"][0]
            self.assertEqual(row["logo_inks"], [expected])
            self.assertIn(
                f'data-ink="{expected}"',
                (self.out / row["html"]).read_text(encoding="utf-8"),
            )
        first["blocks"][0]["src"] = "@skill/assets/brand/logo-white.png"
        self.assertEqual(
            self.export(m, "--themes", "folio")["checks"][0]["logo_inks"], ["custom"]
        )

    def test_original_variants_and_tiled_capture(self):
        m = read_article("# 测试\n\n## 留下记录\n" + "\n\n".join(["先试一次。"] * 58))
        m["scale"] = 2
        m["variants"] = [
            {"name": "blue", "accent": "#64B5FF"},
            {"name": "orange", "accent": "#FFAA64"},
        ]
        m["credits"] = {"content": "甲", "review": "乙"}
        m["sections"][-1]["blocks"] += [
            {"type": "body", "runs": [{"text": "原话以外", "highlight": True}]},
            {
                "type": "wechat_text",
                "side": "right",
                "verified": True,
                "text": "收到。",
            },
            {"type": "signature"},
        ]
        report = self.export(m)
        self.assertTrue(report["comparison_identical"])
        self.assertGreater(report["checks"][0]["tiles"], 1)
        self.assertEqual(report["checks"][0]["credits"], ["内容：甲", "审核：乙"])
        self.assertNotEqual(
            (self.out / "longimage-blue.png").read_bytes(),
            (self.out / "longimage-orange.png").read_bytes(),
        )
