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
let EMP = null;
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

/* One definition of the Intern counts. The front door, the Intern home and the
   footer all read it, so the three can never print different numbers for the
   same data - which is the only way a count can drift without anyone noticing. */
function internCounts() {
  const areas = new Set();
  const names = new Set();
  let centres = 0;
  if (DATA) {
    DATA.categories.forEach((c) => {
      centres += c.count;
      c.areas.forEach((a) => {
        areas.add(a.name);
        a.institutes.forEach((i) => names.add(i.name));
      });
    });
  }
  return { trades: DATA ? DATA.categories.length : 0, centres, academies: names.size, areas: areas.size };
}

function home() {
  const { trades, centres: entries, academies: names, areas } = internCounts();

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
      <div class="figure"><dt>Academies</dt><dd>${names}</dd></div>
      <div class="figure"><dt>Areas</dt><dd>${areas}</dd></div>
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

/* ---------- the two sections ---------- */

const EMP_SECTOR = {};
const EMP_SYN = {};
const empStations = () => (EMP ? EMP.stations.filter((s) => s.employers.length || (s.nearby || []).length) : []);
const empRows = () => (EMP ? EMP.stations.reduce((n, s) => n + s.employers.length, 0) : 0);
const empSectorCount = () => {
  if (!EMP) return 0;
  const set = new Set();
  EMP.stations.forEach((s) => s.employers.forEach((e) => set.add(e.s)));
  return set.size;
};
const sectorName = (slug) => EMP_SECTOR[slug] || slug;
const sectorWords = (slug) => `${EMP_SECTOR[slug] || slug} ${(EMP_SYN[slug] || []).join(' ')}`;

function empMissing() {
  view.innerHTML = `<div class="wrap"><a class="back" href="#/">${arrow}Sections</a>
    <h1 class="group">Not loaded</h1><p class="stand">The employer data did not load. Reload the app; if it still does not, the file is missing from the build.</p></div>`;
}

function doors() {
  const intern = internCounts();
  const st = empStations().length;
  view.innerHTML = `<div class="wrap fade">
    <section class="doors-mast">
      <span class="masthead-mark">${MARK}</span>
      <h1 class="doors-word">BULLSEYE</h1>
      <p class="masthead-line">Two maps of one city. Where you train, and who hires you once you are trained.</p>
    </section>
    <nav class="doors" aria-label="The two sections">
      <a class="door door-intern" href="#/intern">
        <span class="door-k">Section one</span>
        <span class="door-name">Intern</span>
        <span class="door-line">Every training academy in Delhi, by trade and by area, with the nearest metro station and a map link.</span>
        <span class="door-figs">${intern.trades} trades &middot; ${intern.centres} centres &middot; ${intern.areas} areas</span>
        <span class="door-go">Open Intern ${'→'}</span>
      </a>
      <a class="door door-employee" href="#/emp">
        <span class="door-k">Section two</span>
        <span class="door-name">Employee</span>
        <span class="door-line">Who hires in Delhi, station by station: the hospitals, hotels, offices, malls, studios and kitchens that take people trained in these trades.</span>
        <span class="door-figs">${empRows()} employers &middot; ${st} stations &middot; ${empSectorCount()} sectors</span>
        <span class="door-go">Open Employee ${'→'}</span>
      </a>
    </nav>
  </div>`;
}

/* ---------- Employee: one page, two routes through the same records ----------
   Station and Sector are two ways of reading one list, so there is one list.
   The employer record is the row in employers.json; both routes render that
   row and the employer page renders it again, never a copy of it. */

const EMP_MODE_KEY = 'bullseye.empMode';
let empMode = 'station';
let empQuery = '';
let geoStation = null;
let geoAsked = false;

try {
  const saved = localStorage.getItem(EMP_MODE_KEY);
  if (saved === 'sector' || saved === 'station') empMode = saved;
} catch (err) { /* storage blocked: the default stands */ }

const empSector = (slug) => (EMP ? EMP.sectors.find((s) => s.slug === slug) : null);
const empAll = () => (EMP ? EMP.stations.reduce((a, s) => a.concat(s.employers), []) : []);
const empById = (id) => empAll().find((e) => e.id === id);
const walkText = (e) => (e.min ? `\u2248${e.min} min walk` : 'walk time not measured');

function mapsFor(e) {
  if (e.cluster) return e.src;
  return 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(e.n + ', ' + e.a);
}

function nearestStationTo(lat, lon) {
  let best = null;
  let bestKm = Infinity;
  (EMP ? EMP.stations : []).forEach((s) => {
    if (s.lat == null || s.lon == null) return;
    const km = haversine(lat, lon, s.lat, s.lon);
    if (km < bestKm) { bestKm = km; best = s; }
  });
  return bestKm <= 80 ? best : null;
}

function haversine(a1, o1, a2, o2) {
  const r = 6371;
  const p1 = a1 * Math.PI / 180, p2 = a2 * Math.PI / 180;
  const dp = p2 - p1, dl = (o2 - o1) * Math.PI / 180;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(h));
}

/* His words for a sector, and the sector's own words, in one haystack. */
function sectorHay(e) {
  const s = empSector(e.s);
  return s ? `${s.name} ${(s.syn || []).join(' ')}` : e.s;
}

function matchEmployers(q) {
  const needle = q.trim().toLowerCase();
  return empAll().filter((e) => `${e.n} ${e.a} ${e.stn} ${sectorHay(e)}`.toLowerCase().includes(needle));
}

function matchStations(q) {
  const needle = q.trim().toLowerCase();
  return (EMP ? EMP.stations : []).filter((s) => `${s.name} ${s.al || ""}`.toLowerCase().includes(needle));
}

function employerRow(e, show) {
  const s = empSector(e.s);
  const meta = show === 'sector'
    ? `${e.stn} &middot; ${walkText(e)}`
    : `${s ? esc(s.name) : esc(e.s)} &middot; ${walkText(e)}`;
  return `<a class="er" href="#/emp/e/${esc(e.id)}">
    <span class="er-name">${esc(e.n)}</span>
    <span class="er-meta">${meta}</span>
  </a>`;
}

function empHome() {
  if (!EMP) return empMissing();
  view.innerHTML = `<div class="wrap fade">
    <section class="emp-head">
      <h1 class="group">Employee</h1>
      <p class="emp-line">Who hires in Delhi. Search a station, an area, an employer or a sector; the list narrows as you type.</p>
    </section>
    <div class="emp-controls">
      <input id="empq" class="emp-q" type="search" autocomplete="off" spellcheck="false"
        placeholder="Station, area, employer or sector" aria-label="Search the employer list" value="${esc(empQuery)}">
      <div class="emp-chips" role="group" aria-label="Group by">
        <button type="button" class="emp-chip${empMode === 'station' ? ' is-on' : ''}" data-mode="station">Station</button>
        <button type="button" class="emp-chip${empMode === 'sector' ? ' is-on' : ''}" data-mode="sector">Sector</button>
      </div>
    </div>
    <div id="empbody"></div>
  </div>`;
  const input = document.getElementById('empq');
  input.addEventListener('input', (ev) => { empQuery = ev.target.value; renderEmpBody(); });
  view.querySelectorAll('.emp-chip').forEach((b) => {
    b.addEventListener('click', () => {
      empMode = b.dataset.mode;
      try { localStorage.setItem(EMP_MODE_KEY, empMode); } catch (err) { /* storage blocked */ }
      try { history.replaceState(null, '', empMode === 'sector' ? '#/emp/sector' : '#/emp'); } catch (err) { /* older browsers */ }
      view.querySelectorAll('.emp-chip').forEach((x) => x.classList.toggle('is-on', x === b));
      renderEmpBody();
    });
  });
  renderEmpBody();
  askGeo();
}

function askGeo() {
  if (geoAsked || !navigator.geolocation) return;
  geoAsked = true;
  try {
  navigator.geolocation.getCurrentPosition((pos) => {
    const s = nearestStationTo(pos.coords.latitude, pos.coords.longitude);
    if (!s) return;
    geoStation = s;
    if (document.getElementById('empbody')) renderEmpBody();
  }, () => { /* refused or unavailable: the alphabetical default stands */ }, { timeout: 8000, maximumAge: 600000 });
  } catch (err) { /* no location on this origin: the alphabetical default stands */ }
}

function renderEmpBody() {
  const body = document.getElementById('empbody');
  if (!body) return;
  const q = empQuery.trim();

  if (q) {
    const hits = matchEmployers(q);
    const stations = matchStations(q);
    if (!hits.length && !stations.length) {
      body.innerHTML = `<p class="emp-none">Nothing matches &ldquo;${esc(q)}&rdquo;. Try a metro station, an area, an employer's name, or a sector such as makeup, nursing, cabin crew or sales.</p>`;
      return;
    }
    body.innerHTML = `${stations.length ? `<section class="emp-block">
        <h2 class="emp-h2">Stations <span class="emp-count">${stations.length}</span></h2>
        <div class="stindex emp-stindex">${stations.map((s) => `<a class="strow" href="#/emp/s/${esc(s.slug)}">
          <span class="strow-name">${esc(s.name)}</span>
          <span class="strow-count"><b>${s.employers.length}</b> ${s.employers.length === 1 ? 'employer' : 'employers'}</span>
        </a>`).join('')}</div>
      </section>` : ''}
      ${hits.length ? `<section class="emp-block">
        <h2 class="emp-h2">Employers <span class="emp-count">${hits.length}</span></h2>
        <div class="erlist">${hits.slice(0, 200).map((e) => employerRow(e, 'sector')).join('')}</div>
      </section>` : ''}`;
    return;
  }

  if (empMode === 'station') {
    const stations = EMP.stations.filter((s) => s.employers.length || (s.nearby || []).length);
    const near = geoStation || stations[0];
    body.innerHTML = `<section class="emp-block">
        <h2 class="emp-h2">${geoStation ? 'Nearest station to you' : 'First station alphabetically'} <span class="emp-count">${esc(near.name)}</span></h2>
        <div class="erlist">${near.employers.map((e) => employerRow(e, 'station')).join('')}</div>
        <a class="emp-more" href="#/emp/s/${esc(near.slug)}">All of ${esc(near.name)} &rarr;</a>
      </section>
      <section class="emp-block">
        <h2 class="emp-h2">Every station <span class="emp-count">${stations.length}</span></h2>
        <div class="stindex">${stations.map((s) => `<a class="strow" href="#/emp/s/${esc(s.slug)}">
          <span class="strow-name">${esc(s.name)}</span>
          <span class="strow-count"><b>${s.employers.length}</b> ${s.employers.length === 1 ? 'employer' : 'employers'}</span>
          <span class="strow-chips">${[...new Set(s.employers.map((e) => e.s))].slice(0, 3).map((slug) => {
            const sec = empSector(slug);
            return `<span class="chip">${esc(sec ? sec.name : slug)}</span>`;
          }).join('')}</span>
        </a>`).join('')}</div>
      </section>`;
    return;
  }

  const sectors = EMP.sectors.slice().sort((a, b) => (a.pin || 99) - (b.pin || 99));
  body.innerHTML = sectors.map((s) => {
    const rows = empAll().filter((e) => e.s === s.slug)
      .sort((a, b) => ((b.lead ? 1 : 0) - (a.lead ? 1 : 0)) || a.n.localeCompare(b.n));
    if (!rows.length) return '';
    return `<section class="emp-block${s.pin ? ' is-pinned' : ''}">
      <h2 class="emp-h2">${esc(s.name)} <span class="emp-count">${rows.length}</span></h2>
      <p class="emp-sub">${esc(s.line)}</p>
      <div class="erlist">${rows.map((e) => employerRow(e, 'sector')).join('')}</div>
    </section>`;
  }).join('');
}

function stationPage(slug) {
  if (!EMP) return empMissing();
  let st = EMP.stations.find((s) => s.slug === slug);
  if (!st && EMP.slugAliases && EMP.slugAliases[slug]) {
    // A station renamed to the DMRC spelling: an older link still lands here.
    const to = EMP.slugAliases[slug];
    history.replaceState(null, '', `#/emp/s/${to}`);
    st = EMP.stations.find((s) => s.slug === to);
  }
  if (!st) return notFound();
  const blocks = [];
  EMP.sectors.forEach((sec) => {
    const rows = st.employers.filter((e) => e.s === sec.slug);
    if (rows.length) blocks.push([sec, rows]);
  });
  const html = blocks.map(([sec, rows]) => `<section class="sblock">
      <h2 class="sblock-name">${esc(sec.name)}</h2>
      <div class="erows">${rows.map((e) => `<article class="erow${e.cluster ? ' is-cluster' : ''}">
        <div class="erow-main">
          <h3 class="erow-name"><a href="#/emp/e/${esc(e.id)}">${esc(e.n)}</a>${e.cluster ? '<span class="erow-tag">Cluster</span>' : ''}</h3>
          <p class="erow-addr">${esc(e.a)}</p>
          <p class="erow-walk">${e.min ? `<b>\u2248${e.min} min walk</b> from ${esc(st.name)}` : `Walk time not measured for this address`}</p>
          ${e.note ? `<p class="erow-note">${esc(e.note)}</p>` : ''}
        </div>
        <a class="erow-map" href="${esc(mapsFor(e))}" target="_blank" rel="noopener noreferrer">Maps<span aria-hidden="true">${'\u2197'}</span></a>
      </article>`).join('')}</div>
    </section>`).join('');
  const near = (st.nearby || []).filter((n) => n.km <= 1);
  const nearHTML = near.length ? `<section class="sblock">
      <h2 class="sblock-name">Nearby, filed at another station</h2>
      <div class="erows">${near.map((n) => `<article class="erow">
        <div class="erow-main">
          <h3 class="erow-name"><a href="#/emp/e/${esc(n.id)}">${esc(n.n)}</a></h3>
          <p class="erow-walk"><b>\u2248${Math.max(1, Math.round(n.km * 1.35 / 0.075))} min walk</b> from ${esc(st.name)} &middot; filed under ${esc(n.stn)}</p>
        </div>
      </article>`).join('')}</div>
      <p class="emp-foot-note">Filed under another station, but within a kilometre of this one, so they appear here too with their walk from ${esc(st.name)}.</p>
    </section>` : '';
  const timed = st.employers.filter((e) => e.min).length;
  view.innerHTML = `<div class="wrap fade">
    <a class="back" href="#/emp">${arrow}Employee</a>
    <h1 class="group">${esc(st.name)}</h1>
    <p class="meta"><b>${st.employers.length} ${st.employers.length === 1 ? 'employer' : 'employers'}</b> &middot; ${blocks.length} ${blocks.length === 1 ? 'sector' : 'sectors'} &middot; ${timed} walk time${timed === 1 ? '' : 's'} measured</p>
    ${html}
    ${nearHTML}
    <p class="emp-foot-note">Walk times are measured from the station to the address's own map point at walking pace, with a street factor. Where the address could not be placed, the row says so rather than showing a guess.</p>
  </div>`;
}

function employerPage(id) {
  if (!EMP) return empMissing();
  const e = empById(id);
  if (!e) return notFound();
  const sec = empSector(e.s);
  const st = EMP.stations.find((s) => s.slug === e.st);
  const host = (() => { try { return new URL(e.src).hostname.replace(/^www\./, ''); } catch (err) { return 'the source page'; } })();
  view.innerHTML = `<div class="wrap fade">
    <a class="back" href="${st ? `#/emp/s/${esc(st.slug)}` : '#/emp'}">${arrow}${st ? esc(st.name) : 'Employee'}</a>
    <h1 class="group">${esc(e.n)}</h1>
    <p class="meta">${sec ? `<b>${esc(sec.name)}</b>` : ''} &middot; ${st ? esc(st.name) : 'station not set'}${e.min ? ` &middot; \u2248${e.min} min walk` : ''}</p>
    <div class="emp-detail">
      <p class="emp-addr">${esc(e.a)}</p>
      ${e.cluster ? '<p class="emp-note">A cluster: the tenants here are not individually checked, so this is the pocket rather than a single employer.</p>' : ''}
      ${e.note ? `<p class="emp-note">${esc(e.note)}</p>` : ''}
      ${e.min ? '' : '<p class="emp-note">Walk time is not measured for this address: it could not be placed on the map inside the station\'s own area, and a guessed time would be worse than none.</p>'}
      <p class="emp-src">Address from <a href="${esc(e.src)}" target="_blank" rel="noopener noreferrer">${esc(host)}</a>.</p>
      <a class="emp-mapbtn" href="${esc(mapsFor(e))}" target="_blank" rel="noopener noreferrer">Open in Maps<span aria-hidden="true">${'\u2197'}</span></a>
    </div>
    ${sec ? `<div class="emp-also"><span class="micro">More in ${esc(sec.name)}</span>
      <div class="erlist">${empAll().filter((x) => x.s === e.s && x.id !== e.id).slice(0, 6).map((x) => employerRow(x, 'sector')).join('')}</div></div>` : ''}
  </div>`;
}

function notFound() {
  view.innerHTML = `<div class="wrap"><a class="back" href="#/">${arrow}Sections</a>
    <h1 class="group">Not here</h1><p class="stand">That page is not in the dataset.</p></div>`;
}

/* ---------- search ---------- */
function search(q) {
  const needle = q.trim().toLowerCase();
  if (!needle) { qres.hidden = true; qin.setAttribute('aria-expanded', 'false'); return; }
  const hits = [];
  const empHits = [];
  if (DATA) {
    for (const c of DATA.categories) {
      for (const a of c.areas) {
        for (const e of a.institutes) {
          const hay = `${e.name} ${a.name} ${e.addr} ${c.name} ${(e.metro && e.metro.station) || ""} ${(e.metro && e.metro.was) || ""}`.toLowerCase();
          if (hay.includes(needle)) hits.push({ href: `#/c/${c.slug}/a/${a.slug}`, name: e.name, meta: `${a.name} \u00b7 ${c.name} \u00b7 Intern` });
        }
      }
    }
  }
  if (EMP) {
    for (const s of EMP.stations) {
      for (const e of s.employers) {
        const hay = `${e.n} ${e.a} ${sectorWords(e.s)} ${s.name} ${s.al || ""}`.toLowerCase();
        if (hay.includes(needle)) empHits.push({ href: `#/emp/s/${s.slug}`, name: e.n, meta: `${sectorName(e.s)} \u00b7 ${s.name} \u00b7 Employee` });
      }
      if (`${s.name} ${s.al || ""}`.toLowerCase().includes(needle) && s.employers.length) {
        empHits.push({ href: `#/emp/s/${s.slug}`, name: s.name, meta: `Station \u00b7 ${s.employers.length} ${s.employers.length === 1 ? 'employer' : 'employers'} \u00b7 Employee` });
      }
    }
  }
  // Both sections keep a share of the panel: neither may crowd the other out.
  const CAP = 14, HALF = 7;
  let shown = hits.slice(0, CAP);
  if (empHits.length) {
    const internTake = Math.min(hits.length, hits.length && empHits.length ? Math.max(HALF, CAP - empHits.length) : CAP);
    const empTake = Math.min(empHits.length, CAP - Math.min(internTake, CAP));
    shown = hits.slice(0, internTake).concat(empHits.slice(0, empTake));
    if (shown.length < CAP) shown = shown.concat(hits.slice(internTake, internTake + (CAP - shown.length)));
  }
  qres.innerHTML = shown.length
    ? shown.map((h) => `<a class="qhit" href="${esc(h.href)}">
        <span class="qhit-name">${esc(h.name)}</span>
        <span class="qhit-meta">${esc(h.meta)}</span></a>`).join('')
    : '<div class="qhit"><span class="qhit-name">Nothing matches that</span></div>';
  qres.hidden = false;
  qin.setAttribute('aria-expanded', 'true');
}

/* ---------- router ---------- */
function route() {
  const h = location.hash.replace(/^#\/?/, '');
  const parts = h.split('/').filter(Boolean);
  const inEmp = parts[0] === 'emp';
  const atDoor = !parts.length;
  const atInternHome = parts[0] === 'intern' && parts.length === 1;
  document.body.classList.toggle('emp', inEmp);
  document.body.classList.toggle('on-home', atDoor || atInternHome);
  const sec = document.getElementById('brandsec');
  if (sec) {
    const label = inEmp ? 'Employee' : (parts[0] === 'intern' || parts[0] === 'c' ? 'Intern' : '');
    sec.textContent = label;
    sec.hidden = !label;
    sec.className = 'brand-sec' + (inEmp ? ' is-emp' : '');
  }
  if (inEmp && parts[1] === 'sector') { empMode = 'sector'; try { localStorage.setItem(EMP_MODE_KEY, 'sector'); } catch (err) { /* blocked */ } }
  else if (inEmp && parts[1] === 'station') { empMode = 'station'; try { localStorage.setItem(EMP_MODE_KEY, 'station'); } catch (err) { /* blocked */ } }
  if (atDoor) doors();
  else if (parts[0] === 'intern') home();
  else if (inEmp && parts[1] === 's' && parts[2]) stationPage(parts[2]);
  else if (inEmp && parts[1] === 'e' && parts[2]) employerPage(parts[2]);
  else if (inEmp) empHome();
  else if (parts[0] === 'c' && parts[1] && parts[2] === 'a' && parts[3]) areaPage(parts[1], parts[3]);
  else if (parts[0] === 'c' && parts[1]) categoryPage(parts[1]);
  else notFound();
  footer();
  window.scrollTo(0, 0);
  qres.hidden = true;
}

function footer() {
  if (!DATA) { footCounts.textContent = ''; return; }
  if (document.body.classList.contains('emp')) {
    footCounts.textContent = `${empRows()} employers \u00b7 ${empStations().length} stations \u00b7 ${empSectorCount()} sectors \u00b7 addresses checked 2 Jan 2027`;
    return;
  }
  const entries = internCounts().centres;
  const areas = internCounts().areas;
  footCounts.textContent = `${DATA.categories.length} trades \u00b7 ${entries} centres \u00b7 ${areas} areas`;
}

qin.addEventListener('input', (ev) => search(ev.target.value));
qin.addEventListener('focus', (ev) => { if (ev.target.value) search(ev.target.value); });
document.addEventListener('click', (ev) => { if (!ev.target.closest('.searchwrap')) qres.hidden = true; });
document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') { qres.hidden = true; qin.blur(); } });

Promise.all([
  fetch('./academies.json').then((r) => r.json()).catch(() => null),
  fetch('./employers.json').then((r) => r.json()).catch(() => null),
])
  .then(([a, e]) => {
    DATA = a;
    EMP = e;
    if (EMP && EMP.sectors) EMP.sectors.forEach((s) => { EMP_SECTOR[s.slug] = s.name; EMP_SYN[s.slug] = s.syn || []; });
    window.addEventListener('hashchange', () => { showAllAreas = false; route(); });
    try { route(); } catch (err) {
      console.error('BULLSEYE: a page failed to render', err);
      view.innerHTML = '<div class="wrap"><p class="stand">That page failed to render. Reload the app.</p></div>';
    }
  })
  .catch((err) => {
    console.error('BULLSEYE: the dataset did not load', err);
    view.innerHTML = '<div class="wrap"><p class="stand">The dataset did not load.</p></div>';
  });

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
