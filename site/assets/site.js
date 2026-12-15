// Address of the app in production, written in at publish time from the
// repository variable APP_URL. Empty until the app is open to the public:
// the "open the editor" buttons then say that it is coming soon.
const APP_URL = '';

const soon = document.getElementById('app-soon');
for (const link of document.querySelectorAll('[data-app-link]')) {
  // Some buttons go to a page of the app, like the sign-up.
  if (APP_URL) {
    link.href = APP_URL.replace(/\/?$/, '/') + (link.dataset.appPath ?? '');
    // The app is another site: it opens in a new tab and the landing stays where it was.
    link.target = '_blank';
    link.rel = 'noopener';
  }
  else
    link.addEventListener('click', (event) => {
      event.preventDefault();
      soon.showModal();
    });
}
// A click on the backdrop closes it, like the button.
soon.addEventListener('click', (event) => event.target === soon && soon.close());

// Address of the app's API, written in at publish time from the repository
// variable API_URL. The launch offer is read from there: its section shows
// only while the app says the offer is on, with the app's own figures.
const API_URL = '';
const DEV_API_URL = 'http://localhost:4332';

const api = API_URL || (['localhost', '127.0.0.1'].includes(location.hostname) ? DEV_API_URL : '');
if (api) {
  fetch(`${api.replace(/\/$/, '')}/promo`)
    .then((response) => (response.ok ? response.json() : { active: false }))
    .then((offer) => {
      if (!offer.active) return;
      const figures = { ...offer.founders, ...offer.referral };
      for (const el of document.querySelectorAll('[data-offer-text]')) {
        el.textContent = el.dataset.offerText.replace(/\{(\w+)\}/g, (_, name) => figures[name] ?? '');
      }
      // Lines of the offer that hold only when the app says so: the founders' t-shirt, the
      // limits of the founders' plan (none to tell when the plan has none),
      // and the note on the free months, which is for when invitations are on (`active`).
      for (const el of document.querySelectorAll('[data-offer-if]')) el.hidden = !figures[el.dataset.offerIf];
      const bar = document.querySelector('[data-offer-bar]');
      bar.style.width = `${figures.seats ? Math.round((figures.taken / figures.seats) * 100) : 100}%`;
      // Invitations start when the founder seats are all taken: the app says when.
      const part = offer.referral.active ? 'referral' : 'founders';
      document.querySelector(`[data-offer-part="${part}"]`).hidden = false;
      // While founder seats are left the plans that are bought are not on sale: whoever signs up
      // is a founder. Their cards stay to be read, without the button; the one asked by writing stays as it is.
      if (part === 'founders') {
        for (const card of document.querySelectorAll('[data-plan-sold]')) {
          card.classList.add('off');
          card.querySelector('.actions').hidden = true;
          card.querySelector('[data-plan-wait]').hidden = false;
        }
      }
      for (const el of document.querySelectorAll('[data-offer]')) el.hidden = false;
    })
    // The app not answering is not the visitor's problem: the page stays as it is, without the offer.
    .catch(() => undefined);
}

// "What you get": pointing at a document of the list, or reaching it with the
// keyboard, shows its picture beside. A tap does the same on a touch screen.
const outputs = [...document.querySelectorAll('[data-output]')];
const pictures = [...document.querySelectorAll('[data-output-image]')];
const pictureTitle = document.querySelector('[data-output-title]');
const showOutput = (button) => {
  for (const other of outputs) other.setAttribute('aria-pressed', String(other === button));
  for (const picture of pictures) picture.hidden = picture.dataset.outputImage !== button.dataset.output;
  pictureTitle.textContent = button.querySelector('h3').textContent;
};
for (const button of outputs) {
  for (const event of ['pointerenter', 'focus', 'click']) button.addEventListener(event, () => showOutput(button));
}

const root = document.documentElement;
const toggle = document.getElementById('theme-toggle');
const label = () => (root.dataset.theme === 'dark' ? toggle.dataset.toLight : toggle.dataset.toDark);

toggle.title = label();
toggle.setAttribute('aria-label', label());
toggle.addEventListener('click', () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  try {
    localStorage.setItem('tad.theme', root.dataset.theme);
  } catch {
    // Storage blocked: the choice lasts for this visit only.
  }
  toggle.title = label();
  toggle.setAttribute('aria-label', label());
});

// The headline rotates the claims with a decode effect: every letter flickers
// through random glyphs, then settles from left to right. With
// prefers-reduced-motion the text simply changes.
const claim = document.getElementById('claim');
const claims = JSON.parse(claim?.dataset.claims ?? '[]');
if (claims.length > 1) {
  const HOLD_MS = 8000; // time a complete claim stays still, counted from when it has settled
  const STEP_MS = 60; // one frame of the effect
  const SETTLE_EVERY = 3; // frames between one letter settling and the next
  const GLYPHS = 'ABCDEFGHKLMNPQRSTUVXYZ0123456789<>/|[]#+=-';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const glyph = () => `<span class="g">${GLYPHS[Math.floor(Math.random() * GLYPHS.length)].replace('<', '&lt;')}</span>`;
  const blank = '<span class="g">&nbsp;</span>';
  const plain = (markup) => Object.assign(document.createElement('p'), { innerHTML: markup }).textContent;

  // The tallest claim sets the height: the text changes, the layout does not.
  const reserve = () => {
    const shown = claim.innerHTML;
    claim.style.minHeight = '';
    let tallest = 0;
    for (const markup of claims) {
      claim.innerHTML = markup;
      tallest = Math.max(tallest, claim.offsetHeight);
    }
    claim.innerHTML = shown;
    claim.style.minHeight = `${tallest}px`;
  };

  // settled letters are fixed, the next `flicker` ones show a glyph, the rest are blank.
  const frame = (text, settled, flicker) =>
    [...text]
      .map((ch, i) => (ch === ' ' ? ' ' : i < settled ? ch.replace('&', '&amp;').replace('<', '&lt;') : i < settled + flicker ? glyph() : blank))
      .join('');

  const animate = (step) =>
    new Promise((done) => {
      const timer = setInterval(() => step() && (clearInterval(timer), done()), STEP_MS);
    });

  let index = 0;
  const next = async () => {
    const out = claim.textContent;
    index = (index + 1) % claims.length;
    const text = plain(claims[index]);
    if (!reduce) {
      let left = out.length;
      await animate(() => {
        left -= 1;
        claim.innerHTML = frame(out, 0, Math.max(left, 0));
        return left <= 0;
      });
      let frames = 0;
      await animate(() => {
        frames += 1;
        const settled = Math.floor(frames / SETTLE_EVERY);
        claim.innerHTML = frame(text, settled, 6);
        return settled >= text.length;
      });
    }
    claim.innerHTML = claims[index];
  };

  // The pause starts when the claim is complete, not when it began to appear.
  const hold = () =>
    setTimeout(async () => {
      if (!document.hidden) await next();
      hold();
    }, HOLD_MS);

  const start = () => {
    reserve();
    addEventListener('resize', reserve);
    hold();
  };
  // Measured with the real typeface, or the reserved height would be wrong.
  (document.fonts?.ready ?? Promise.resolve()).then(start);
}
