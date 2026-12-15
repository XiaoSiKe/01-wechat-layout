"""Derived from Sparkfengtu/WeChat-Official-Account-Long-Image v1.1.0.
Modified 2026-12-16 for 01-wechat-layout. See LICENSE (GPL v3).
"""

import argparse
import base64
import hashlib
import html
import io
import json
import math
import os
import re
import shutil
import tempfile
import unicodedata
from itertools import pairwise
from pathlib import Path

from editorial import read_article, review
from gallery import gallery
from PIL import (
    Image,
    ImageChops,
    ImageColor,
    ImageDraw,
    ImageFilter,
    ImageOps,
    ImageStat,
)
from playwright.sync_api import sync_playwright
from themes import THEMES, art, choose, stylesheet

SKILL = Path(__file__).resolve().parents[1]


def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def uri_bytes(blob, mime):
    return f"data:{mime};base64," + base64.b64encode(blob).decode("ascii")


def path_for(value, base):
    if value.startswith("@skill/"):
        path = (SKILL / value[7:]).resolve()
        if not path.is_relative_to(SKILL):
            raise ValueError("Skill asset path escapes the skill directory")
        return path
    path = Path(value)
    return path if path.is_absolute() else (base / path).resolve()


def rect_checked(rect, size):
    l, t, r, b = [int(v) for v in rect]
    if not (0 <= l < r <= size[0] and 0 <= t < b <= size[1]):
        raise ValueError(f"Invalid rectangle {rect} for image {size}")
    return l, t, r, b


def image_uri(spec, base):
    # Existing crop/privacy rectangles use the original encoded pixel grid.
    operations = {
        "redactions",
        "blurs",
        "crop",
        "page_color",
        "transparent_black",
        "protect",
    }
    edited = not operations.isdisjoint(spec)
    with Image.open(path_for(spec["src"], base)) as source:
        im = (source if edited else ImageOps.exif_transpose(source)).convert("RGBA")
    draw = ImageDraw.Draw(im)
    for entry in spec.get("redactions", []):
        l, t, r, b = rect_checked(entry["rect"], im.size)
        draw.rectangle((l, t, r - 1, b - 1), fill=entry.get("fill", "#000000"))
    for entry in spec.get("blurs", []):
        rect = rect_checked(entry["rect"], im.size)
        blur = im.crop(rect).filter(
            ImageFilter.GaussianBlur(max(12, float(entry.get("radius", 20))))
        )
        im.paste(blur, rect[:2])
    if "crop" in spec:
        im = im.crop(rect_checked(spec["crop"], im.size))
    if "page_color" in spec:
        if spec.get("transparent_black") or "protect" not in spec:
            raise ValueError(
                "page_color requires explicit protect and excludes transparent_black"
            )
        color = ImageColor.getrgb(spec["page_color"])
        if len(color) != 3:
            raise ValueError("page_color must be RGB")
        diff = ImageChops.difference(
            im.convert("RGB"), Image.new("RGB", im.size, color)
        )
        red, green, blue = diff.split()
        match = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        mask = match.point([255] + [0] * 255)
        draw_mask = ImageDraw.Draw(mask)
        for rect in spec["protect"]:
            l, t, r, b = rect_checked(rect, im.size)
            draw_mask.rectangle((l, t, r - 1, b - 1), fill=0)
        im.paste((0, 0, 0, 0), (0, 0, *im.size), mask)
    if spec.get("transparent_black"):
        protect = [rect_checked(r, im.size) for r in spec.get("protect", [])]
        if not protect:
            raise ValueError(
                "transparent_black needs explicit protected content rectangles"
            )
        pixels = im.load()
        for y in range(im.height):
            for x in range(im.width):
                if any(l <= x < r and t <= y < b for l, t, r, b in protect):
                    continue
                red, green, blue, alpha = pixels[x, y]
                level = max(red, green, blue)
                if level < 10:
                    pixels[x, y] = red, green, blue, 0
                elif level < 25:
                    pixels[x, y] = red, green, blue, round(alpha * (level - 10) / 15)
    buf = io.BytesIO()
    im.info.clear()
    # Lossless for screenshots and all pixel operations. Re-encode photo assets
    # without EXIF, embedded thumbnails or other source metadata.
    if Path(spec["src"]).suffix.lower() in {".jpg", ".jpeg"} and not edited:
        im.convert("RGB").save(buf, format="JPEG", quality=94)
        return uri_bytes(buf.getvalue(), "image/jpeg")
    im.save(buf, format="PNG")
    return uri_bytes(buf.getvalue(), "image/png")


def rich(block):
    runs = block.get("runs", [{"text": block.get("text", "")}])
    # CSS pretty wrapping is not sufficient for all CJK endings. Bind a short
    # terminal group without changing the wording or inserting spacing.
    full = "".join(r["text"] for r in runs)
    last = max((i for i, r in enumerate(runs) if r["text"].strip()), default=-1)
    result = []
    for i, run in enumerate(runs):
        text = run["text"]
        ending = text[-6:]
        bind = (
            block.get("type") in ("body", "intro", "note", "pull", "coda")
            and "\n" not in full
            and i == last
            and len(text) >= 6
            and sum("\u4e00" <= c <= "\u9fff" for c in ending) >= 3
        )
        value = (
            (
                html.escape(text[:-6])
                + '<span class="tail">'
                + html.escape(ending)
                + "</span>"
            )
            if bind
            else html.escape(text).replace("\n", "<br>")
        )
        if run.get("keep") and "\n" not in text:
            value = '<span class="tail">' + html.escape(text) + "</span>"
        result.append(
            ('<span class="accent">' if run.get("highlight") else "")
            + value
            + ("</span>" if run.get("highlight") else "")
        )
    return "".join(result)


def block_html(block, manifest, base, width, logo_ink="white"):
    kind = block["type"]
    attrs = []
    if "margin_top" in block:
        attrs.append(f"margin-top:{float(block['margin_top'])}px")
    if "size" in block:
        attrs.append(f"font-size:{float(block['size'])}px")
    style = html.escape(";".join(attrs), quote=True)
    if kind == "logo":
        if "src" in block:
            spec = {"src": block["src"]}
            ink = "custom"
        else:
            ink = logo_ink
            spec = {"src": f"@skill/assets/brand/logo-{ink}.png"}
            # The official black PNG includes a transparent safety margin.
            # The masthead supplies that margin for both versions.
            if ink == "black":
                with Image.open(path_for(spec["src"], base)) as logo:
                    spec["crop"] = logo.getchannel("A").getbbox()
        return f'<div class="block logo" data-ink="{ink}" style="{style}"><img src="{image_uri(spec, base)}" alt="零一玩家 01PLAYER"></div>'
    if kind == "signoff":
        english = image_uri({"src": "@skill/assets/brand/signature-english.png"}, base)
        return f'<div class="block signature" style="{style}"><p class="slogan">让一切，从此刻发生！</p><img class="english-signature" src="{english}" alt="LET IT ALL HAPPEN, STARTING NOW!"></div>'
    if kind == "signature":
        credits = manifest.get("credits", {})
        if not credits.get("content") or not credits.get("review"):
            raise ValueError("Signature requires confirmed content and review names")
        english = image_uri({"src": "@skill/assets/brand/signature-english.png"}, base)
        return f'''<div class="block signature" style="{style}"><p class="slogan">让一切，从此刻发生！</p><img class="english-signature" src="{english}" alt="LET IT ALL HAPPEN, STARTING NOW!"><p class="credits">内容：{html.escape(credits["content"])}<br>审核：{html.escape(credits["review"])}</p></div>'''
    if kind == "wechat_text":
        if not block.get("verified") is True or not block.get("text", "").strip():
            raise ValueError("wechat_text needs verified source text")
        side = block.get("side", "left")
        if side not in ("left", "right"):
            raise ValueError("Invalid message side")
        avatar = ""
        if "avatar" in block:
            spec = block["avatar"]
            rect = spec["crop"]
            url = image_uri(
                {
                    "src": spec["src"],
                    "crop": rect,
                    "blurs": [{"rect": rect, "radius": 24}],
                },
                base,
            )
            avatar = f'<img src="{url}" alt="">'
        label = html.escape(block.get("label", ""))
        if label:
            label = f'<div class="wx-label">{label}</div>'
        message = html.escape(block["text"])
        return f'<div class="block wx {side}" style="{style}">{avatar}<div class="wx-msg">{label}{message}</div></div>'
    if kind == "plate":
        url = image_uri(block, base)
        alt = html.escape(block.get("alt", ""), quote=True)
        return f'<figure class="block picture plate" style="{style}"><img src="{url}" alt="{alt}"></figure>'
    if kind == "image":
        img_width = float(block.get("width", width - 108))
        if img_width > width:
            raise ValueError("Image width exceeds canvas")
        if "page_color" in block and block.get("glow"):
            style += ";isolation:isolate"
        offset = ((width - 108) - img_width) / 2
        style += f";width:{img_width}px;margin-left:{offset}px"
        return f'<figure class="block picture{" wx-glow" if block.get("glow") and "page_color" in block else ""}"  style="{style}"><img src="{image_uri(block, base)}" alt="{html.escape(block.get("alt", ""), quote=True)}"></figure>'
    tags = {
        "pull": "aside",
        "coda": "p",
        "title": "h1",
        "heading": "h2",
        "body": "p",
        "intro": "p",
        "note": "p",
        "label": "p",
        "caption": "p",
        "latin": "p",
    }
    if kind not in tags:
        raise ValueError("Unknown block type: " + kind)
    keep = " data-keep" if any(run.get("keep") for run in block.get("runs", [])) else ""
    return f'<{tags[kind]} class="block {kind}" style="{style}"{keep}>{rich(block)}</{tags[kind]}>'


def cover_header(items, parts, end, graphic, source, theme):
    """Move the rubric independently of the mark, never reorder the author's text."""
    title = items[end]
    text = "".join(r["text"] for r in title.get("runs", [title]))
    length = max(
        sum(1 if unicodedata.east_asian_width(c) in "WFA" else 0.58 for c in line)
        for line in text.split("\n")
    )
    vertical = (
        theme == "folio"
        and source == "stock"
        and "size" not in title
        and re.fullmatch(r"[\u3400-\u9fff]{2,8}", text)
    )
    measure = (
        "vertical"
        if vertical
        else "long"
        if length > 12
        else "medium"
        if length > 7
        else "short"
    )
    split = end - 1 if end and items[end - 1]["type"] == "label" else end
    mast = "".join(parts[:split])
    rubric = "".join(parts[split:end])
    return (
        f'<header class="cover {source} {measure}"><div class="mast">{mast}</div>'
        f"{rubric}{graphic}{parts[end]}</header>"
    )


def document(manifest, base, accent, theme=None, ink_overrides=None):
    width = int(manifest.get("width", 750))
    font = (SKILL / "assets/fonts/Orbitron.ttf").read_bytes()
    sections = []
    chapter = 0
    cover_image = manifest.get("cover_image")
    if cover_image and not theme:
        raise ValueError("Use themes with cover_image, not classic variants")
    placed = False
    for index, section in enumerate(manifest["sections"]):
        bg_html = ""
        if section.get("background"):
            bg = section["background"]
            flip = "scaleX(-1)" if bg.get("flip") else "none"
            opacity = float(bg.get("opacity", 0.45))
            if not 0 < opacity <= 1:
                raise ValueError("Background opacity must be visible")
            top = float(bg.get("top", 0))
            height = float(bg.get("height", 800))
            bg_html = f'<div class="background" style="top:{top}px;height:{height}px;opacity:{opacity}"><img src="{image_uri(bg, base)}" alt="" style="transform:{flip}"></div>'
        items = section["blocks"]
        # Grove's built-in photograph runs behind the masthead. A supplied
        # front image sits below it, leaving the paper visible behind the logo.
        light = theme in ("folio", "cobalt", "arch") or (
            theme == "grove"
            and (
                index > 0
                or cover_image
                or bg_html
                or not any(b["type"] == "title" for b in items)
            )
        )
        ink = (ink_overrides or {}).get(index, "black" if light else "white")
        parts = [block_html(b, manifest, base, width, ink) for b in items]
        for i, block in enumerate(items):
            if block["type"] == "heading":
                chapter += 1
                parts[i] = parts[i].replace(
                    "<h2 ", f'<h2 data-number="{chapter:02}" ', 1
                )
        if theme and not index:
            end = next((i for i, b in enumerate(items) if b["type"] == "title"), None)
            if end is not None and all(
                b["type"] in ("logo", "latin", "label") for b in items[:end]
            ):
                if cover_image:
                    alt = html.escape(cover_image.get("alt", ""), quote=True)
                    graphic = f'<figure class="front"><img alt="{alt}" src="{image_uri(cover_image, base)}"></figure>'
                    placed = True
                else:
                    graphic = art(theme) if not bg_html else '<div class="art"></div>'
                source = (
                    "supplied" if cover_image else "backdrop" if bg_html else "stock"
                )
                parts[: end + 1] = [
                    cover_header(items, parts, end, graphic, source, theme)
                ]
        blocks = "".join(parts)
        margin = float(section.get("margin_top", 98 if index else 0))
        sections.append(
            f'<section id="{html.escape(section["id"], quote=True)}" style="margin-top:{margin}px">{bg_html}<div class="content">{blocks}</div></section>'
        )
    if cover_image and not placed:
        raise ValueError("Place title before the body for cover_image")
    css = (
        """
    @font-face{font-family:Orbitron;src:url(FONT) format("truetype");font-weight:100 900;font-display:block}
    *{box-sizing:border-box}html,body{margin:0;background:#000;color:#f5f5f5}body{font-family:"Microsoft YaHei","DengXian","Noto Sans CJK SC",sans-serif;-webkit-font-smoothing:antialiased}
    main{width:WIDTHpx;overflow:hidden;background:#000;padding:58px 0 110px}
    section{position:relative;isolation:isolate;padding:0 54px}.content{position:relative;z-index:1}.background{position:absolute;left:0;width:100%;z-index:0;pointer-events:none;overflow:hidden}.background img{width:100%;height:100%;display:block;object-fit:cover;mask-image:linear-gradient(to bottom,transparent,#000 22%,#000 76%,transparent)}
    .block{margin:35px 0 0;padding:0;text-wrap:pretty}.block:first-child{margin-top:0}
    .logo img{width:226px;height:auto;display:block}.latin{font:400 17px/1.8 Orbitron,sans-serif;letter-spacing:1.5px;color:#bcbcbc}.logo+.latin{margin-top:56px}
    .label{font-size:25px;line-height:1.8;color:#bdbdbd;margin-top:12px}
    .title{font-family:"DengXian","Microsoft YaHei",sans-serif;font-size:66px;font-weight:700;line-height:1.5;letter-spacing:0}
    .heading{font-family:"DengXian","Microsoft YaHei",sans-serif;font-size:43px;font-weight:700;line-height:1.6;letter-spacing:0;margin-bottom:40px}
    .body,.intro{font-size:29px;line-height:1.95;font-weight:400;color:#ddd}.intro{font-size:30px;line-height:1.85;color:#eee}.note{font-size:27px;line-height:1.95;color:#c8c8c8}.caption{font-size:22px;line-height:1.8;color:#999;margin-top:20px}
    .plate{margin:48px 0 0}.coda{font-size:36px;line-height:1.7}.pull{font-size:38px;line-height:1.65}
    .picture img{display:block;width:100%;height:auto}.picture{position:relative}.accent{color:ACCENT}.tail{white-space:nowrap}
    .wx{display:flex;align-items:flex-start;gap:20px;padding:0 9px;position:relative;isolation:isolate}
    .wx img{flex:none;width:54px;height:54px;object-fit:cover;border-radius:7px}
    .wx.right{flex-direction:row-reverse}
    .wx-msg{position:relative;padding:17px 21px;background:#2f2f30;color:#eee;border-radius:10px;white-space:pre-wrap;overflow-wrap:anywhere;font-size:27px;line-height:1.52;min-width:0}
    .wx-label{color:#91acca;margin-bottom:10px}
    .wx.right .wx-msg{background:#35d28d;color:#101613}
    .wx.right .wx-label{color:#124934}
    .wx-msg:before{content:"";position:absolute;top:21px;left:-7px;width:14px;height:14px;background:inherit;transform:rotate(45deg)}
    .wx.right .wx-msg:before{left:auto;right:-7px}
    .wx-glow:before{content:"";position:absolute;inset:-32px -20px;z-index:-1;background:radial-gradient(ellipse at 40% 50%,ACCENT 0%,transparent 68%);opacity:.20;mask-image:linear-gradient(transparent,#000 22%,#000 78%,transparent)}
    .signature{margin-top:62px}.slogan{color:#fff;font-size:39px;font-weight:700;line-height:1.6;margin:0}.english-signature{display:block;width:628px;max-width:100%;height:auto;margin-top:22px}.credits{font-size:23px;line-height:1.95;color:#aaa;margin:58px 0 0}
    """.replace("FONT", uri_bytes(font, "font/ttf"))
        .replace("WIDTH", str(width))
        .replace("ACCENT", accent)
    )
    if theme:
        css += stylesheet(
            theme,
            lambda src: image_uri({"src": src}, base),
            default_art=not cover_image
            and not manifest["sections"][0].get("background"),
        )
        css += (SKILL / "scripts/reading.css").read_text(encoding="utf-8")
        if any(s.get("background") for s in manifest["sections"]):
            css += "section:has(.background) .cover,section:has(.background) .art{background:none}"
    license = (SKILL / "assets/fonts/OFL.txt").read_text(encoding="utf-8")
    return (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width='
        + str(width)
        + '"><title>'
        + html.escape(manifest.get("title", "零一玩家公众号长图"))
        + "</title><style>"
        + css
        + '</style><main class="'
        + (theme or "classic")
        + '">'
        + "".join(sections)
        + "</main></html>\n<!-- Embedded Orbitron license:\n"
        + license
        + "\n-->"
    )


def browser_path(playwright, supplied):
    if supplied:
        if not Path(supplied).is_file():
            raise FileNotFoundError(supplied)
        return supplied
    candidates = [
        Path(playwright.chromium.executable_path),
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ]
    for root in [os.getenv("LOCALAPPDATA", ""), str(Path.home() / ".cache")]:
        if root:
            folder = Path(root) / "ms-playwright"
            candidates.extend(
                sorted(folder.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
            )
            candidates.extend(
                sorted(folder.glob("chromium-*/chrome-linux/chrome"), reverse=True)
            )
    for root in [os.getenv("PROGRAMFILES", ""), os.getenv("PROGRAMFILES(X86)", "")]:
        if root:
            candidates.extend(
                [
                    Path(root) / "Microsoft/Edge/Application/msedge.exe",
                    Path(root) / "Google/Chrome/Application/chrome.exe",
                ]
            )
    candidates.extend(
        Path(p)
        for p in [
            shutil.which("chromium"),
            shutil.which("chromium-browser"),
            shutil.which("google-chrome"),
        ]
        if p
    )
    for path in candidates:
        if path.is_file():
            return str(path)
    raise RuntimeError(
        "No installed Chromium/Edge found; pass --browser. Nothing was installed automatically."
    )


def screenshot(page, path, width, height, scale, work):
    # For long pages stitch literal browser-rendered tiles, never rescale text.
    if height * scale <= 10000:
        page.screenshot(
            path=str(path),
            full_page=True,
            clip={"x": 0, "y": 0, "width": width, "height": height},
            animations="disabled",
            timeout=90000,
        )
        return 1
    canvas = Image.new("RGB", (round(width * scale), round(height * scale)), "black")
    count = 0
    for top in range(0, height, 3500):
        h = min(3500, height - top)
        tile = work / f"{path.stem}-tile-{count:02}.png"
        page.screenshot(
            path=str(tile),
            full_page=True,
            clip={"x": 0, "y": top, "width": width, "height": h},
            animations="disabled",
            timeout=90000,
        )
        im = Image.open(tile).convert("RGB")
        if im.size != (round(width * scale), round(h * scale)):
            raise RuntimeError("Browser tile has unexpected geometry")
        canvas.paste(im, (0, round(top * scale)))
        count += 1
    canvas.save(path)
    return count


def slices(im, geometry, scale, limit, out, prefix, cover_height):
    # Choose whitespace between whole blocks. Keep headings with their text,
    # and keep artwork with the title even if that exceeds the requested limit.
    safe = set()
    for prev, block in pairwise(geometry):
        edge = prev["y"] + prev["h"]
        if edge > block["y"] or block["y"] < cover_height or "heading" in prev["type"]:
            continue
        if (
            "caption" in block["type"]
            or "coda" in block["type"]
            or ("plate" in block["type"] and "pull" in prev["type"])
        ):
            continue
        safe.add(round((max(edge, cover_height) + block["y"]) * scale / 2))
    cuts = [0]
    while im.height - cuts[-1] > limit:
        options = [y for y in safe if cuts[-1] < y < im.height]
        if not options:
            break
        before = [y for y in options if y <= cuts[-1] + limit]
        cuts.append(max(before) if before else min(options))
    files = []
    for i, (start, stop) in enumerate(zip(cuts, cuts[1:] + [im.height]), 1):
        file = out / f"{prefix}-part-{i:02}.png"
        im.crop((0, start, im.width, stop)).save(file)
        files.append(file.name)
    return files


def render(page, m, base, variant, args, out, work):
    width, scale = int(m.get("width", 750)), float(m.get("scale", 2))
    name, accent, theme = variant["name"], variant["accent"], variant.get("theme")
    prefix = args.prefix + "-" + name
    html_path = out / (prefix + ".html")

    def load_page(overrides=None):
        html_path.write_text(
            document(m, base, accent, theme, overrides), encoding="utf-8"
        )
        page.goto(html_path.as_uri())
        page.evaluate("document.fonts.ready")
        page.locator("img").evaluate_all("(els)=>Promise.all(els.map(e=>e.decode()))")

    load_page()
    # A custom section background can reverse the local contrast. Sample only
    # the ink area before printing, and keep the standalone HTML in sync.
    changes = {}
    for index, section in enumerate(m["sections"]):
        if not section.get("background"):
            continue
        logo = (
            page.locator("main > section")
            .nth(index)
            .locator('.logo:not([data-ink="custom"])')
            .first
        )
        if not logo.count():
            continue
        sample = logo.locator("img").screenshot(style=".logo img{opacity:0!important}")
        with Image.open(io.BytesIO(sample)) as patch:
            ink = (
                "black"
                if ImageStat.Stat(patch.convert("L")).median[0] >= 128
                else "white"
            )
        if ink != logo.get_attribute("data-ink"):
            changes[index] = ink
    if changes:
        load_page(changes)
    fitted = 0
    if theme:
        glossary = [
            "零一玩家",
            "零一玩家 Shadow",
            "地球 Online",
            "微信公众平台",
            "公众号",
            "人工智能",
            "活动室",
            "图书馆",
        ]
        fitted = page.evaluate(
            (SKILL / "scripts/typeset.js").read_text(encoding="utf-8"),
            glossary + m.get("keep_phrases", []),
        )
        if fitted:
            # Bake the balanced lines into the standalone document without active JS.
            html_path.write_text(page.content(), encoding="utf-8")
    overflow = page.locator(".block").evaluate_all("""els=>els.filter(e=>{
        let r=e.getBoundingClientRect();
        return e.scrollWidth>e.clientWidth+1 || e.scrollHeight>e.clientHeight+2 || r.left<-.5 || r.right>innerWidth+.5
    }).map(e=>e.className)""")
    weights = page.locator("h1,h2").evaluate_all(
        "(els)=>els.map(e=>({tag:e.tagName,weight:getComputedStyle(e).fontWeight,size:getComputedStyle(e).fontSize}))"
    )
    color = (
        page.locator(".slogan").evaluate("(e)=>getComputedStyle(e).color")
        if page.locator(".slogan").count()
        else None
    )
    credits = (
        page.locator(".credits").inner_text().splitlines()
        if page.locator(".credits").count()
        else []
    )
    if overflow:
        raise RuntimeError(f"{name} overflow: {overflow}")
    if not weights or any(int(x["weight"]) < 700 for x in weights):
        raise RuntimeError("Missing or unbold heading")
    light_body = theme in {"folio", "cobalt", "grove", "arch"}
    expected_color = "rgb(0, 0, 0)" if light_body else "rgb(255, 255, 255)"
    if color and color != expected_color:
        raise RuntimeError("Incorrect signature color")
    if credits and credits != [
        "内容：" + m["credits"]["content"],
        "审核：" + m["credits"]["review"],
    ]:
        raise RuntimeError("Incorrect credits")
    # Compare literal DOM strings in source order, ignoring CSS line wraps and
    # decorative counters. Explicit breaks, captions and alt text are retained.
    text = page.locator(".block").evaluate_all("""els=>els.map(e=>{
      let copy=e.cloneNode(true);
      copy.querySelectorAll('br').forEach(b=>b.replaceWith('\\n'));
      return [e.className,copy.textContent,...Array.from(copy.querySelectorAll('img'),i=>i.alt)];
    })""")
    # Find very short last lines in prose without exposing the text in the report.
    short_lines = page.locator(".block").evaluate_all(r"""els=>els.flatMap((el,index)=>{
      if(!el.matches(".body,.intro,.note,.pull,.coda,.title,.heading") || el.querySelector("br"))return [];
      if(getComputedStyle(el).writingMode.startsWith("vertical"))return [];
      const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
      const range=document.createRange(), rows=[];
      let node;
      while((node=walker.nextNode())){
        let start=0;
        for(const ch of node.data){
          range.setStart(node,start);
          start+=ch.length;
          range.setEnd(node,start);
          if(/\s/u.test(ch))continue;
          const rect=range.getBoundingClientRect();
          if(!rect.width)continue;
          if(!rows.length || Math.abs(rows.at(-1).top-rect.top)>rect.height/2)
            rows.push({top:rect.top,count:0});
          if(!/\p{P}/u.test(ch))rows.at(-1).count++;
        }
      }
      return rows.length>1 && rows.at(-1).count<3 ? [index+1] : [];
    })""")
    geometry = page.locator(".block").evaluate_all("""els=>els.map(e=>{
        const r=e.getBoundingClientRect();return {type:e.className,x:r.x,y:r.y,w:r.width,h:r.height}
    })""")
    # Skip cover decorations. Other blocks have the same order across themes.
    reading_points = [
        round(max(0, g["y"] - 30) / width, 6)
        for g in geometry
        if g["type"].split()[1] not in ("title", "label", "latin", "logo")
    ]
    height = page.evaluate("document.documentElement.scrollHeight")
    png = out / (prefix + ".png")
    tiles = screenshot(page, png, width, height, scale, work)
    cover_height = (
        page.locator(".cover").evaluate("e=>e.getBoundingClientRect().bottom")
        if page.locator(".cover").count()
        else 0
    )
    cover = None
    with Image.open(png) as im:
        if im.size != (round(width * scale), round(height * scale)):
            raise RuntimeError(
                f"Unexpected output size {im.size}, expected {width * scale} × {height * scale}"
            )
        if cover_height:
            cover = prefix + "-cover.png"
            im.crop((0, 0, im.width, round(cover_height * scale))).save(out / cover)
        files = slices(
            im, geometry, scale, args.slice_height, out, prefix, cover_height
        )
        pixels = list(im.size)
    blocks = [b for s in m["sections"] for b in s["blocks"]]
    return {
        "variant": name,
        "logo_inks": page.locator(".logo").evaluate_all(
            "els=>els.map(e=>e.dataset.ink)"
        ),
        "accent": accent,
        "image": png.name,
        "html": html_path.name,
        "cover": cover,
        "cover_composition": page.locator(".cover").get_attribute("class")
        if cover
        else None,
        "pixels": pixels,
        "tiles": tiles,
        "overflow": overflow,
        "short_last_line_blocks": short_lines,
        "typeset_blocks": fitted,
        "headings": weights,
        "signature_color": color,
        "credits": credits,
        "text_sha256": sha(json.dumps(text)),
        "layout_sha256": sha(json.dumps(geometry, sort_keys=True)),
        "layout": geometry,
        "reading_points": reading_points,
        "slices": files,
        "background_sections": sum(bool(s.get("background")) for s in m["sections"]),
        "protected_chat_images": sum(bool(b.get("transparent_black")) for b in blocks),
        "image_scales": page.locator(
            "figure.picture img,figure.front img"
        ).evaluate_all(
            "(els,s)=>els.map(e=>({source_width:e.naturalWidth,output_width:Math.round(e.width*s),upscale:+(e.width*s/e.naturalWidth).toFixed(2)}))",
            scale,
        ),
        "page_color_count": sum("page_color" in b for b in blocks),
    }


def validate(m, names, args):
    width, scale = int(m.get("width", 750)), float(m.get("scale", 2))
    if width < 320 or not math.isfinite(scale) or scale <= 0 or args.slice_height < 1:
        raise ValueError("Invalid dimensions")
    if not re.fullmatch(r"[\w-]+", args.prefix):
        raise ValueError("Use only letters, numbers, underscores or hyphens for prefix")
    blocks = [b for s in m["sections"] for b in s["blocks"]]
    endings = [i for i, b in enumerate(blocks) if b["type"] in ("signature", "signoff")]
    if endings and endings != [len(blocks) - 1]:
        raise ValueError("Only one signature/signoff may appear, at the end")
    if names is None:
        if not endings or blocks[-1]["type"] != "signature":
            raise ValueError(
                "Legacy variants need a closing signature with confirmed credits"
            )
        variants = [{"name": v["name"], "accent": v["accent"]} for v in m["variants"]]
    else:
        variants = [
            {"name": name, "accent": THEMES[name][2], "theme": name} for name in names
        ]
    if not variants or len({v["name"] for v in variants}) != len(variants):
        raise ValueError("Expected unique variants")
    for v in variants:
        if not re.fullmatch(r"[\w-]+", v["name"]) or not re.fullmatch(
            r"#[0-9A-Fa-f]{3}(?:[0-9A-Fa-f]{3})?", v["accent"]
        ):
            raise ValueError("Use a safe variant name and hex color")
    return variants


def main():
    parser = argparse.ArgumentParser(description="零一公众号排版")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path)
    source.add_argument("--article", type=Path)
    source.add_argument("--list-themes", action="store_true")
    parser.add_argument("--themes", help="Comma-separated IDs or all")
    parser.add_argument(
        "--genre", choices=["review", "recruit", "launch", "essay", "gallery", "tech"]
    )
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--prefix", default="longimage")
    parser.add_argument("--browser")
    parser.add_argument("--work")
    parser.add_argument(
        "--portable",
        action="store_true",
        help="Include a standalone gallery with smaller embedded proofs.",
    )
    parser.add_argument("--slice-height", type=int, default=5500)
    parser.add_argument(
        "--check-text",
        action="store_true",
        help="Review only. No browser or image output.",
    )
    args = parser.parse_args()
    if args.list_themes:
        for key, (name, note, _) in THEMES.items():
            print(f"{key:10} {name}  {note}")
        return
    path = (args.manifest or args.article).resolve()
    raw = path.read_text(encoding="utf-8-sig")
    m = read_article(raw) if args.article else json.loads(raw)
    findings = review(m)
    if args.check_text:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
        return
    if args.genre:
        m["genre"] = args.genre
    names = choose(m, args.themes)
    phrases = m.get("keep_phrases", [])
    if not isinstance(phrases, list) or any(not isinstance(t, str) for t in phrases):
        parser.error("keep_phrases must be a list of strings")
    variants = validate(m, names, args)
    width, scale = int(m.get("width", 750)), float(m.get("scale", 2))
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.work:
        Path(args.work).mkdir(parents=True, exist_ok=True)
    reports = []
    with tempfile.TemporaryDirectory(dir=args.work) as work, sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=browser_path(
                p, args.browser or os.getenv("LONGIMAGE_BROWSER")
            ),
        )
        for variant in variants:
            page = browser.new_page(
                viewport={"width": width, "height": 1000},
                device_scale_factor=scale,
                java_script_enabled=False,
            )
            reports.append(render(page, m, path.parent, variant, args, out, Path(work)))
            page.close()
        browser.close()
    same_content = len({r["text_sha256"] for r in reports}) == 1
    same_layout = len({(r["layout_sha256"], tuple(r["pixels"])) for r in reports}) == 1
    if not same_content or (names is None and not same_layout):
        raise RuntimeError("Comparison lost content or changed fixed-color layout")
    report = {
        "manifest_sha256": sha(raw),
        "skill": "01-wechat-layout",
        "mode": "themes" if names else "variants",
        "checks": reports,
        "editorial_review": findings,
        "content_identical": same_content,
        "layout_identical": same_layout,
        "comparison_identical": same_content and same_layout,
    }
    (out / (args.prefix + "-render-report.json")).write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    selector = out / (args.prefix + "-gallery.html")
    title = m.get("title", "零一公众号排版")
    blocks = [
        b
        for s in m["sections"]
        for b in s["blocks"]
        if b["type"] not in ("title", "latin", "label", "logo")
    ]
    selector.write_text(gallery(reports, title, findings, blocks), encoding="utf-8")
    portable = None
    if args.portable:
        portable = out / (args.prefix + "-preview.html")
        portable.write_text(
            gallery(reports, title, [], blocks, proof_dir=out), encoding="utf-8"
        )
    print(
        json.dumps(
            {
                "passed": True,
                "gallery": str(selector),
                "portable": str(portable) if portable else None,
                "review": len(findings),
                "variants": [(r["variant"], r["pixels"]) for r in reports],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
