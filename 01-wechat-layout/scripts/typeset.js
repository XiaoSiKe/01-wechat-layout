// The browser measures glyphs using the actual fonts selected by the host.
// Only plain prose is reflowed. Explicit breaks, emphasis and keep-runs win.
(phrases) => {
  if (!Intl.Segmenter) return 0;
  const words = new Intl.Segmenter("zh-Hans", {granularity:"word"});
  const cannotStart = /^[，。？！：；、,.:;?!）】》〉」』”’…—％%\s]/u;
  const cannotEnd = /[（「『【《〈“‘]$/u;
  const weakStart = /^[的了着过呢吗吧啊呀也而或与及]/u;
  const pause = /[，。！？：；、,.:;?!）」』”》]$/u;
  let count = 0;
  for (const el of document.querySelectorAll(".title,.heading,.intro,.body,.pull,.coda")) {
    const text = el.textContent;
    if (!text || text.length > 180 || !/\p{Script=Han}/u.test(text)
        || el.querySelector("br,.accent,[data-keep]") || /https?:|www\./i.test(text)) continue;
    const style = getComputedStyle(el);
    if (style.writingMode !== "horizontal-tb") continue;
    const limit = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    if (limit < 1) continue;
    const prose = el.matches(".body");
    const ruler = document.createElement("span");
    ruler.style.cssText = "position:fixed;left:0;top:0;visibility:hidden;white-space:pre;width:max-content;text-indent:0";
    ruler.textContent = text;
    el.append(ruler);
    const range = document.createRange();
    // Keep brand names and the writer's glossary together if they fit the column.
    const joined = new Set();
    for (const term of phrases) {
      if (!term) continue;
      for (let i=text.indexOf(term); i!==-1; i=text.indexOf(term,i+1)) {
        range.setStart(ruler.firstChild,i);
        range.setEnd(ruler.firstChild,i+term.length);
        if (range.getBoundingClientRect().width <= limit)
          for(let j=i+1;j<i+term.length;j++) joined.add(j);
      }
    }
    const offsets = [0], widths = [0];
    for (const {index,segment} of words.segment(text)) {
      const end = index + segment.length;
      if (joined.has(end)) continue;
      if (end !== text.length && (cannotStart.test(text.slice(end)) ||
          cannotEnd.test(text.slice(0,end)) ||
          /[0-9]$/.test(segment) && /^[年月日时分秒个万亿]/.test(text.slice(end)))) continue;
      range.setStart(ruler.firstChild,0);
      range.setEnd(ruler.firstChild,end);
      offsets.push(end);
      widths.push(range.getBoundingClientRect().width);
    }
    ruler.remove();
    const last = offsets.length - 1;
    if (widths[last] <= limit || last < 2) continue;

    // Pick complete words at a natural pause. Display lines should be balanced;
    // body lines should be close to full measure except at the end.
    const costs = new Array(last+1).fill(Infinity), previous = [];
    costs[0] = 0;
    for (let right=1; right<=last; right++) {
      for (let left=right-1; left>=0; left--) {
        const used = widths[right] - widths[left];
        if (used > limit + .1) break;
        if (!Number.isFinite(costs[left])) continue;
        const piece = text.slice(offsets[left],offsets[right]);
        const space = 1-used/limit;
        const weight = prose ? (right===last ? 2 : 98) : 32;
        let cost = costs[left] + 30 + weight*space*space;
        if (right!==last && pause.test(piece.trimEnd())) cost-=prose ? 1.7 : 5.2;
        if (left && weakStart.test(piece)) cost+=4;
        if (right!==last && /[第那这把给还正]/u.test(piece.slice(-1))) cost+=2;
        if (right!==last && /^.([。，？！])/u.test(text.slice(offsets[right]))) cost+=4;
        if (right===last && piece.replace(/[\p{P}\s]/gu,"").length<3) cost+=35;
        if (cost<costs[right]) {costs[right]=cost; previous[right]=left;}
      }
    }
    if (!Number.isFinite(costs[last])) continue;
    const lines=[];
    for(let i=last;i>0;i=previous[i]) {
      const line=document.createElement("span");
      line.className="typeset-line";
      line.textContent=text.slice(offsets[previous[i]],offsets[i]);
      lines.unshift(line);
    }
    const oldNodes = [...el.childNodes];
    el.replaceChildren(...lines);
    if (el.textContent !== text || lines.some(line =>
        line.scrollWidth > line.clientWidth+1 || line.offsetHeight > parseFloat(style.lineHeight)+2)) {
      el.replaceChildren(...oldNodes);
    } else count++;
  }
  return count;
}
