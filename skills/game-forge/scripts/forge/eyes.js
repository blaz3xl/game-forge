// What a page of one of the two services shows, as facts. It is given S (what to look for) and WHAT (to look, or the one thing to press).
// It never reads the address of an account, other chats, cookies or storage; it presses two things only: the temporary chat and send.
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
  const users = all(S.user), last = users[users.length - 1];
  const after = (e) => last && !last.contains(e) && !(editor && e.contains(editor)) && !!(last.compareDocumentPosition(e) & 4);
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

  const large = (e, w, h) => { const r = e.getBoundingClientRect(); return r.width >= w && r.height >= h; };
  const human = all('iframe[src*="challenges.cloudflare.com"], iframe[src*="hcaptcha.com"], iframe[src*="/recaptcha/"][src*="bframe"], .cf-turnstile, #challenge-form, #challenge-stage').some((e) => large(e, 120, 40)) || /^(just a moment|un momento)/i.test(document.title);
  const login = all('input[type=password]').length > 0 || all(S.login).length > 0 || all('button, a').some((b) => says(b, S.loginLabel));
  const windows = all('[role=dialog], [role=alertdialog], dialog[open]').filter((e) => large(e, 160, 80) && !(editor && e.contains(editor)));
  const answers = [...document.querySelectorAll(S.answer)].filter((e) => seen(e) && after(e));
  const told = [...answers, ...all('[role=alert], [role=status]').filter((e) => !(last && last.contains(e))), ...windows].map((e) => e.innerText || '').join('\n').replace(/[ \t]+/g, ' ');
  let limit = null;
  for (const w of S.limit) { const m = like(w).exec(told); if (m) { const from = Math.max(told.lastIndexOf('\n', m.index), told.lastIndexOf('. ', m.index) + 1, 0); limit = told.slice(from, from + 300).split('\n').filter(Boolean).slice(0, 3).join(' ').trim().slice(0, 240); break; } }
  const pictures = [...document.images].filter((i) => after(i) && seen(i) && i.currentSrc && !users.some((u) => u.contains(i))).map((i) => ({ src: i.currentSrc, w: i.naturalWidth, h: i.naturalHeight, whole: i.complete && i.naturalWidth > 0 }));
  const near = editor ? (editor.closest('form, input-area-v2, input-container, fieldset') || editor.parentElement.parentElement || document.body) : document.body;
  return {
    loaded: document.readyState === 'complete', login, human, limit, window: windows.length > 0,
    editor: !!editor, text: editor ? (editor.value ?? editor.innerText ?? '') : '', send: !!send(), busy: !!stop || answers.some((a) => a.querySelector('[role=progressbar], [aria-busy=true]')),
    temporary: S.tempParam ? new URL(location.href).searchParams.get(S.tempParam) === 'true' : on(temp), temporaryButton: !!temp,
    files: document.querySelectorAll('input[type=file]').length, previews: [...near.querySelectorAll('img, [style*="background-image"]')].filter(seen).length, loading: all('[role=progressbar], mat-spinner', near).length,
    asked: users.length, said: answers.map((e) => e.innerText || '').join(' ').replace(/\s+/g, ' ').trim().slice(-200), pictures,
  };
})
