// The choice holds from the moment it is pressed, and stays if the window is closed without an answer.
{
  const how = document.querySelector('.how'), told = how?.querySelector('p');
  how?.addEventListener('change', async () => {
    const auto = how.querySelector('#auto').checked; let kept = false;
    try { kept = (await fetch('how', { method: 'POST', headers: { 'content-type': 'application/json', 'x-forge-key': how.closest('[data-key]')?.dataset.key ?? '' }, body: JSON.stringify({ auto }) })).ok; } catch { /* it goes with the answer */ }
    told.textContent = kept ? how.dataset[auto ? 'auto' : 'steps'] : '';
  });
}
