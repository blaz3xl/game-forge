// Yes and Again. The address of the page carries a key, the page a second one: an answer that lacks either is not taken.
const box = document.querySelector('.answer'), say = JSON.parse(document.querySelector('#say').textContent);
const ask = box.querySelector('.ask'), tell = box.querySelector('.tell'), done = box.querySelector('.done'), text = tell.querySelector('textarea'), wrong = tell.querySelector('.wrong'), send = tell.querySelector('.main');
let verdict = '';
const open = (v) => {
  verdict = v; ask.hidden = true; tell.hidden = false; wrong.hidden = true;
  tell.querySelector('label').textContent = v === 'again' ? say.what : say.what_yes;
  send.textContent = v === 'again' ? say.send_again : say.send_yes; text.focus({ preventScroll: true });
};
box.querySelector('[data-say=yes]').onclick = () => open('yes');
box.querySelector('[data-say=again]').onclick = () => open('again');
const back = () => { tell.hidden = true; ask.hidden = false; box.querySelector(`[data-say=${verdict}]`).focus({ preventScroll: true }); };
tell.querySelector('.back').onclick = back;
tell.onkeydown = (e) => { if (e.key === 'Escape') back(); };
text.oninput = () => { wrong.hidden = true; };
tell.onsubmit = async (e) => {
  e.preventDefault();
  const words = text.value.trim();
  if (verdict === 'again' && !words) { wrong.textContent = say.say_what; wrong.hidden = false; text.focus(); return; }
  send.disabled = true;
  try {
    const r = await fetch('answer', { method: 'POST', headers: { 'content-type': 'application/json', 'x-forge-key': box.dataset.key }, body: JSON.stringify({ page: box.dataset.page, verdict, words, auto: box.querySelector('#auto')?.checked }) });
    if (!r.ok) throw new Error(r.status);
    tell.hidden = true; done.hidden = false; done.textContent = verdict === 'again' ? say.done_again : say.done_yes; done.focus();
  } catch { send.disabled = false; wrong.textContent = say.failed; wrong.hidden = false; }
};
