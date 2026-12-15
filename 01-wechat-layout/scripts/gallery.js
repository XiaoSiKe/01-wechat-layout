const reader = document.querySelector('dialog');
const paper = document.querySelector('#paper');
const enlarged = document.querySelector('#enlarged');
let currentIndex = 0;
const panels = [...document.querySelectorAll('article')];
const previews = panels.map(p => p.querySelector('.preview'));
const picks = document.querySelector('#shortlist');
const sync = document.querySelector('#sync');
const jump = document.querySelector('#jump');
const milestones = previews.map(el => [0, ...JSON.parse(el.dataset.y)]);
let filtered = false, linked = false, source = null;

// Store a block number and a fraction within that block, independent of column
// width, cover height, and the number of lines that the same paragraph occupies.
function position(el) {
  if (!el || !el.clientWidth) return {at:0, fraction:0};
  if (el.scrollTop + el.clientHeight >= el.scrollHeight - 1) return {end:true};
  const y = el.scrollTop / el.clientWidth;
  const points = milestones[el === paper ? currentIndex : previews.indexOf(el)];
  const at = Math.max(0, points.findLastIndex(v => v <= y));
  const next = points[at + 1] ?? el.scrollHeight / el.clientWidth;
  return {at, fraction:(y - points[at]) / Math.max(.00001, next - points[at])};
}
function move(el, where) {
  if (!el.clientWidth) return;
  if (where.end) {el.scrollTop = el.scrollHeight; return;}
  const points = milestones[el === paper ? currentIndex : previews.indexOf(el)];
  const {at, fraction} = where;
  const start = points[at] ?? 0;
  const next = points[at + 1] ?? el.scrollHeight / el.clientWidth;
  el.scrollTop = (start + fraction * (next - start)) * el.clientWidth;
}
function update() {
  const locations = previews.map(position);
  const n = panels.filter(p => p.querySelector('input').checked).length;
  if (!n) filtered = false;
  const shared = position(source?.clientWidth ? source : previews.find(el=>el.clientWidth));
  source = null;
  panels.forEach(p => p.hidden = filtered && !p.querySelector('input').checked);
  picks.disabled = !n;
  picks.textContent = filtered ? '显示全部' : '只看勾选 ('+n+')';
  previews.forEach((el,i) => move(el, linked ? shared : locations[i]));
}
panels.forEach(p => p.querySelector('input').addEventListener('change',update));
picks.onclick = () => {view(false); filtered = !filtered; update();};
sync.onclick = () => {
  linked = !linked;
  sync.textContent = linked ? '取消同步' : '同步滚动';
  sync.setAttribute('aria-pressed', String(linked));
  if (linked) update();
};
jump.onchange = () => {
  source = null;
  const point = jump.value === 'end' ? {end:true} : {at:Number(jump.value)+1, fraction:0};
  previews.forEach(el => move(el,point));
};
for (const el of previews) {
  for (const ev of ['pointerdown','touchstart','wheel','focus','keydown'])
    el.addEventListener(ev, () => source=el);
  el.addEventListener('scroll', () => {
    if (source !== el) return;
    const current = position(el);
    jump.value = current.end ? 'end' : [...jump.options].filter(o => Number(o.value) < current.at).at(-1)?.value ?? '-1';
    if (linked) {
      for (const peer of previews) if (peer !== el) move(peer,current);
    }
  });
}

const toggle = document.querySelector('#mode');
const hint = document.querySelector('#hint');
function view(wall) {
  document.body.className = wall ? "wall" : "columns";
  if (toggle) toggle.textContent = wall ? "正文对读" : "封面总览";
  hint.textContent = wall ? "点封面读全文，勾选后可并排比较。" : "用「翻到」对照同一段，点「单独读」切换版式。";
}
view(document.body.classList.contains("wall"));
update();
if (toggle) toggle.onclick = () => {
  const wall = !document.body.classList.contains("wall");
  view(wall);
  if (wall && filtered) {filtered = false; update();}
};
function readOne(i,where) {
  const item=panels[i], el=previews[i];
  currentIndex = i;
  const title=item.querySelector("h2").textContent;
  document.querySelector('#readerTitle').textContent = item.querySelector('.number').textContent+'　'+title;
  document.querySelector('#save').href = el.querySelector("img").src;
  enlarged.alt = title;
  enlarged.src = el.querySelector("img").src;
  enlarged.style.aspectRatio = el.querySelector("img").getAttribute("width")+"/"+el.querySelector("img").getAttribute("height");
  if(!reader.open) reader.showModal();
  move(paper,where);
}
function turn(step) {
  let target = currentIndex;
  do { target = (target + step + panels.length) % panels.length; } while(panels[target].hidden);
  readOne(target,position(paper));
}
panels.forEach((panel,i) => {
  panel.querySelector('.poster')?.addEventListener('click',()=>readOne(i,{at:0,fraction:0}));
  panel.querySelector('.read').onclick=()=>readOne(i,position(previews[i]));
});
document.querySelector('#next').onclick=()=>turn(1);
document.querySelector('#prev').onclick=()=>turn(-1);
document.querySelector('#close').onclick=()=>reader.close();
reader.addEventListener("keydown",e=>{
  if (e.key==='ArrowLeft'||e.key==='ArrowRight') {
    e.preventDefault();
    turn(e.key==='ArrowLeft' ? -1 : 1);
  }
});
reader.addEventListener("click",e=>{
  const rect=reader.getBoundingClientRect();
  if (e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom) reader.close();
});
