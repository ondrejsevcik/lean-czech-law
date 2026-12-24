// Lists and detail views. No dependencies; strings come from strings.<lang>.js (window.S).
const S = window.S, html = document.documentElement;
const LANG = html.lang, ROOT = html.dataset.root, DATA = ROOT + 'data/', V = '?v=' + html.dataset.version;
const LOCALE = LANG === 'cs' ? 'cs-CZ' : 'en-GB', NB = '\u00a0';
const $ = (sel, el = document) => el.querySelector(sel);

// --- text -------------------------------------------------------------------------------------
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ESC[c]);
const num = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, LANG === 'cs' ? NB : ',');
// Czech words are inflected: "pokuta" should find "pokuty" too, so a long word loses its final vowels. A bare number must match whole.
function matcher(q) {
  const tests = fold(q).split(' ').filter(w => w && w !== '§').map(w => {
    if (/^\d+[a-z]?$/.test(w)) { const rx = new RegExp(`(?<![0-9a-z])${w}(?![0-9a-z])`); return t => rx.test(t); }
    const stem = w.length > 4 ? w.replace(/[aeiouy]+$/, '') : w;
    return t => t.includes(stem);
  });
  return tests;
}
const plural = (n, key) => {
  const f = S.plurals[key];
  return f[LANG === 'en' ? +(n !== 1) : n === 1 ? 0 : n >= 2 && n <= 4 ? 1 : 2];
};
const count = (n, key) => num(n) + NB + plural(n, key);
const fill = (s, o) => s.replace(/\{(\w)\}/g, (_, k) => o[k]);
const fold = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').trim();
const date = iso => {
  const [y, m, d] = (iso || '').split('-').map(Number);
  if (!d) return iso || '';
  return LANG === 'cs' ? `${d}.${NB}${m}.${NB}${y}` : `${d}${NB}${S.months[m - 1]} ${y}`;
};
// Keep "§ 60 odst. 2" on one line without touching the characters of the quoted law.
const law = s => esc(s).replace(/(?:§+|odst\.|písm\.|čl\.|č\.) [0-9a-z/]+\)?/g, '<span class="nb">$&</span>');
const quote = q => law(q[0]) + (q[1] ? `<mark>${law(q[1])}</mark>` : '') + law(q[2]);

// --- data -------------------------------------------------------------------------------------
const cache = new Map();
function get(path) {
  if (!cache.has(path)) {
    const p = fetch(DATA + path + V).then(r => {
      if (!r.ok) throw Object.assign(new Error(path + ': ' + r.status), { status: r.status });
      return r.json();
    });
    p.catch(() => cache.delete(path));
    cache.set(path, p);
  }
  return cache.get(path);
}
function fnv(s) {
  let h = 0x811c9dc5;
  for (const b of new TextEncoder().encode(s)) h = Math.imul(h ^ b, 0x01000193) >>> 0;
  return h;
}

// --- addresses --------------------------------------------------------------------------------
const params = () => new URLSearchParams(location.search);
function query(o) {
  const s = Object.entries(o).filter(([, v]) => v !== '' && v != null && !(Array.isArray(v) && !v.length))
    .map(([k, v]) => k + '=' + encodeURIComponent(v).replace(/%2F/g, '/').replace(/%2C/g, ',').replace(/%20/g, '+')).join('&');
  return s ? '?' + s : '';
}
const url = (page, o = {}) => ROOT + S.pages[page] + query(o);
// Footnotes, annexes and old acts have their own part of the list, so that they do not bury the rest.
const PARTS = { grave: (s, c) => s === 0 && c === 0, text: (s, c) => c === 0, tidy: (s, c) => c !== 0, all: () => true };
function go(o, push) {
  history[push ? 'pushState' : 'replaceState'](null, '', location.pathname + query(o));
  syncLang();
}
// The language switch keeps filters and the open record.
function syncLang() {
  for (const a of document.querySelectorAll('a[data-lang-switch]')) a.href = a.dataset.langSwitch + location.search;
}

// --- shared pieces ----------------------------------------------------------------------------
const basisMark = b => `<span class="basis"><i class="b-${b}" aria-hidden="true"></i>${esc(S.basis[b])}</span>`;

function faultItem(r, own) {
  const [id, label, q, explain, kind, by, family, basis, severity, context, on, cit, title, act, noCaseLaw] = r;
  const bits = [basisMark(basis), `<span${severity === 'high' ? ' class="strong"' : ''}>${esc(S.severity_full[severity])}</span>`];
  if (context !== 'operative') bits.push(`<span>${esc(S.context[context].toLowerCase())}</span>`);
  if (by) bits.push(`<span>${fill(esc(S.broken_by), { x: esc(by) })}${on ? ' ' + esc(fill(S.since, { x: date(on) })) : ''}</span>`);
  if (noCaseLaw) bits.push(`<span>${esc(S.no_case_law_short)}</span>`);
  return `<li class="fault"><div class="where"><h3><a href="${esc(url('fault', { id }))}"><span lang="cs">${esc(label)}</span>` +
    (own ? '' : `<span class="vh">, ${esc(cit)}</span>`) + `</a></h3>` +
    (own ? '' : `<p class="act" lang="cs"><a href="${esc(url('act', { act }))}">${esc(cit)}</a><span class="title">${esc(title)}</span></p>`) +
    `</div><div class="what"><p class="kind">${esc(kind)}</p><p class="explain">${esc(explain)}</p>` +
    `<blockquote lang="cs"><p>${quote(q)}</p></blockquote><p class="meta">${bits.join('')}</p></div></li>`;
}

// [act key or '', citation, provision, address, text]
const quotedPlace = ([, cit, label, href, text]) => {
  const name = `${esc(cit)}${label ? ', ' + esc(label) : ''}`;
  return `<li><p class="place">${href ? `<a href="${esc(href)}" rel="noopener">${name}</a>` : name}</p><blockquote><p>${law(text)}</p></blockquote></li>`;
};

function pager(el, page, pages, href) {
  if (pages < 2) { el.innerHTML = ''; return; }
  const link = (p, text, rel) => p < 1 || p > pages ? `<span class="off">${text}</span>`
    : `<a href="${esc(href(p))}" data-page="${p}" rel="${rel}">${text}</a>`;
  el.innerHTML = link(page - 1, S.prev, 'prev') + `<span>${fill(S.page_of, { a: num(page), n: num(pages) })}</span>` + link(page + 1, S.next, 'next');
}
const fail = (el, e) => { console.error(e); el.innerHTML = `<p class="note" role="alert">${esc(S.error)}</p>`; };
const plain = e => !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button);
const debounce = (f, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(f, ms, ...a); }; };

// --- faults list ------------------------------------------------------------------------------
const PAGE = 25, KEYS = ['family', 'basis', 'severity', 'context'];

async function faultsPage(main) {
  const form = $('form', main), list = $('.faults', main), status = $('[role=status]', main), nav = $('.pager', main);
  const chips = $('.chips', main), actInput = $('#f-act', main), actList = $('#acts', main), filters = $('.filters', main);
  if (matchMedia('(min-width: 60em)').matches) filters.open = true;
  let core;
  try { core = await get('faults.json'); } catch (e) { status.textContent = ''; return fail(list, e); }
  const { n, enums, cols, acts } = core;
  const actPos = new Map(acts.map((a, i) => [a[0], i]));
  const actText = acts.map(a => fold(a[1] + ' ' + a[2] + ' ' + a[4]));
  let state, run = 0, sorted = {};

  function read() {
    const p = params(), o = { q: p.get('q') || '', act: p.get('act') || '', broken: p.get('broken') || '', sort: p.get('sort') || '', page: Math.max(1, parseInt(p.get('page')) || 1) };
    // A bare address opens the operative text; an address with any filter means what it says.
    o.part = Object.hasOwn(PARTS, p.get('part') || '') ? p.get('part') : [...p.keys()].length ? 'all' : 'text';
    for (const k of KEYS) o[k] = (p.get(k) || '').split(',').filter(v => enums[k].includes(v));
    if (!['act', 'recent'].includes(o.sort)) o.sort = '';
    return o;
  }
  const write = o => ({ part: o.part, q: o.q, family: o.family, basis: o.basis, severity: o.severity, context: o.context, act: o.act, broken: o.broken, sort: o.sort, page: o.page > 1 ? o.page : '' });
  function set(change, push = true) {
    state = { ...state, page: 1, ...change };
    go(write(state), push);
    show();
  }
  function order(sort) {
    if (!sorted[sort]) {
      const a = Uint32Array.from({ length: n }, (_, i) => i);
      if (sort === 'act') a.sort((x, y) => core.act[x] - core.act[y] || x - y);
      if (sort === 'recent') a.sort((x, y) => core.on[y] - core.on[x] || x - y);
      sorted[sort] = a;
    }
    return sorted[sort];
  }

  // Every word must occur in the fault's text or in the name of its act.
  async function search(q, mine) {
    const words = matcher(q);
    if (!words.length) return null;
    const hit = new Uint8Array(n), shards = Math.ceil(n / core.search);
    const inAct = words.map(w => actText.map(w));
    let done = 0;
    await Promise.all(Array.from({ length: shards }, async (_, s) => {
      const texts = await get(`q/${s}.json`);
      if (mine !== run) return;
      texts.forEach((t, j) => {
        const i = s * core.search + j;
        if (words.every((w, k) => inAct[k][core.act[i]] || w(t))) hit[i] = 1;
      });
      if (++done < shards) status.textContent = `${S.searching} ${Math.round(100 * done / shards)}${LANG === 'cs' ? NB : ''}%`;
    }));
    return hit;
  }

  async function show() {
    const mine = ++run, o = state;
    // form reflects the address
    if (document.activeElement !== form.q) form.q.value = o.q;
    form.sort.value = o.sort;
    for (const k of KEYS) for (const c of form.querySelectorAll(`[name=${k}]`)) c.checked = o[k].includes(c.value);
    const actI = o.act ? actPos.get(o.act) ?? -2 : -1, brokeI = o.broken ? actPos.get(o.broken) ?? -2 : -1;
    const name = (i, key) => i >= 0 ? acts[i][1] : key;
    const chip = (key, text) => `<button type="button" data-clear="${key}"><span>${esc(text)}</span><span aria-hidden="true">×</span><span class="vh">${esc(S.remove)}</span></button>`;
    chips.innerHTML = (o.act ? chip('act', fill(S.in_act, { x: name(actI, o.act) })) : '') +
      (o.broken ? chip('broken', fill(S.broken_filter, { x: name(brokeI, o.broken) })) : '');
    const active = KEYS.reduce((s, k) => s + o[k].length, 0) + !!o.act + !!o.broken;
    $('.active', filters).textContent = active ? `(${active})` : '';
    $('.reset', main).hidden = !active && !o.q;

    for (const a of main.querySelectorAll('.parts [data-part]')) a.dataset.part === o.part ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current');
    const inPart = PARTS[o.part], sev = cols.severity, ctx = cols.context;

    let hit = null;
    if (o.q) {
      status.textContent = S.searching; list.setAttribute('aria-busy', 'true');
      try { hit = await search(o.q, mine); } catch (e) { return mine === run && fail(list, e); }
      if (mine !== run) return;
    }
    // filter, and count each option as if its own group were not restricted
    const want = KEYS.map(k => o[k].length ? enums[k].map(v => o[k].includes(v)) : null);
    const tally = KEYS.map(k => enums[k].map(() => 0)), codes = KEYS.map(k => cols[k]), found = [], inParts = {};
    for (const k in PARTS) inParts[k] = 0;
    for (const i of order(o.sort)) {
      if (hit && !hit[i]) continue;
      if (actI !== -1 && core.act[i] !== actI || brokeI !== -1 && core.broke[i] !== brokeI) continue;
      let misses = 0, last = -1;
      for (let g = 0; g < 4; g++) if (want[g] && !want[g][codes[g].charCodeAt(i) - 48]) { misses++; last = g; }
      const s = sev.charCodeAt(i) - 48, c = ctx.charCodeAt(i) - 48;
      if (!misses) for (const k in PARTS) if (PARTS[k](s, c)) inParts[k]++;
      if (misses > 1 || !inPart(s, c)) continue;
      if (!misses) found.push(i);
      for (let g = 0; g < 4; g++) if (!misses || last === g) tally[g][codes[g].charCodeAt(i) - 48]++;
    }
    KEYS.forEach((k, g) => enums[k].forEach((v, j) => {
      const out = $(`[data-count="${k}-${v}"]`, form);
      out.textContent = num(tally[g][j]);
      out.parentElement.classList.toggle('empty', !tally[g][j]);
    }));

    for (const a of main.querySelectorAll('.parts [data-part]')) $('.n', a).textContent = num(inParts[a.dataset.part]);
    const elsewhere = !found.length && inParts.all ? ` <a href="${esc(location.pathname + query(write({ ...o, part: 'all', page: 1 })))}" data-part="all">${esc(fill(S.elsewhere, { n: count(inParts.all, 'fault') }))}</a>` : '';

    const pages = Math.max(1, Math.ceil(found.length / PAGE)), page = Math.min(o.page, pages);
    const ids = found.slice((page - 1) * PAGE, page * PAGE);
    list.setAttribute('aria-busy', 'true');
    try {
      const rows = await Promise.all(ids.map(async i => (await get(`r/${LANG}/${Math.floor(i / core.row)}.json`))[i % core.row]));
      if (mine !== run) return;
      list.innerHTML = rows.length ? rows.map(r => faultItem(r)).join('') : `<li class="note">${esc(S.none_faults)}${elsewhere}</li>`;
    } catch (e) { return mine === run && fail(list, e); }
    list.removeAttribute('aria-busy');
    status.textContent = count(found.length, 'fault') + (pages > 1 ? `, ${fill(S.range, { a: num((page - 1) * PAGE + 1), b: num((page - 1) * PAGE + ids.length), n: num(found.length) })}` : '');
    pager(nav, page, pages, p => location.pathname + query(write({ ...state, page: p })));
  }

  form.addEventListener('submit', e => { e.preventDefault(); set({ q: form.q.value.trim() }); });
  form.q.addEventListener('input', debounce(() => { if (form.q.value.trim() !== state.q) set({ q: form.q.value.trim() }, false); }, 250));
  form.addEventListener('change', e => {
    const k = e.target.name;
    if (KEYS.includes(k)) set({ [k]: [...form.querySelectorAll(`[name=${k}]:checked`)].map(c => c.value) });
    if (k === 'sort') set({ sort: e.target.value });
  });
  // act picker: suggestions are filled in as you type, the value is matched back to an act
  const nameOf = a => a[2] ? `${a[1]} – ${a[2]}` : a[1];
  let offered = new Map();
  actInput.addEventListener('input', () => {
    const picked = offered.get(actInput.value);
    if (picked) { actInput.value = ''; actList.innerHTML = ''; return set({ act: picked }); }
    const words = fold(actInput.value).split(' ').filter(Boolean);
    offered = new Map();
    if (words.length) for (let i = 0; i < acts.length && offered.size < 12; i++) {
      if (words.every(w => actText[i].includes(w))) offered.set(nameOf(acts[i]), acts[i][0]);
    }
    actList.innerHTML = [...offered.keys()].map(v => `<option value="${esc(v)}">`).join('');
  });
  actInput.addEventListener('keydown', e => {
    if (e.key !== 'Enter') return;
    e.preventDefault();
    const [first] = offered.values();
    if (first) { actInput.value = ''; set({ act: first }); }
  });
  main.addEventListener('click', e => {
    const b = e.target.closest('[data-clear]');
    if (b) { set({ [b.dataset.clear]: '' }); actInput.focus(); }
    if (e.target.closest('.reset')) { form.q.value = ''; set({ q: '', act: '', broken: '', family: [], basis: [], severity: [], context: [] }); form.q.focus(); }
    const part = e.target.closest('[data-part]');
    if (part && plain(e)) { e.preventDefault(); set({ part: part.dataset.part, severity: [], context: [] }); }
    const p = e.target.closest('[data-page]');
    if (p && plain(e)) { e.preventDefault(); set({ page: +p.dataset.page }); status.focus(); status.scrollIntoView(); }
  });
  addEventListener('popstate', () => { state = read(); form.q.value = state.q; syncLang(); show(); });
  state = read(); form.q.value = state.q;
  show();
}

// --- one fault --------------------------------------------------------------------------------
async function faultPage(main) {
  const id = params().get('id'), body = $('#record', main);
  if (!id) { body.innerHTML = `<h1>${esc(S.not_found)}</h1><p class="note">${esc(S.no_id)}</p>`; return; }
  let f;
  try { f = (await get(`d/${fnv(id) % +main.dataset.shards}.json`))[id]; }
  catch (e) { return fail(body, e); }
  if (!f) { body.innerHTML = `<h1>${esc(S.not_found)}</h1><p class="note">${esc(fill(S.no_fault, { x: id }))}</p>`; return; }
  const li = LANG === 'cs' ? 0 : 1;
  document.title = `${f.label}, ${f.act[1]} – ${S.site}`;
  const actLink = a => `<span lang="cs"><a href="${esc(url('act', { act: a[0] }))}">${esc(a[1])}</a>${a[2] ? ' ' + esc(a[2]) : ''}</span>`;
  const facts = [
    [S.d_act, actLink(f.act)],
    [S.d_place, `<span lang="cs">${esc(f.label)}</span>`],
    f.basis !== 'reading' && (f.target || f.tact) ? [S.d_target, [f.target ? `<span lang="cs">${esc(f.target)}</span>` : '', f.tact && (f.tact[0] !== f.act[0] || !f.target) ? (f.tact[3] ? actLink(f.tact) : `<span lang="cs">${esc(f.tact[1])} ${esc(f.tact[2])}</span>`) : ''].filter(Boolean).join('<br>')] : null,
    !f.broke && (f.basis === 'reading' || !['reference', 'outdated'].includes(f.family)) ? null : [S.d_broken, f.broke ? `<span lang="cs"><a href="${esc(url('faults', { broken: f.broke[0] }))}">${esc(f.broke[1])}</a> ${esc(f.broke[2])}</span>${f.broken_on ? `<br>${esc(fill(S.effective, { x: date(f.broken_on) }))}` : ''}` : esc(S.unknown_break)],
    [S.d_severity, esc(S.severity[f.severity])], [S.d_family, esc(S.family[f.family])], [S.d_context, esc(S.context[f.context])],
    f.status ? [S.d_status, esc(S.status[f.status] || f.status)] : null,
    f.lean ? [S.d_lean, `<code>${esc(f.lean).replace(/([._])/g, '$1<wbr>')}</code> <button type="button" class="copy" data-copy="${esc(f.lean)}">${esc(S.copy)}</button>`] : null,
    [S.d_id, `<code>${esc(id)}</code>`],
  ].filter(Boolean);
  body.innerHTML = `<header class="record-head"><p class="kind">${esc(f.kind[li])}</p>` +
    `<h1 lang="cs">${esc(f.label)}</h1><p class="lead-act" lang="cs">${esc(f.act[1])}${f.act[2] ? ', ' + esc(f.act[2]) : ''}</p></header>` +
    `<section aria-labelledby="h-e"><h2 id="h-e">${esc(S.d_explain)}</h2><p class="explain">${esc(f.explain[li])}</p>` +
    (f.no_case_law ? `<p class="warn">${esc(S.no_case_law)}</p>` : '') + `</section>` +
    (f.effect ? `<section aria-labelledby="h-x"><h2 id="h-x">${esc(S.d_effect)}</h2><p>${esc(f.effect[li])}</p></section>` : '') +
    `<section aria-labelledby="h-q"><h2 id="h-q">${esc(S.d_quote)}</h2><blockquote class="big" lang="cs"><p>${quote(f.quote)}</p></blockquote>` +
    (f.quote[1] ? '' : `<p class="small">${esc(S.no_mark)}</p>`) +
    `<p><a class="button" href="${esc(f.url)}" rel="noopener">${esc(S.source)}</a></p></section>` +
    (f.evidence ? `<section aria-labelledby="h-d"><h2 id="h-d">${esc(S.d_evidence)}</h2><ol class="places">${f.evidence.map(([type, name, href, text, ...shows]) =>
      `<li><p class="place">${esc(S.evidence[type])}: ${href ? `<a href="${esc(href)}" rel="noopener">${esc(name)}</a>` : esc(name)}</p><blockquote lang="cs"><p>${law(text)}</p></blockquote><p>${esc(shows[li])}</p></li>`).join('')}</ol></section>` +
      `<section aria-labelledby="h-g"><h2 id="h-g">${esc(S.d_against)}</h2>${LANG === 'en' ? `<p class="small">${esc(S.against_lang)}</p>` : ''}<p lang="cs">${law(f.against)}</p><p>${esc(S.case_law[f.case_law])}</p></section>` : '') +
    (f.fix ? `<section aria-labelledby="h-o"><h2 id="h-o">${esc(S.d_fix)}</h2><p lang="cs">${esc(f.fix[0])}${f.fix[1] ? ', ' + esc(date(f.fix[1])) : ''}. ${esc(f.fix[2])}</p></section>` : '') +
    // The first quote alone is already marked in the text above; several places are worth seeing side by side.
    ((f.quotes || []).length > 1 ? `<section aria-labelledby="h-c"><h2 id="h-c">${esc(S.d_quotes)}</h2><ol class="places" lang="cs">${f.quotes.map(quotedPlace).join('')}</ol></section>` : '') +
    (f.second ? `<section aria-labelledby="h-s"><h2 id="h-s">${esc(S.d_second)}</h2>${LANG !== f.second_lang && LANG === 'en' ? `<p class="small">${esc(S.second_lang)}</p>` : ''}<p lang="${f.second_lang}">${law(f.second)}</p></section>` : '') +
    `<section aria-labelledby="h-b"><h2 id="h-b">${esc(S.d_basis)}</h2><p>${basisMark(f.basis)}</p><p>${esc(S.basis_long[f.basis])}</p></section>` +
    `<section aria-labelledby="h-f" class="facts"><h2 id="h-f">${esc(S.d_facts)}</h2><dl>${facts.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join('')}</dl></section>` +
    (html.dataset.repo ? `<p class="report"><a href="${esc(`${html.dataset.repo}/issues/new?template=nalez.yml&title=${encodeURIComponent(`${f.act[1]}, ${f.label}`)}&nalez=${encodeURIComponent(id)}`)}" rel="noopener">${esc(S.report)}</a></p>` : '');
  // Came from a list: go back to it as it was, with its search, filters and page.
  const back = $('.back a', main), from = document.referrer && new URL(document.referrer);
  if (from && from.origin === location.origin && [S.pages.faults, S.pages.acts, S.pages.act].some(p => from.pathname.endsWith('/' + p) || from.pathname.endsWith('/' + p + 'index.html'))) {
    back.href = from.href; back.textContent = S.back_list;
    back.addEventListener('click', e => { if (plain(e) && history.length > 1) { e.preventDefault(); history.back(); } });
  }
  body.addEventListener('click', async e => {
    const b = e.target.closest('[data-copy]');
    if (!b) return;
    try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = S.copied; } catch { getSelection().selectAllChildren(b.previousElementSibling); }
  });
}

// --- acts list --------------------------------------------------------------------------------
async function actsPage(main) {
  const form = $('form', main), tbody = $('tbody', main), status = $('[role=status]', main), nav = $('.pager', main), size = 50;
  let acts, state;
  try { acts = await get('acts.json'); } catch (e) { status.textContent = ''; return fail($('.table', main), e); }
  const text = acts.map(a => fold(a[1] + ' ' + a[2] + ' ' + a[9]));
  const by = { '': (a, b) => acts[b][5] - acts[a][5] || acts[b][4] - acts[a][4] || a - b, refs: (a, b) => acts[b][4] - acts[a][4], provs: (a, b) => acts[b][3] - acts[a][3], newest: (a, b) => b - a, oldest: (a, b) => a - b };
  const read = () => { const p = params(); return { q: p.get('q') || '', sort: by[p.get('sort')] ? p.get('sort') : '', only: p.get('only') === 'faults' ? 'faults' : '', read: p.get('read') === '1' ? '1' : '', page: Math.max(1, parseInt(p.get('page')) || 1) }; };
  const write = o => ({ ...o, page: o.page > 1 ? o.page : '' });
  const set = (change, push = true) => { state = { ...state, page: 1, ...change }; go(write(state), push); show(); };
  function show() {
    const o = state, words = matcher(o.q);
    if (document.activeElement !== form.q) form.q.value = o.q;
    form.sort.value = o.sort; form.only.checked = !!o.only; form.read.checked = !!o.read;
    const found = [];
    for (let i = 0; i < acts.length; i++) if ((!o.only || acts[i][5]) && (!o.read || acts[i][7] === 3) && words.every(w => w(text[i]))) found.push(i);
    found.sort(by[o.sort]);
    const pages = Math.max(1, Math.ceil(found.length / size)), page = Math.min(o.page, pages);
    tbody.innerHTML = found.slice((page - 1) * size, page * size).map(i => {
      const [key, cit, title, provs, refs, faults, role, read, judged] = acts[i];
      const cell = (label, v) => `<td data-label="${esc(label)}"${v ? '' : ' class="zero"'}>${num(v)}</td>`;
      return `<tr><th scope="row" lang="cs"><a href="${esc(url('act', { act: key }))}">${esc(cit)}</a> <span class="title">${esc(title)}</span>${role ? ` <span class="tag" lang="${LANG}">${esc(role === 1 ? S.a_amending : S.a_other)}</span>` : ''}</th>` +
        cell(S.a_provs, provs) + cell(S.a_refs, refs) + `<td data-label="${esc(S.c_read)}"${read === 3 ? '' : ' class="zero"'}>${esc(S['c_read_' + read])}</td>` +
        (faults || read < 3 || !judged ? cell(S.a_faults, faults) : `<td data-label="${esc(S.a_faults)}" class="zero">${esc(S.read_clean_tag)}</td>`) + '</tr>';
    }).join('') || `<tr><td colspan="5" class="note">${esc(S.none_acts)}</td></tr>`;
    status.textContent = count(found.length, 'act') + (pages > 1 ? `, ${fill(S.range, { a: num((page - 1) * size + 1), b: num(Math.min(page * size, found.length)), n: num(found.length) })}` : '');
    pager(nav, page, pages, p => location.pathname + query(write({ ...state, page: p })));
  }
  form.addEventListener('submit', e => { e.preventDefault(); set({ q: form.q.value.trim() }); });
  form.q.addEventListener('input', debounce(() => { if (form.q.value.trim() !== state.q) set({ q: form.q.value.trim() }, false); }, 120));
  form.addEventListener('change', e => {
    if (e.target.name === 'sort') set({ sort: e.target.value });
    if (e.target.name === 'read') set({ read: e.target.checked ? '1' : '' });
    if (e.target.name === 'only') set({ only: e.target.checked ? 'faults' : '' });
  });
  nav.addEventListener('click', e => {
    const p = e.target.closest('[data-page]');
    if (p && plain(e)) { e.preventDefault(); set({ page: +p.dataset.page }); status.focus(); status.scrollIntoView(); }
  });
  addEventListener('popstate', () => { state = read(); form.q.value = state.q; syncLang(); show(); });
  state = read(); form.q.value = state.q;
  show();
}

// What the two readers did with an act; a.read = [state, judged, candidates], see tools/build_web_data.py.
function readNote(a) {
  const [state, judged] = a.read, n = a.rows.filter(r => r[7] === 'reading').length;
  const text = state === 3 && !judged ? S.read_wait : state === 3 && n ? `${S.read_yes} ${fill(S.read_counts, { n: num(n) })}`
    : state === 3 ? `${a.rows.length ? S.read_yes : S.read_clean} ${S.read_clean_more}` : state === 2 ? S.read_part : state === 1 ? S.read_no : S.read_never;
  const doubts = a.doubts.map(([id, label]) => `<a lang="cs" href="${esc(url('doubtful'))}#${esc(id)}">${esc(label)}</a>`).join('; ');
  return `<p>${esc(text)}</p>` + (doubts ? `<p>${esc(S.a_doubts)} ${doubts}</p>` : '');
}

// --- one act ----------------------------------------------------------------------------------
async function actPage(main) {
  const key = params().get('act') || '', body = $('#record', main);
  let a;
  try { a = (await get(`a/${LANG}/${fnv(key) % +main.dataset.shards}.json`))[key]; }
  catch (e) { if (e.status !== 404) return fail(body, e); }
  if (!a) { body.innerHTML = `<h1>${esc(S.not_found)}</h1><p class="note">${esc(fill(S.no_act, { x: key }))}</p>`; return; }
  document.title = `${a.title}, ${a.citation} – ${S.site}`;
  const rows = a.rows, fam = {};
  for (const r of rows) fam[r[6]] = (fam[r[6]] || 0) + 1;
  const figure = (n, label) => `<div><dt>${esc(label)}</dt><dd>${num(n)}</dd></div>`;
  const caused = `<a href="${esc(url('faults', { broken: key }))}">${count(a.broke, 'fault')}</a>`;
  body.innerHTML = `<header class="record-head"><h1 lang="cs"${a.title.length > 70 ? ' class="long"' : ''}>${esc(a.title)}</h1><p class="lead-act" lang="cs">${esc(a.citation)}</p>` +
    `<p class="small">${a.status === 'in_force' ? (a.valid_from ? esc(fill(S.a_since, { x: date(a.valid_from) })) : '') : esc(S.a_not_in_force)}</p></header>` +
    `<dl class="figures">${figure(a.provs, S.a_provs)}${figure(a.refs, S.a_refs)}${figure(a.inrefs, S.a_inrefs)}${figure(rows.length, S.a_faults)}</dl>` +
    (a.broke ? `<p>${fill(esc(S.a_caused), { n: caused })}</p>` : '') +
    (a.url ? `<p><a class="button" href="${esc(a.url)}" rel="noopener">${esc(S.source)}</a></p>` : '') +
    `<section aria-labelledby="h-r"><h2 id="h-r">${esc(S.a_reading)}</h2>${readNote(a)}</section>` +
    `<section aria-labelledby="h-l"><h2 id="h-l">${esc(S.a_faults)}</h2>` +
    (rows.length ? `<p>${Object.entries(fam).map(([k, n]) => `${esc(S.family[k])} ${num(n)}`).join(', ')}. <a href="${esc(url('faults', { act: key }))}">${esc(S.a_filter)}</a></p>` : `<p>${esc(S.a_none)}</p>`) +
    `<p role="status" tabindex="-1" class="count"></p><ol class="faults own"></ol><nav class="pager" aria-label="${esc(S.pager)}"></nav></section>`;
  const list = $('.faults', body), nav = $('.pager', body), status = $('[role=status]', body), pages = Math.ceil(rows.length / PAGE);
  const show = () => {
    const page = Math.min(Math.max(1, parseInt(params().get('page')) || 1), pages || 1);
    list.innerHTML = rows.slice((page - 1) * PAGE, page * PAGE).map(r => faultItem(r, true)).join('');
    status.textContent = pages > 1 ? fill(S.range, { a: num((page - 1) * PAGE + 1), b: num(Math.min(page * PAGE, rows.length)), n: num(rows.length) }) : '';
    pager(nav, page, pages, p => location.pathname + query({ act: key, page: p > 1 ? p : '' }));
  };
  nav.addEventListener('click', e => {
    const p = e.target.closest('[data-page]');
    if (p && plain(e)) { e.preventDefault(); go({ act: key, page: +p.dataset.page > 1 ? p.dataset.page : '' }, true); show(); status.focus(); status.scrollIntoView(); }
  });
  addEventListener('popstate', () => { syncLang(); show(); });
  show();
}

// --- doubtful places --------------------------------------------------------------------------
// The page holds all of them; with JavaScript it shows a few at a time and can be searched.
function doubtfulPage(main) {
  const items = [...main.querySelectorAll('.fault')], texts = items.map(x => fold(x.textContent)), q = $('#q', main), more = $('.show-more', main), status = $('[role=status]', main);
  let limit = 20;
  function show() {
    const tests = matcher(q.value), hits = items.filter((x, i) => { x.hidden = true; return tests.every(t => t(texts[i])); });
    hits.slice(0, limit).forEach(x => { x.hidden = false; });
    more.hidden = hits.length <= limit;
    status.textContent = fill(S.shown_of, { a: num(Math.min(limit, hits.length)), n: num(hits.length) });
  }
  function reveal() {
    const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el && el.classList.contains('fault')) { limit = Math.max(limit, items.indexOf(el) + 1); q.value = ''; show(); el.scrollIntoView(); }
  }
  $('form', main).hidden = false;
  $('form', main).addEventListener('submit', e => e.preventDefault());
  q.addEventListener('input', debounce(() => { limit = 20; show(); }, 120));
  more.addEventListener('click', () => { const next = limit; limit += 20; show(); const a = items.filter(x => !x.hidden)[next]; a && $('a', a).focus(); });
  addEventListener('hashchange', reveal);
  show(); reveal();
}

// --- start ------------------------------------------------------------------------------------
const themeButton = $('#theme');
if (themeButton) {
  const order = ['auto', 'light', 'dark'], label = () => { themeButton.textContent = S['theme_' + (html.dataset.theme || 'auto')]; };
  themeButton.hidden = false;
  themeButton.addEventListener('click', () => {
    const next = order[(order.indexOf(html.dataset.theme || 'auto') + 1) % 3];
    if (next === 'auto') delete html.dataset.theme; else html.dataset.theme = next;
    try { next === 'auto' ? localStorage.removeItem('theme') : localStorage.setItem('theme', next); } catch { /* storage may be blocked */ }
    label();
  });
  label();
}
syncLang();
const main = $('main'), view = { faults: faultsPage, fault: faultPage, acts: actsPage, act: actPage, doubtful: doubtfulPage }[main.dataset.view];
if (view) view(main);
