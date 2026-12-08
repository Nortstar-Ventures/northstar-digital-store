// Northstar Digital Store: menu, search/filter, gallery, outbound-click tracking. No cookies, no personal data.
{
  const menu = document.querySelector('.menu');
  const nav = document.getElementById('nav');
  if (menu && nav) menu.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    menu.setAttribute('aria-expanded', String(open));
  });

  // search + filters (home page)
  const q = document.getElementById('q');
  if (q) {
    const cards = [...document.querySelectorAll('#shop .card')];
    const chips = [...document.querySelectorAll('.chip')];
    const pr = document.getElementById('pr');
    const avail = document.getElementById('avail');
    const count = document.getElementById('count');
    const empty = document.getElementById('empty');
    let cat = 'all';
    const apply = () => {
      const term = q.value.trim().toLowerCase();
      const max = pr.value;
      let shown = 0;
      for (const c of cards) {
        const p = parseFloat(c.dataset.price);
        const okPrice = max === 'all' || (max === '10' && p < 10) || (max === '20' && p >= 10 && p < 20) || (max === '999' && p >= 20);
        const ok = (cat === 'all' || c.dataset.cat === cat) && c.dataset.title.includes(term) && okPrice &&
          (!avail.checked || c.dataset.status === 'live');
        c.hidden = !ok;
        if (ok) shown++;
      }
      count.textContent = `${shown} product${shown === 1 ? '' : 's'}`;
      empty.hidden = shown > 0;
    };
    chips.forEach(ch => ch.addEventListener('click', () => {
      chips.forEach(x => x.classList.toggle('on', x === ch));
      cat = ch.dataset.f;
      apply();
    }));
    q.addEventListener('input', apply);
    pr.addEventListener('change', apply);
    avail.addEventListener('change', apply);
    apply();
  }

  // product gallery
  const main = document.getElementById('main-img');
  document.querySelectorAll('.thumbs button').forEach((b, i, all) => {
    if (i === 0) b.classList.add('on');
    b.addEventListener('click', () => {
      main.src = b.dataset.src;
      all.forEach(x => x.classList.toggle('on', x === b));
    });
  });

  // outbound clicks (counts clicks, NOT purchases). Uses Vercel Web Analytics custom events when available.
  document.querySelectorAll('[data-out]').forEach(a => a.addEventListener('click', () => {
    try { window.va && window.va('event', { name: 'outbound_click', data: { marketplace: a.dataset.out, product: a.dataset.pid } }); } catch (e) {}
  }));
}
