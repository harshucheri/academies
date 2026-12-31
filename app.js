/* Academies — nine trades, each flat and on its own. Category, then area, then
   the institution. The dataset is one JSON file: adding or splitting a category
   is a data change, never a code change. */

const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const arrow = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M8 1 3 6l5 5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';

const view = document.getElementById('view');
const qres = document.getElementById('qres');
const qin = document.getElementById('q');
const footCounts = document.getElementById('footcounts');

let DATA = null;
let showAllAreas = false;

/* One row: the name, a Maps button that is a button, and a strip of photographs.
   Everything else lives behind the name, for the reader who wants it. */
function metroLabel(m) {
  if (!m) return 'No address published';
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
  const tiles = [0, 1, 2].map((i) => photos[i]
    ? `<img class="shot" src="${esc(photos[i])}" alt="" loading="lazy">`
    : `<span class="shot empty" aria-hidden="true"></span>`).join('');
  return `<div class="shots${photos.length ? '' : ' bare'}">${tiles}</div>`;
}

function detailHTML(e, catSlug) {
  const addrs = (e.addrs && e.addrs.length > 1)
    ? `<ul class="e-addrs">${e.addrs.map((a) => `<li>${esc(a)}</li>`).join('')}</ul>`
    : (e.addr ? `<p class="e-addr">${esc(e.addr)}</p>` : '');
  return `<div class="e-detail" hidden>
    ${addrs}
    ${(e.kind || e.seats) ? `<div class="e-tags">
      ${e.kind ? `<span class="e-tag kind">${esc(e.kind)}</span>` : ''}
      ${e.seats ? `<span class="e-tag">${esc(e.seats)}</span>` : ''}
    </div>` : ''}
    ${e.note ? `<p class="e-note">${esc(e.note)}</p>` : ''}
    ${e.addnote ? `<p class="e-worthnote">${esc(e.addnote)}</p>` : ''}
    ${e.phone ? `<a class="e-tel" href="tel:${esc(String(e.phone).replace(/[^0-9+]/g, ''))}">${esc(e.phone)}</a>` : ''}
    ${alsoLine(e.cats, catSlug)}
  </div>`;
}

function entryHTML(e, catSlug) {
  return `<article class="entry" data-id="${esc(e.id)}">
    <div class="e-head">
      <button class="e-name" aria-expanded="false">${esc(e.name)}<span class="e-more" aria-hidden="true"></span></button>
      ${e.maps
        ? `<a class="mapbtn" href="${esc(e.maps)}" target="_blank" rel="noopener noreferrer"><span class="mapbtn-k">Maps</span><span class="mapbtn-m">${esc(metroLabel(e.metro))}</span></a>`
        : `<span class="mapbtn off"><span class="mapbtn-k">No address</span><span class="mapbtn-m">${esc(metroLabel(e.metro))}</span></span>`}
    </div>
    ${shotsHTML(e)}
    ${detailHTML(e, catSlug)}
  </article>`;
}

function home() {
  const cards = DATA.categories.map((c, i) => `<a class="card" href="#/c/${esc(c.slug)}">
      <span class="card-idx">${String(i + 1).padStart(2, '0')}</span>
      <span class="card-name">${esc(c.name)}</span>
      <span class="card-count"><b>${c.count}</b> ${c.count === 1 ? 'centre' : 'centres'} &middot; ${c.areas.length} ${c.areas.length === 1 ? 'area' : 'areas'}</span>
    </a>`).join('');
  view.innerHTML = `<div class="wrap fade">
    <h1 class="display">Where the training is</h1>
    <p class="stand">Every academy in Delhi, by trade and by area. Each entry carries the nearest metro station that is running today, how far it is, and a map link.</p>
    <nav class="cards" aria-label="Categories">${cards}</nav>
  </div>`;
}

function categoryPage(slug) {
  const c = DATA.categories.find((x) => x.slug === slug);
  if (!c) return notFound();
  const rows = c.areas.map((a) => `<a class="row" href="#/c/${esc(c.slug)}/a/${esc(a.slug)}">
      <span class="name">${esc(a.name)}</span><span class="lead" aria-hidden="true"></span>
      <span class="count"><b>${a.count}</b> ${a.count === 1 ? 'academy' : 'academies'}</span>
    </a>`).join('');
  view.innerHTML = `<div class="wrap fade">
    <a class="back" href="#/">${arrow}All nine</a>
    <h1 class="group">${esc(c.name)}</h1>
    <p class="meta"><b>${c.count} ${c.count === 1 ? 'centre' : 'centres'} across ${plural(c.academies, 'academy', 'academies')}</b> &middot; ${c.areas.length} ${c.areas.length === 1 ? 'area' : 'areas'}</p>
    <p class="stand">${esc(c.blurb)}</p>
    <div class="note">${esc(c.note)}</div>
    <nav class="index" aria-label="${esc(c.name)} by area">${rows}</nav>
  </div>`;
}

function areaPage(slug, areaSlug) {
  const c = DATA.categories.find((x) => x.slug === slug);
  if (!c) return notFound();
  const a = c.areas.find((x) => x.slug === areaSlug);
  if (!a) return notFound();
  const chips = c.areas.map((x) => `<a class="chip${x.slug === a.slug ? ' on' : ''}" href="#/c/${esc(c.slug)}/a/${esc(x.slug)}">${esc(x.name)}<span class="n">${x.count}</span></a>`).join('');
  const options = c.areas.map((x) => `<option value="${esc(x.slug)}"${x.slug === a.slug ? ' selected' : ''}>${esc(x.name)} (${x.count})</option>`).join('');
  view.innerHTML = `<div class="wrap fade">
    <a class="back" href="#/c/${esc(c.slug)}">${arrow}${esc(c.name)}</a>
    <h1 class="group">${esc(a.name)}</h1>
    <p class="meta"><b>${plural(a.count, 'academy', 'academies')}</b> &middot; ${esc(c.name)}</p>
    <div class="areabar">
      <span class="areabar-label">Area</span>
      <select class="areasel" id="areasel" aria-label="Choose an area in ${esc(c.name)}">${options}</select>
      <div class="chipwrap" role="navigation" aria-label="Areas in ${esc(c.name)}">${chips}</div>
    </div>
    <div class="entries">${a.institutes.map((e) => entryHTML(e, c.slug)).join('')}</div>
  </div>`;

  const sel = document.getElementById('areasel');
  sel.addEventListener('change', () => { location.hash = `#/c/${c.slug}/a/${sel.value}`; });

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
  view.innerHTML = `<div class="wrap"><a class="back" href="#/">${arrow}All nine</a>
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
  footCounts.textContent = `${DATA.categories.length} categories \u00b7 ${entries} entries \u00b7 ${areas.size} areas`;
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
