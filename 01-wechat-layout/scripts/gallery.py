"""A local chooser. Paths are relative to the exported folder."""

from html import escape

from themes import THEMES


def gallery(rows, title, findings):
    cards = []
    for index, row in enumerate(rows, 1):
        name, note, *_ = THEMES.get(row["variant"], (row["variant"], row["accent"]))
        png, web = escape(row["image"]), escape(row["html"])
        cover = (
            f'<a href="{escape(row["cover"])}" download>封面</a>'
            if row.get("cover")
            else ""
        )
        cards.append(f'''<article>
            <header><label><input type="checkbox"> {index:02d}　{name}</label><code>{row["variant"]}</code></header>
            <p>{note}</p>
            <div class="preview" tabindex="0"><img src="{png}" alt="{name}版长图" loading="lazy" width="1500" style="aspect-ratio:{row["pixels"][0]}/{row["pixels"][1]}"></div>
            <footer><a href="{png}" target="_blank">看原图 ↗</a>{cover}<a href="{web}" target="_blank">HTML</a>
            <a href="{png}" download>下载长图</a></footer></article>''')
    hints = "".join(
        f"<li>{escape(item['section'])} · 第 {item['block']} 块　「{escape(item['match'])}」 {item['prompt']}</li>"
        for item in findings
    )
    summary = (
        f"<details><summary>有 {len(findings)} 处文字值得回看</summary><ul>{hints}</ul></details>"
        if hints
        else ""
    )
    return (
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>零一公众号排版 · 选样</title>
<style>
*{box-sizing:border-box}body{background:#f3f3f1;color:#161616;margin:0 auto;padding:30px 4vw;max-width:1800px;font:15px/1.7 system-ui,sans-serif}
nav,header,footer{display:flex;align-items:center;gap:15px;flex-wrap:wrap;justify-content:space-between}
nav{border-bottom:2px solid;padding-bottom:14px}h1{font-size:clamp(24px,4vw,42px);margin:12px 0;overflow-wrap:anywhere}
button{color:white;background:#111;border:none;padding:12px 17px;font-size:14px;cursor:pointer}button:disabled{opacity:.4}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,335px),1fr));gap:42px 26px;margin:30px auto;align-items:start}
article{min-width:0;width:100%;max-width:600px;margin:auto}article[hidden]{display:none}
article:has(input:checked) .preview{outline:3px solid #2552cf}
.preview{overflow:auto;height:min(68vh,780px);overscroll-behavior:auto;background:#ddd;border:1px solid #ddd}
img{display:block;width:100%}label{font-weight:650;font-size:18px;cursor:pointer}input{width:17px;height:17px;accent-color:#1940c2}
p,code{color:#595959;margin:5px 0 14px}footer{padding:12px 0;font-size:14px}a{color:inherit;text-underline-offset:5px}
summary{cursor:pointer}details{background:white;padding:14px 22px}small{font-weight:bold;letter-spacing:.12em}
</style><nav><small>01PLAYER　 /　 零一公众号排版</small><div><button id="shortlist" disabled>只看勾选</button> <button id="sync" aria-pressed="false">同步滚动</button></div></nav>"""
        + f"""
<h1>{escape(title)}</h1><p>共 {len(rows)} 款。滚动长图看正文，勾选喜欢的版式放在一起比较。点「看原图」检查细节。</p>
{summary}<main>{"".join(cards)}</main>"""
        + """
<script>
const panels=[...document.querySelectorAll('article')], picks=document.querySelector('#shortlist'), sync=document.querySelector('#sync');
let filtered=false,linked=false,source=null;
function update(){
 const k=panels.filter(p=>p.querySelector('input').checked).length;
 if (!k) filtered=false;
 for(const p of panels) p.hidden=filtered&&!p.querySelector('input').checked;
 picks.disabled=!k; picks.textContent=filtered?'显示全部':'只看勾选 ('+k+')';
}
document.addEventListener('change',update);
picks.onclick=()=>{filtered=!filtered;update()};
sync.onclick=()=>{linked=!linked;sync.textContent=linked?'取消同步':'同步滚动';sync.setAttribute('aria-pressed',String(linked))};
const previews=[...document.querySelectorAll('.preview')];
for(const el of previews){
 for(const ev of ['pointerenter','touchstart','focus','wheel']) el.addEventListener(ev,()=>source=el);
 el.addEventListener('scroll',()=>{
  if(!linked||source!==el)return;
  const k=el.scrollTop/Math.max(1,el.scrollHeight-el.clientHeight);
  for(const peer of previews) if(peer!==el) peer.scrollTop=k*(peer.scrollHeight-peer.clientHeight);
 });
}
update();
</script></html>"""
    )
