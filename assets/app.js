// Renders one conference: contents column, filters, talks, reading list.
// The page shell sets window.CONF (this conference) before loading this file.
{
const C = window.CONF;
const KEY = C.slug + '-ticked';
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const store = {
  get(k){ try { return localStorage.getItem(k); } catch(e){ return null; } },
  set(k, v){ try { localStorage.setItem(k, v); } catch(e){} },
};
let ticked = new Set();
try { ticked = new Set(JSON.parse(store.get(KEY) || (C.legacy_key && store.get(C.legacy_key)) || '[]')); } catch(e){}
const save = () => store.set(KEY, JSON.stringify([...ticked]));
let P = [], rows = [], xrefs = [], kwBoxes = [], only = false;

const bySession = (a, b) => a.sstart.localeCompare(b.sstart) || a.session.localeCompare(b.session);

function build(){
  const days = new Map();
  for (const p of P){
    if (!days.has(p.date)) days.set(p.date, {day: p.day, ses: new Map()});
    const d = days.get(p.date);
    if (!d.ses.has(p.sid)) d.ses.set(p.sid, {m: p, items: []});
    d.ses.get(p.sid).items.push({k: 'p', start: p.start, p});
  }
  for (const p of P) for (const a of p.also) for (const d of days.values())
    if (d.ses.has(a.sid)) d.ses.get(a.sid).items.push({k: 'x', start: a.start, p, a});
  const order = [...days.keys()].sort();
  const sessionsOf = d => [...d.ses].sort((a, b) => bySession(a[1].m, b[1].m));

  $('toc').innerHTML = order.map(k => {
    const d = days.get(k);
    return `<h3><a href="#d${esc(k)}" style="display:inline;padding:0;margin:0">${esc(d.day)}</a></h3>` +
      sessionsOf(d).map(([sid, s]) => `<a href="#${esc(sid)}" data-sid="${esc(sid)}"><span>${esc(s.m.stime.split('–')[0])}</span>${esc(s.m.session)}</a>`).join('');
  }).join('');

  $('list').innerHTML = order.map(k => {
    const d = days.get(k);
    return `<section class="dg"><h2 class="day" id="d${esc(k)}">${esc(d.day)}</h2>` + sessionsOf(d).map(([sid, s]) => {
      const m = s.m;
      const meta = [m.stime, m.room, m.chairs.length ? 'Chair: ' + m.chairs.join(', ') : '', m.kw.join(' · ')].filter(Boolean).map(esc).join(' · ');
      const items = s.items.sort((a, b) => a.start.localeCompare(b.start)).map(i => i.k === 'x'
        ? `<div class="x" data-kw="${esc(m.kw.join('|'))}"><span>${esc(i.a.time)}</span><span><a href="#${esc(i.p.id)}">${esc(i.p.title)}</a>, listed under ${esc(i.p.session)}</span></div>`
        : paper(i.p)).join('');
      return `<section class="ses" id="${esc(sid)}"><div class="sh"><div class="st">${esc(m.stime.split('–')[0])}</div><div><div class="sn">${esc(m.session)}</div><div class="sm">${meta}</div></div></div>${items}</section>`;
    }).join('') + '</section>';
  }).join('');
  rows = [...document.querySelectorAll('.p')];
  xrefs = [...document.querySelectorAll('.x')];

  const counts = new Map();
  for (const p of P) for (const k of p.kw) counts.set(k, (counts.get(k) || 0) + 1);
  if (counts.size){
    $('kwbox').classList.remove('hide');
    $('kws').innerHTML = [...counts].sort((a, b) => a[0].localeCompare(b[0]))
      .map(([k, n]) => `<label><input type="checkbox" checked value="${esc(k)}">${esc(k)}<small>${n}</small></label>`).join('');
    kwBoxes = [...$('kws').querySelectorAll('input')];
  }
}

function paper(p){
  const au = p.authors.map(a => a[1] ? `<u>${esc(a[0])}</u>` : esc(a[0])).join(', ');
  const aff = [...new Set(p.authors.flatMap(a => a[2] ? a[2].split('; ') : []))].map(esc).join(' · ');
  const s = [p.title, p.session, ...p.authors.map(a => a[0] + ' ' + a[2])].join(' ').toLowerCase();
  const q = encodeURIComponent(p.title);
  const also = p.also.map(a => `<div class="af">Also listed in <a href="#${esc(a.sid)}">${esc(a.session)}</a>, ${esc(a.time)}</div>`).join('');
  const img = p.image ? `<img class="th" loading="lazy" alt="" src="${esc(p.image)}">` : '';
  const L = [p.project && `<a href="${esc(p.project)}">Project</a>`, p.code && `<a href="${esc(p.code)}">Code</a>`,
             p.video && `<a href="${esc(p.video)}">Video</a>`, p.arxiv && `<a href="https://arxiv.org/abs/${esc(p.arxiv)}">arXiv</a>`].filter(Boolean);
  // No arXiv entry with this exact title was found, so an arXiv search would mostly come back empty.
  const ex = L.length ? L.join('') : `<a href="https://scholar.google.com/scholar?q=${q}">Search Scholar</a>`;
  return `<article class="p" id="${esc(p.id)}" data-id="${esc(p.id)}" data-kw="${esc(p.kw.join('|'))}" data-s="${esc(s)}">` +
    `<label class="pt"><input type="checkbox" aria-label="Tick: ${esc(p.title)}">${esc(p.time)}</label>${img}` +
    `<div><div class="ti"><a href="${esc(p.url)}">${esc(p.title)}</a></div><div class="au">${au}</div>` +
    `${aff ? `<div class="af">${aff}</div>` : ''}${also}<div class="ex${L.length ? ' dir' : ''}">${ex}</div></div></article>`;
}

function apply(){
  const terms = $('q').value.toLowerCase().split(/\s+/).filter(Boolean);
  const on = new Set(kwBoxes.filter(b => b.checked).map(b => b.value));
  const kwOk = el => !kwBoxes.length || !el.dataset.kw || el.dataset.kw.split('|').some(k => on.has(k));
  let n = 0;
  for (const r of rows){
    const t = ticked.has(r.dataset.id);
    const ok = only ? t : (kwOk(r) && terms.every(w => r.dataset.s.includes(w)));
    r.classList.toggle('hide', !ok); r.classList.toggle('picked', t); r.querySelector('input').checked = t;
    if (ok) n++;
  }
  for (const x of xrefs) x.classList.toggle('hide', only || terms.length > 0 || !kwOk(x));
  for (const s of document.querySelectorAll('.ses')){
    const empty = !s.querySelector('.p:not(.hide),.x:not(.hide)');
    s.classList.toggle('hide', empty);
    const a = $('toc').querySelector(`a[data-sid="${CSS.escape(s.id)}"]`);
    if (a) a.classList.toggle('dim', empty);
  }
  for (const d of document.querySelectorAll('.dg')) d.classList.toggle('hide', !d.querySelector('.ses:not(.hide)'));
  $('count').textContent = n === rows.length ? `${n} papers` : `${n} of ${rows.length}`;
  $('empty').classList.toggle('hide', n > 0);
  $('tray').classList.toggle('hide', ticked.size === 0);
  $('nsel').textContent = `${ticked.size} ticked`;
  const cm = document.body.classList.contains('compact');
  for (const [id, v] of [['only', only], ['compact', cm]]){ $(id).classList.toggle('on', v); $(id).setAttribute('aria-pressed', v); }
}

function markdown(){
  let md = `# ${C.name} reading list\n`, day = '';
  for (const p of P.filter(p => ticked.has(p.id)).sort((a, b) => a.start.localeCompare(b.start))){
    if (p.day !== day){ day = p.day; md += `\n## ${day}\n\n`; }
    const names = p.authors.map(a => a[0]);
    const au = names.length > 3 ? names.slice(0, 3).join(', ') + ' et al.' : names.join(', ');
    const links = [p.project && `[project](${p.project})`, p.arxiv && `[arXiv](https://arxiv.org/abs/${p.arxiv})`].filter(Boolean).join(' · ');
    md += `- [${p.title}](${p.url})  \n  ${au} · ${p.session}, ${p.time}${links ? ' · ' + links : ''}\n`;
  }
  return md;
}

function drawer(open){
  $('side').classList.toggle('open', open);
  $('menu').setAttribute('aria-expanded', open);
  if (open) $('side').querySelector('a').focus();
}

function wire(){
  $('list').addEventListener('change', e => {
    const r = e.target.closest('.p'); if (!r) return;
    e.target.checked ? ticked.add(r.dataset.id) : ticked.delete(r.dataset.id); save(); apply();
  });
  $('q').addEventListener('input', apply);
  $('kws').addEventListener('change', apply);
  $('all').addEventListener('click', () => { kwBoxes.forEach(b => b.checked = true); apply(); });
  $('none').addEventListener('click', () => { kwBoxes.forEach(b => b.checked = false); apply(); });
  $('only').addEventListener('click', () => { only = !only; apply(); });
  $('compact').addEventListener('click', () => { store.set(C.slug + '-compact', document.body.classList.toggle('compact') ? '1' : ''); apply(); });
  $('showsel').addEventListener('click', () => { only = true; apply(); $('list').scrollIntoView(); });
  $('clearsel').addEventListener('click', () => { ticked.clear(); save(); only = false; apply(); });
  $('copy').addEventListener('click', () => {
    const md = markdown(), note = $('note');
    const done = () => { note.textContent = `Copied ${ticked.size} papers.`; setTimeout(() => note.textContent = '', 2000); };
    const fail = () => { note.textContent = 'The browser blocked copying.'; };
    try { navigator.clipboard.writeText(md).then(done, fail); } catch(e){ fail(); }
  });
  $('menu').addEventListener('click', () => drawer(!$('side').classList.contains('open')));
  $('side').addEventListener('click', e => { if (e.target.closest('.toc a') && $('side').classList.contains('open')) drawer(false); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('side').classList.contains('open')){ drawer(false); $('menu').focus(); } });
  document.addEventListener('click', e => { if ($('side').classList.contains('open') && !e.target.closest('#side,#menu')) drawer(false); });

  // mark the session being read in the contents column
  const links = new Map([...$('toc').querySelectorAll('a[data-sid]')].map(a => [a.dataset.sid, a]));
  let cur = null;
  const io = new IntersectionObserver(entries => {
    const vis = entries.filter(e => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
    if (!vis) return;
    const a = links.get(vis.target.id);
    if (!a || a === cur) return;
    cur?.classList.remove('cur'); a.classList.add('cur'); cur = a;
    const side = $('side'), top = a.offsetTop - side.clientHeight / 3;
    if (getComputedStyle(side).position === 'sticky' && !side.matches(':hover')) side.scrollTo({top, behavior: 'instant'});
  }, {rootMargin: '-80px 0px -70% 0px'});
  document.querySelectorAll('.ses').forEach(s => io.observe(s));
}

fetch('papers.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => {
  P = d;
  if (P.some(p => p.image)) document.body.classList.add('img');
  if (store.get(C.slug + '-compact')) document.body.classList.add('compact');
  build(); wire(); apply();
  if (location.hash){ const t = document.getElementById(decodeURIComponent(location.hash.slice(1))); if (t) t.scrollIntoView(); }
}).catch(() => { $('list').innerHTML = '<p id="loaderr">The program data could not be loaded.</p>'; });
}
