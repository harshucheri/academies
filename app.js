/* Academies — every trade flat and on its own. Category, then area, then
   the institution. The dataset is one JSON file: adding or splitting a category
   is a data change, never a code change. */

const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const NUMWORDS = {1:'one',2:'two',3:'three',4:'four',5:'five',6:'six',7:'seven',8:'eight',9:'nine',10:'ten',11:'eleven',12:'twelve',13:'thirteen',14:'fourteen',15:'fifteen',16:'sixteen',17:'seventeen',18:'eighteen',19:'nineteen',20:'twenty'};
const numWord = (n) => NUMWORDS[n] || String(n);
const arrow = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M8 1 3 6l5 5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';

const view = document.getElementById('view');
const qres = document.getElementById('qres');
const qin = document.getElementById('q');
const footCounts = document.getElementById('footcounts');

let DATA = null;
let showAllAreas = false;

/* One row: the name, a Maps button that is a button, and a strip of photographs.
   Everything else lives behind the name, for the reader who wants it. */
/* A row with no Maps link of its own still gets a button: a search on its own
   name, which lands on the place without inventing an address for it. */
function mapsSearch(e) {
  const q = [e.name, e.addr, 'Delhi'].filter(Boolean).join(', ');
  return 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(q);
}

function metroLabel(m) {
  if (!m) return 'Open in Maps';
  if (m.km == null) return m.station;
  const km = m.km < 0.2 ? 'under 0.2 km' : m.km + ' km';
  return `${m.station} \u00b7 ${m.basis === 'area' ? '~' + km : km}`;
}

function worthTag(e) {
  if (!e.worthKind) return '';
  const label = e.worthKind === 'checkable' ? 'Checkable' : (e.worthKind === 'claim' ? 'Claim' : 'Own certificate');
  return `<span class="e-tag ${esc(e.worthKind)}">${label}</span>`;
}

function alsoLine(cats, selfSlug) {
  const others = (cats || []).filter((c) => c.slug !== selfSlug);
  if (!others.length) return '';
  return `<p class="e-also">Also in ${others.map((c) => `<a href="#/c/${esc(c.slug)}">${esc(c.name)}</a>`).join(' and ')}</p>`;
}

function shotsHTML(e) {
  const photos = (e.photos || []).slice(0, 3);
  if (!photos.length) return '';
  const tiles = photos.map((p) => `<img class="shot" src="${esc(p)}" alt="" loading="lazy">`).join('');
  return `<div class="shots">${tiles}</div>`;
}

function detailHTML(e, catSlug) {
  const addrs = (e.addrs && e.addrs.length > 1)
    ? `<ul class="e-addrs">${e.addrs.map((a) => `<li>${esc(a)}</li>`).join('')}</ul>`
    : (e.addr ? `<p class="e-addr">${esc(e.addr)}</p>` : '');
  return `<div class="e-detail" hidden>
    ${addrs}
    ${(e.seats || (e.sub && e.sub.length)) ? `<div class="e-tags">
      ${e.seats ? `<span class="e-tag">${esc(e.seats)}</span>` : ''}
      ${(e.sub || []).map((x) => `<span class="e-tag sub">${esc(x)}</span>`).join('')}
    </div>` : ''}
    ${e.note ? `<p class="e-note">${esc(e.note)}</p>` : ''}
    ${e.addnote ? `<p class="e-worthnote">${esc(e.addnote)}</p>` : ''}
    ${e.phone ? `<a class="e-tel" href="tel:${esc(String(e.phone).replace(/[^0-9+]/g, ''))}">${esc(e.phone)}</a>` : ''}
    ${alsoLine(e.cats, catSlug)}
    ${e.cross ? `<p class="e-cross">${esc(e.cross.text)} <a href="${esc(e.cross.href)}">${esc(e.cross.label)}</a>.</p>` : ''}
  </div>`;
}

function entryHTML(e, catSlug) {
  return `<article class="entry" data-id="${esc(e.id)}">
    <div class="e-head">
      <button class="e-name" aria-expanded="false">${esc(e.name)}<span class="e-more" aria-hidden="true"></span>${e.kind ? `<span class="e-kind ${/^free/i.test(e.kind) ? 'free' : 'paid'}">${esc(e.kind)}</span>` : ''}</button>
      <a class="mapbtn" href="${esc(e.maps || mapsSearch(e))}" target="_blank" rel="noopener noreferrer"><span class="mapbtn-k">Maps</span>${e.metro ? `<span class="mapbtn-m">${esc(metroLabel(e.metro))}</span>` : ''}</a>
    </div>
    ${shotsHTML(e)}
    ${detailHTML(e, catSlug)}
  </article>`;
}

const MARK = `<svg class="mark" viewBox="0 0 24 24" aria-hidden="true" fill="none">
        <circle cx="12" cy="12" r="2.4" fill="currentColor"/>
        <circle cx="12" cy="12" r="6.1" stroke="currentColor" stroke-width="1.5"/>
        <circle cx="12" cy="12" r="9.6" stroke="currentColor" stroke-width="1.5" stroke-dasharray="55.3 5"/>
      </svg>`;


// One glyph per trade: line only, one weight, the page's own ink. They sit in
// the empty top-right corner of each card, level with the number, so the grid
// keeps its exact height and rhythm. Drawn on a 24-unit box like the brand
// mark, at the same stroke weight, and shown at 16px.
const TRADE_ICONS = {
  'makeup-and-beauty': '<rect x="8.5" y="11" width="7" height="9" rx="1.2"/><path d="M8.5 11V7.4L12 4.2l3.5 3.2V11"/>',
  'cabin-crew': '<path d="M21 3 13.5 21l-2.5-7.5L3.5 11 21 3Z"/><path d="M21 3 11 13"/>',
  'hotel-training': '<path d="M4 17.5h16"/><path d="M6 17.5a6 6 0 0 1 12 0"/><path d="M12 8.2V6.6"/><path d="M10.6 6.6h2.8"/>',
  'nursing': '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.2v9.6"/><path d="M7.2 12h9.6"/>',
  'travel-and-tourism': '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17"/><path d="M12 3.5c2.5 2.3 3.8 5.2 3.8 8.5S14.5 18.2 12 20.5c-2.5-2.3-3.8-5.2-3.8-8.5S9.5 5.8 12 3.5Z"/>',
  'bakery-and-culinary': '<path d="M12 3.2c2.6 1.4 4 4 4 6.6 0 2.8-1.8 4.6-4 4.6s-4-1.8-4-4.6c0-2.6 1.4-5.2 4-6.6Z"/><path d="M12 3.2v11.2"/><path d="M12 14.4v3.2"/><path d="M9.4 19.6h5.2"/>',
  'modelling': '<path d="M14.2 4.2a2 2 0 1 0-2.2 2v1.3"/><path d="M12 7.5 4 13.5h16L12 7.5Z"/>',
  'spa-and-wellness': '<path d="M20 4C10.5 4 4 10.5 4 20c9.5 0 16-6.5 16-16Z"/><path d="M4.6 19.4 15 9"/>',
  'acting': '<path d="M5 6.2h14v6a7 7 0 0 1-14 0Z"/><circle cx="9.2" cy="10" r="1"/><circle cx="14.8" cy="10" r="1"/><path d="M9.6 13.8a3.2 3.2 0 0 0 4.8 0"/>',
  'media': '<rect x="3" y="7.2" width="18" height="12.8" rx="2.2"/><path d="M8.4 7.2 9.9 4.6h4.2l1.5 2.6"/><circle cx="12" cy="13.4" r="3.4"/>',
  'tattoo': '<path d="M6.6 20.6h10.8"/><path d="M12 4.4v14"/><path d="M9.6 7.6h4.8"/><path d="M9.6 11h4.8"/><circle cx="12" cy="19.2" r="1.1"/>',
  'medical': '<path d="M7 3.5v5.2a3.6 3.6 0 0 0 7.2 0V3.5"/><path d="M6 3.5h2"/><path d="M13.2 3.5h2"/><path d="M10.6 12.3v3.2a3.9 3.9 0 0 0 7.8 0v-1.4"/><circle cx="18.4" cy="12.4" r="1.7"/>',
  'sales': '<path d="M12.7 3.4h7.9v7.9l-9.3 9.3a1.3 1.3 0 0 1-1.8 0l-6.1-6.1a1.3 1.3 0 0 1 0-1.8Z"/><circle cx="16.6" cy="6.7" r="1.2"/>',
};

function tradeGlyph(slug) {
  const g = TRADE_ICONS[slug];
  if (!g) return '';
  return `<svg class="trade-glyph" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${g}</svg>`;
}

function home() {
  const entries = DATA.categories.reduce((n, c) => n + c.count, 0);
  const areas = new Set();
  const names = new Set();
  DATA.categories.forEach((c) => c.areas.forEach((a) => {
    areas.add(a.name);
    a.institutes.forEach((i) => names.add(i.name));
  }));
  const trades = DATA.categories.length;

  const cards = DATA.categories.map((c, i) => `<a class="trade" href="#/c/${esc(c.slug)}">
      ${tradeGlyph(c.slug)}
      <span class="trade-idx">${String(i + 1).padStart(2, '0')}</span>
      <span class="trade-name">${esc(c.name)}</span>
      <span class="trade-line">${esc(c.line || '')}</span>
      <span class="trade-counts"><b>${c.count}</b> ${c.count === 1 ? 'centre' : 'centres'} &middot; ${c.areas.length} ${c.areas.length === 1 ? 'area' : 'areas'}</span>
    </a>`).join('');

  view.innerHTML = `<div class="wrap fade">
    <section class="masthead">
      <span class="masthead-mark">${MARK}</span>
      <h1 class="masthead-word">BULLSEYE INTERN</h1>
      <p class="masthead-line">Every training academy in Delhi, by trade and by area. The nearest metro station and a map link for each.</p>
    </section>
    <dl class="figures">
      <div class="figure"><dt>Centres</dt><dd>${entries}</dd></div>
      <div class="figure"><dt>Academies</dt><dd>${names.size}</dd></div>
      <div class="figure"><dt>Areas</dt><dd>${areas.size}</dd></div>
      <div class="figure"><dt>Trades</dt><dd>${trades}</dd></div>
    </dl>
    <section class="trades">
      <div class="trades-head">
        <h2>The ${numWord(trades)} trades</h2>
        <span class="micro">Delhi, ${new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}</span>
      </div>
      <nav class="tradegrid" aria-label="Trades">${cards}</nav>
    </section>
  </div>`;
}

function categoryPage(slug) {
  const c = DATA.categories.find((x) => x.slug === slug);
  if (!c) return notFound();
  const rows = c.areas.map((a) => `<a class="row" href="#/c/${esc(c.slug)}/a/${esc(a.slug)}">
      <span class="name">${esc(a.name)}</span><span class="lead" aria-hidden="true"></span>
      <span class="count"><b>${a.count}</b> ${a.count === 1 ? 'centre' : 'centres'}</span>
    </a>`).join('');
  view.innerHTML = `<div class="wrap fade">
    <a class="back" href="#/">${arrow}All ${numWord(DATA.categories.length)}</a>
    <h1 class="group">${esc(c.name)}</h1>
    <p class="meta"><b>${c.count} ${c.count === 1 ? 'centre' : 'centres'} across ${plural(c.academies, 'academy', 'academies')}</b> &middot; ${c.areas.length} ${c.areas.length === 1 ? 'area' : 'areas'}</p>
    <p class="stand">${esc(c.blurb)}</p>
    <div class="note">${esc(c.note)}</div>
    ${c.cross ? `<div class="note">${esc(c.cross.text)} <a href="${esc(c.cross.href)}">${esc(c.cross.label)}</a>.</div>` : ''}
    <nav class="index" aria-label="${esc(c.name)} by area">${rows}</nav>
  </div>`;
}

function areaPage(slug, areaSlug) {
  const c = DATA.categories.find((x) => x.slug === slug);
  if (!c) return notFound();
  const a = c.areas.find((x) => x.slug === areaSlug);
  if (!a) return notFound();
  view.innerHTML = `<div class="wrap fade">
    <a class="back" href="#/c/${esc(c.slug)}">${arrow}${esc(c.name)}</a>
    <h1 class="group">${esc(a.name)}</h1>
    <p class="meta"><b>${plural(a.count, 'centre', 'centres')}</b> &middot; ${esc(c.name)}</p>
    <div class="entries">${a.institutes.map((e) => entryHTML(e, c.slug)).join('')}</div>
  </div>`;

  view.querySelectorAll('.e-name').forEach((btn) => {
    btn.addEventListener('click', () => {
      const art = btn.closest('.entry');
      const det = art.querySelector('.e-detail');
      const open = det.hidden;
      det.hidden = !open;
      btn.setAttribute('aria-expanded', String(open));
      art.classList.toggle('open', open);
    });
  });
}

function notFound() {
  view.innerHTML = `<div class="wrap"><a class="back" href="#/">${arrow}All ${numWord(DATA.categories.length)}</a>
    <h1 class="group">Not here</h1><p class="stand">That page is not in the dataset.</p></div>`;
}

/* ---------- search ---------- */
function search(q) {
  const needle = q.trim().toLowerCase();
  if (!needle) { qres.hidden = true; qin.setAttribute('aria-expanded', 'false'); return; }
  const hits = [];
  for (const c of DATA.categories) {
    for (const a of c.areas) {
      for (const e of a.institutes) {
        const hay = `${e.name} ${a.name} ${e.addr} ${c.name}`.toLowerCase();
        if (hay.includes(needle)) hits.push({ c, a, e });
      }
    }
  }
  qres.innerHTML = hits.length
    ? hits.slice(0, 12).map(({ c, a, e }) => `<a class="qhit" href="#/c/${esc(c.slug)}/a/${esc(a.slug)}">
        <span class="qhit-name">${esc(e.name)}</span>
        <span class="qhit-meta">${esc(a.name)} &middot; ${esc(c.name)}</span></a>`).join('')
    : '<div class="qhit"><span class="qhit-name">Nothing matches that</span></div>';
  qres.hidden = false;
  qin.setAttribute('aria-expanded', 'true');
}

/* ---------- router ---------- */
function route() {
  document.body.classList.toggle('on-home', !location.hash || location.hash === '#/');
  const h = location.hash.replace(/^#\/?/, '');
  const parts = h.split('/').filter(Boolean);
  if (parts[0] === 'c' && parts[1] && parts[2] === 'a' && parts[3]) areaPage(parts[1], parts[3]);
  else if (parts[0] === 'c' && parts[1]) categoryPage(parts[1]);
  else home();
  window.scrollTo(0, 0);
  qres.hidden = true;
}

function footer() {
  const entries = DATA.categories.reduce((n, c) => n + c.count, 0);
  const areas = new Set();
  DATA.categories.forEach((c) => c.areas.forEach((a) => areas.add(a.name)));
  footCounts.textContent = `${DATA.categories.length} trades \u00b7 ${entries} centres \u00b7 ${areas.size} areas`;
}

qin.addEventListener('input', (ev) => search(ev.target.value));
qin.addEventListener('focus', (ev) => { if (ev.target.value) search(ev.target.value); });
document.addEventListener('click', (ev) => { if (!ev.target.closest('.searchwrap')) qres.hidden = true; });
document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') { qres.hidden = true; qin.blur(); } });

fetch('./academies.json')
  .then((r) => r.json())
  .then((d) => {
    DATA = d;
    footer();
    window.addEventListener('hashchange', () => { showAllAreas = false; route(); });
    route();
  })
  .catch(() => { view.innerHTML = '<div class="wrap"><p class="stand">The dataset did not load.</p></div>'; });

// Installable app: cache the shell so it opens offline. If the browser has no
// service worker support, or the page is opened from a file, nothing changes.
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('./sw.js').then((reg) => {
      const worker = reg.installing || reg.waiting;
      if (!worker) return;
      worker.addEventListener('statechange', () => {
        if (worker.state === 'redundant') {
          console.error('BULLSEYE: the service worker failed to install, so the app will not work offline or install to the home screen. A file in the shell list in sw.js is probably missing.');
        }
      });
    }).catch((err) => {
      console.error('BULLSEYE: service worker registration failed, so the app will not work offline or install to the home screen.', err);
    });
  });
}
