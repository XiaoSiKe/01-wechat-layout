"""Build an offline selector with proportional scroll between shared reading points."""

import base64
import io
import json
from html import escape
from pathlib import Path

from PIL import Image
from themes import THEMES

HERE = Path(__file__).parent


def navigation(blocks):
    choices = ['<option value="-1">封面</option>']
    chapter = figure = 0
    for index, block in enumerate(blocks):
        kind = block["type"]
        if kind == "heading":
            chapter += 1
            heading = "".join(r["text"] for r in block.get("runs", [block])).replace(
                "\n", ""
            )
            name = f"{chapter:02}　{heading[:24]}"
        elif kind == "plate":
            figure += 1
            name = f"插图　{figure:02}"
        elif kind == "intro":
            name = "导语"
        elif kind == "coda":
            name = "结尾"
        elif index == 0:
            name = "正文"
        else:
            continue
        choices.append(f'<option value="{index}">{escape(name)}</option>')
    choices.append('<option value="end">文末</option>')
    return "".join(choices)


def proof(path, width):
    # Only use finished prints. Raw originals and the editorial report stay local.
    with Image.open(path) as print_image:
        print_image.thumbnail((width, 65500), Image.Resampling.LANCZOS)
        stream = io.BytesIO()
        print_image.convert("RGB").save(
            stream, format="JPEG", quality=88, optimize=True
        )
        return "data:image/jpeg;base64," + base64.b64encode(stream.getvalue()).decode(
            "ascii"
        )


def gallery(rows, title, findings, blocks, proof_dir=None):
    cards = []
    has_covers = all(row.get("cover") for row in rows)
    for index, row in enumerate(rows, 1):
        name, note, *_ = THEMES.get(row["variant"], (row["variant"], row["accent"]))
        png, web = escape(row["image"]), escape(row["html"])
        thumbnail = escape(row.get("cover") or "")
        if proof_dir:
            png = proof(proof_dir / row["image"], 750)
            if thumbnail:
                thumbnail = proof(proof_dir / row["cover"], 480)
            links = '<span class="proof">预览稿</span>'
        else:
            cover = f'<a href="{thumbnail}" download>封面</a>' if thumbnail else ""
            links = (
                f'<a href="{png}" target="_blank">原图 ↗</a>{cover}'
                f'<a href="{web}" target="_blank">HTML</a>'
                f'<a href="{png}" download>下载长图 ↓</a>'
            )
        points = json.dumps(row["reading_points"], separators=(",", ":"))
        poster = (
            f'<button class="poster" aria-label="单独阅读{escape(name)}"><img src="{thumbnail}" alt="{escape(name)}封面"></button>'
            if has_covers
            else ""
        )
        cards.append(f'''<article>
          {poster}
          <header><span class="number">{index:02d}</span><h2>{escape(name)}</h2>
          <label><input type="checkbox" aria-label="对比{escape(name)}"><span>对比</span></label></header>
          <p>{escape(note)}</p>
          <div class="preview" tabindex="0" data-y="{points}" aria-label="阅读{escape(name)}">
          <img src="{png}" alt="{escape(name)}版长图" loading="lazy" width="{row["pixels"][0]}" height="{row["pixels"][1]}"></div>
          <footer><button class="read">单独读</button>
          {links}</footer></article>''')
    hints = "".join(
        f"<li>{escape(item['section'])} · 第 {item['block']} 块　<strong>{escape(item['issue'])}</strong>　「{escape(item['match'])}」 {escape(item['prompt'])}</li>"
        for item in findings
    )
    summary = (
        f"<details><summary>有 {len(findings)} 处文字值得回看</summary><ul>{hints}</ul></details>"
        if hints
        else ""
    )
    css = (HERE / "gallery.css").read_text(encoding="utf-8")
    js = (HERE / "gallery.js").read_text(encoding="utf-8")
    mode = "wall" if has_covers and len(rows) > 3 else "columns"
    toggle = (
        '<button id="mode" aria-label="切换浏览方式">封面总览</button>'
        if has_covers
        else ""
    )
    save_text = "下载预览" if proof_dir else "下载长图"
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · 零一公众号排版</title><style>{css}</style>
<body class="{mode}">
<div class="mast"><strong>01PLAYER</strong><span>零一公众号排版</span><small>版式选样　/　{len(rows):02d}</small></div>
<div class="book"><h1>{escape(title)}</h1>
<p id="hint">勾选版式，可以并排对照同一段。</p></div>
{summary}
<nav>
{toggle}
<label class="locate">翻到 <select id="jump">{navigation(blocks)}</select></label>
<button id="sync" aria-pressed="false">同步滚动</button>
<button id="shortlist" disabled>只看勾选</button>
</nav>
<main>{"".join(cards)}</main>
<dialog aria-labelledby="readerTitle">
<div class="tools"><button id="prev" aria-label="上一款">←</button><strong id="readerTitle"></strong>
<button id="next" aria-label="下一款">→</button><a id="save" download>{save_text}</a>
<button id="close" aria-label="关闭阅读">×</button></div>
<div id="paper" tabindex="0"><img id="enlarged" alt=""></div>
</dialog>
<script>{js}</script></body></html>"""
