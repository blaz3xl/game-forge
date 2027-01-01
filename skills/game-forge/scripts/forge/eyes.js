// What a page of one of the two services shows, as facts. It is given S (what to look for, and the order that was sent) and WHAT (to look,
// or the one thing to press). The names of a page's parts change every few months, so the conversation is found by our own words: the
// message is the block that holds the order, and the answer is what comes after it. Side lists and headings, where the titles of other
// chats are, are stepped over; cookies and storage are not touched. It presses two things only: the temporary chat and send.
((S, WHAT) => {
  if (location.origin !== S.origin) return { away: true };
  const seen = (e) => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && c.display !== 'none'; };
  const all = (css, root = document) => [...root.querySelectorAll(css)].filter(seen);
  const name = (e) => ((e.getAttribute('aria-label') || '') + ' ' + (e.innerText || '')).replace(/\s+/g, ' ').trim();
  const like = (source) => new RegExp(source, 'i');
  const says = (e, source) => [e.getAttribute('aria-label') || '', (e.innerText || '').replace(/\s+/g, ' ').trim()].some((t) => like(source).test(t));
  const buttons = () => all('button, [role=button], [role=switch]');
  const pick = (css, label) => all(css)[0] || (label && buttons().find((b) => says(b, label))) || null;  // labels only as a second way
  const editors = () => { const own = all(S.editor); if (own.length) return own; const any = all('[contenteditable=true], textarea'); return any.length === 1 ? any : []; };
  const editor = editors()[0] || null;
  const stop = pick(S.stop, S.stopLabel), temp = pick(S.temp || 'x-none', S.tempLabel);
  const send = () => { const b = pick(S.send, S.sendLabel); return b && b !== stop ? b : null; };
  const on = (b) => !!b && (['aria-pressed', 'aria-checked'].some((a) => b.getAttribute(a) === 'true') || like('^(turn off|disable|deactivate|exit|leave|desactivar|salir)').test(name(b)) || /(^|[\s_-])(temp-chat-on|active|selected|checked)(\s|$)/.test(b.className || ''));
  const off = (b) => b.disabled || b.getAttribute('aria-disabled') === 'true';

  if (WHAT === 'send' || WHAT === 'temporary') {
    const b = WHAT === 'send' ? send() : temp; if (!b) return { did: 'missing' };
    const link = b.closest('a'), all_ = [name(b), b.getAttribute('data-testid'), b.getAttribute('data-test-id'), link && link.href, link && name(link)].join(' ');
    if (link || like(S.buy).test(all_)) return { did: 'money' };              // nothing that leads to a plan, credits or a payment
    if (off(b)) return { did: 'off' };
    b.scrollIntoView({ block: 'nearest' });
    const r = b.getBoundingClientRect(), top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    if (!top || !(b.contains(top) || top.contains(b))) return { did: 'covered' };
    b.click(); return { did: 'pressed' };
  }
  if (WHAT === 'focus') { if (!editor) return { did: 'missing' }; editor.focus(); return { did: 'pressed' }; }

  // --- the conversation, without the side lists
  const SIDE = 'nav, aside, header, [role=navigation], [role=complementary], [role=banner], [role=search]', HEADING = 'h1, h2, h3, h4, h5, h6, [role=heading]';
  const SKIP = 'script, style, noscript, template, svg, textarea, select, [contenteditable=true]';
  const column = (e) => {                                                     // a side list without a name: tall, narrow and against an edge
    if (e.contains(editor)) return false;
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height >= innerHeight * .6 && r.width <= Math.min(440, innerWidth * .4) && r.top <= innerHeight * .2 && (r.left <= 1 || r.right >= innerWidth - 1);
  };
  const aside = (e) => { for (let n = e; n && n !== document.body; n = n.parentElement) if (n.matches(SIDE) || column(n)) return true; return false; };
  const words = [];                                                           // every piece of text that is seen: {node, block}
  const range = document.createRange();
  const walk = (e, block) => {
    if (e.matches(SKIP) || e.matches(SIDE) || column(e)) return;
    const c = getComputedStyle(e); if (c.display === 'none') return;
    if (!/^(inline|contents)/.test(c.display)) block = e;
    for (const n of e.childNodes) {
      if (n.nodeType === 1) { if (n.tagName === 'BR') block = n; else walk(n, block); if (n.tagName !== 'BR' && !/^(inline|contents)/.test(getComputedStyle(n).display)) block = e; }
      else if (n.nodeType === 3 && n.data.trim() && c.visibility === 'visible') { range.selectNodeContents(n); if (range.getClientRects().length) words.push({ node: n, block }); }
    }
  };
  const bare = (t) => (t || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
  const order = bare(S.order), least = Math.min(order.length, 160);           // a page may fold a long message; a title is shorter than this
  const mine = () => {
    if (!order) return null;
    const known = all(S.user).filter((e) => bare(e.innerText).includes(order.slice(0, least)) && !aside(e)).pop(); if (known) return known;
    let text = ''; const from = words.map((w) => { const at = text.length; text += bare(w.node.data); return at; });
    const at = (i) => { let k = 0; while (k + 1 < from.length && from[k + 1] <= i) k++; return k; };
    const title = (e) => e.closest(HEADING) || getComputedStyle(e).whiteSpace === 'nowrap' || getComputedStyle(e).textOverflow === 'ellipsis';
    for (const want of [order, order.slice(0, least)]) {
      for (let i = text.indexOf(want); i >= 0; i = text.indexOf(want, i + 1)) {
        const first = words[at(i)].node, end = words[at(i + want.length - 1)].node; let e = first.parentElement;
        while (!e.contains(end)) e = e.parentElement;
        if (!title(first.parentElement) && !title(e)) return e;
      }
    }
    return null;
  };
  walk(document.body, document.body);
  const last = mine();
  const composer = (() => {                                                   // the box where one writes, with its buttons and small print
    if (!editor) return null;
    const form = editor.closest('form, fieldset'); if (form && !(last && form.contains(last))) return form;
    let e = editor;
    for (let p = e.parentElement; p && p !== document.body && !(last && p.contains(last)) && p.getBoundingClientRect().height <= Math.max(260, innerHeight * .35); p = p.parentElement) {
      if ([...p.querySelectorAll('img')].some((i) => i.getBoundingClientRect().width >= 160)) break;
      e = p;
    }
    return e;
  })();
  const after = (e) => !!last && !last.contains(e) && !(composer && composer.contains(e)) && !!(last.compareDocumentPosition(e) & 4);
  let said = '', block = null;
  for (const w of words) {
    if (!after(w.node) || w.node.parentElement.closest('button, [role=button]')) continue;
    said += (block && w.block !== block ? '\n' : '') + w.node.data.replace(/\s+/g, ' '); block = w.block;
  }

  const large = (e, w, h) => { const r = e.getBoundingClientRect(); return r.width >= w && r.height >= h; };
  const human = all('iframe[src*="challenges.cloudflare.com"], iframe[src*="hcaptcha.com"], iframe[src*="/recaptcha/"][src*="bframe"], .cf-turnstile, #challenge-form, #challenge-stage').some((e) => large(e, 120, 40)) || /^(just a moment|un momento)/i.test(document.title);
  const login = all('input[type=password]').length > 0 || all(S.login).length > 0 || all('button, a').some((b) => says(b, S.loginLabel));
  const windows = all('[role=dialog], [role=alertdialog], dialog[open]').filter((e) => large(e, 160, 80) && !(editor && e.contains(editor)));
  const told = [said, ...all('[role=alert], [role=status]').filter((e) => !(last && (last.contains(e) || e.contains(last))) && !aside(e)).map((e) => e.innerText || ''), ...windows.map((e) => e.innerText || '')].join('\n').replace(/[ \t]+/g, ' ');
  const phrase = (list, text) => {
    for (const w of list) { const m = like(w).exec(text); if (m) { const from = Math.max(text.lastIndexOf('\n', m.index), text.lastIndexOf('. ', m.index) + 1, 0); return text.slice(from, from + 300).split('\n').filter((x) => x.trim()).slice(0, 3).join(' ').trim().slice(0, 240); } }
    return null;
  };
  const images = [...document.images].filter((i) => seen(i) && i.currentSrc && !aside(i));
  const facts = (i) => ({ src: i.currentSrc, w: i.naturalWidth, h: i.naturalHeight, shown: Math.round(i.getBoundingClientRect().width), whole: i.complete && i.naturalWidth > 0 });
  const near = editor ? (editor.closest('form, input-area-v2, input-container, fieldset') || editor.parentElement.parentElement || document.body) : document.body;
  return {
    loaded: document.readyState === 'complete', login, human, limit: phrase(S.limit, told), refused: phrase(S.refused, said), window: windows.length > 0,
    editor: !!editor, text: editor ? (editor.value ?? editor.innerText ?? '') : '', send: !!send(), busy: !!stop || all('[role=progressbar], [aria-busy=true]').some(after),
    temporary: S.tempParam ? new URL(location.href).searchParams.get(S.tempParam) === 'true' : on(temp), temporaryButton: !!temp,
    files: document.querySelectorAll('input[type=file]').length, previews: [...near.querySelectorAll('img, [style*="background-image"]')].filter(seen).length, loading: all('[role=progressbar], mat-spinner', near).length,
    asked: !!last, said: said.replace(/\s+/g, ' ').trim().slice(-200), there: last ? [] : images.map((i) => i.currentSrc), pictures: images.filter(after).map(facts),
  };
})
