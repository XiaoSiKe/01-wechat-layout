"""Build an offline selector with proportional scroll between shared reading points."""

import json
from html import escape
from pathlib import Path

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


def gallery(rows, title, findings, blocks):
    cards = []
    for index, row in enumerate(rows, 1):
        name, note, *_ = THEMES.get(row["variant"], (row["variant"], row["accent"]))
        png, web = escape(row["image"]), escape(row["html"])
        cover = (
            f'<a href="{escape(row["cover"])}" download>封面</a>'
            if row.get("cover")
            else ""
        )
        points = json.dumps(row["reading_points"], separators=(",", ":"))
        cards.append(f'''<article>
          <header><span class="number">{index:02d}</span><h2>{escape(name)}</h2>
          <label><input type="checkbox" aria-label="对比{escape(name)}"><span>对比</span></label></header>
          <p>{escape(note)}</p>
          <div class="preview" tabindex="0" data-y="{points}" aria-label="阅读{escape(name)}">
          <img src="{png}" alt="{escape(name)}版长图" loading="lazy" width="{row["pixels"][0]}" height="{row["pixels"][1]}"></div>
          <footer><code>{escape(row["variant"])}</code>
          <a href="{png}" target="_blank">原图 ↗</a>{cover}<a href="{web}" target="_blank">HTML</a>
          <a href="{png}" download>下载长图 ↓</a></footer></article>''')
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
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · 零一公众号排版</title><style>{css}</style>
<div class="mast"><b>01PLAYER</b>　 /　 零一公众号排版 <small>版式选样　 {len(rows):02d} 款</small></div>
<h1>{escape(title)}</h1>
<p>勾选喜欢的版式，点「只看勾选」并排读。用「翻到」对照同一段。</p>
{summary}
<nav>
<label>翻到 <select id="jump">{navigation(blocks)}</select></label>
<button id="sync" aria-pressed="false">同步滚动</button>
<button id="shortlist" disabled>只看勾选</button>
</nav>
<main>{"".join(cards)}</main><script>{js}</script></html>"""
