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
  const points = milestones[previews.indexOf(el)];
  const at = Math.max(0, points.findLastIndex(v => v <= y));
  const next = points[at + 1] ?? el.scrollHeight / el.clientWidth;
  return {at, fraction:(y - points[at]) / Math.max(.00001, next - points[at])};
}
function move(el, where) {
  if (!el.clientWidth) return;
  if (where.end) {el.scrollTop = el.scrollHeight; return;}
  const points = milestones[previews.indexOf(el)];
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
picks.onclick = () => {filtered = !filtered; update();};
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
update();
