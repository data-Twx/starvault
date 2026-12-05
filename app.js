/* Client StarVault : navigation, filtres, favoris et carte céleste. */
(() => {
  'use strict';
  const PAGE = 36;
  const $ = (selector) => document.querySelector(selector);
  const grid = $('#grid');
  const state = { theme: '', offset: 0, total: 0, reqId: 0, query: '', lang: '', sort: 'stars', favOnly: false, loading: false };
  const favKey = 'sv-favs';
  let favorites = new Set();
  try { favorites = new Set(JSON.parse(localStorage.getItem(favKey) || '[]').map(String)); } catch (_) { favorites = new Set(); }
  let skyRepos = [];
  let pointer = { x: -1000, y: -1000 };
  const colors = { JavaScript: '#f1e05a', TypeScript: '#3178c6', Python: '#3572a5', Rust: '#dea584', Go: '#00add8', Java: '#b07219', 'C++': '#f34b7d', HTML: '#e34c26', CSS: '#563d7c', Shell: '#89e051', Ruby: '#701516', PHP: '#4f5d95' };
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  async function getJSON(url) { const response = await fetch(url, { headers: { Accept: 'application/json' } }); if (!response.ok) throw new Error(`HTTP ${response.status}`); return response.json(); }
  function highlight(text) {
    const terms = state.query.trim().split(/\s+/).filter(Boolean).slice(0, 8);
    let safe = esc(text);
    for (const term of terms) { const re = new RegExp(`(${term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'ig'); safe = safe.replace(re, '<mark>$1</mark>'); }
    return safe;
  }
  function card(repo, index) {
    const topics = Array.isArray(repo.topics) ? repo.topics.slice(0, 4) : [];
    const language = repo.language || 'Inconnu';
    const owner = repo.owner || (repo.full_name || '').split('/')[0];
    const avatar = repo.avatar ? `<img class="avatar" src="${esc(repo.avatar)}" alt="" loading="lazy">` : '<span class="avatar"></span>';
    const gain = Number(repo.stars_gain || 0);
    return `<article class="repo-card" style="animation-delay:${Math.min(index % PAGE, 12) * 25}ms"><div class="card-top">${avatar}<div class="repo-title-wrap"><a class="repo-title" href="${esc(repo.url)}" target="_blank" rel="noopener noreferrer">${highlight(repo.full_name)}</a><span class="repo-owner">${esc(owner)}</span></div><button class="fav-button ${favorites.has(String(repo.id)) ? 'is-fav' : ''}" type="button" data-fav="${esc(repo.id)}" aria-label="${favorites.has(String(repo.id)) ? 'Retirer des favoris' : 'Ajouter aux favoris'}">♥</button></div><p class="repo-description">${highlight(repo.description || 'Aucune description renseignée.')}</p><div class="topic-list">${topics.map((topic) => `<span class="topic">${esc(topic)}</span>`).join('')}</div><div class="card-bottom"><span class="stat star">${Number(repo.stars || 0).toLocaleString('fr-FR')}</span>${gain > 0 ? `<span class="gain">+${gain.toLocaleString('fr-FR')}</span>` : ''}<span class="language"><i class="lang-dot" style="background:${colors[language] || 'var(--blue)'}"></i>${esc(language)}</span></div><div class="card-theme">${esc(repo.theme || '📦 Divers')}</div></article>`;
  }
  function params() {
    const p = new URLSearchParams({ limit: String(PAGE), offset: String(state.offset), sort: state.sort });
    if (state.theme) p.set('theme', state.theme);
    if (state.lang) p.set('lang', state.lang);
    if (state.query) p.set('q', state.query);
    if (state.favOnly) p.set('ids', [...favorites].join(','));
    return p;
  }
  async function loadRepos(reset = true) {
    if (state.loading) return;
    if (reset) { state.offset = 0; state.reqId += 1; grid.innerHTML = '<div class="loading">Les télescopes se règlent…</div>'; }
    const reqId = state.reqId;
    state.loading = true;
    try {
      const data = await getJSON(`/api/repos?${params()}`);
      if (reqId !== state.reqId) return;
      state.total = data.total;
      const html = data.items.map((repo, i) => card(repo, state.offset + i)).join('');
      if (reset) grid.innerHTML = html || '<div class="empty">Aucun dépôt ne correspond à cette orbite.</div>'; else grid.insertAdjacentHTML('beforeend', html);
      state.offset += data.items.length;
      $('#count').textContent = `${state.total.toLocaleString('fr-FR')} dépôt${state.total === 1 ? '' : 's'} remarquables`;
      $('#more').hidden = state.offset >= state.total;
    } catch (error) {
      if (reqId === state.reqId) grid.innerHTML = '<div class="empty">Connexion à l’API impossible. Vérifiez le service puis réessayez.</div>';
    } finally { state.loading = false; }
  }
  async function initMeta() {
    try {
      const data = await getJSON('/api/meta');
      const updated = data.last_update ? new Date(data.last_update).toLocaleString('fr-FR', { dateStyle: 'medium', timeStyle: 'short' }) : 'En attente de la première collecte';
      $('#meta').textContent = `${Number(data.total).toLocaleString('fr-FR')} dépôts · MAJ ${updated}`;
      const tabs = $('#tabs');
      for (const item of data.themes) {
        const button = document.createElement('button'); button.type = 'button'; button.className = 'tab'; button.dataset.themeFilter = item.theme; button.textContent = `${item.theme} · ${item.count}`; tabs.append(button);
      }
      const select = $('#lang');
      for (const language of data.languages) { const option = document.createElement('option'); option.value = language; option.textContent = language; select.append(option); }
    } catch (_) { $('#meta').textContent = 'API momentanément indisponible'; }
  }
  async function initShooting() {
    try {
      const data = await getJSON('/api/shooting-stars');
      const el = $('#shootingList');
      el.innerHTML = data.items.length ? data.items.map((repo) => `<a class="shooting-chip" href="${esc(repo.url)}" target="_blank" rel="noopener noreferrer">${esc(repo.full_name)}<b>+${Number(repo.stars_gain).toLocaleString('fr-FR')}</b></a>`).join('') : '<span class="quiet">Les accélérations apparaîtront après la prochaine collecte.</span>';
    } catch (_) { $('#shootingList').innerHTML = '<span class="quiet">Radar momentanément indisponible.</span>'; }
  }
  function saveFavorites() { localStorage.setItem(favKey, JSON.stringify([...favorites])); }
  $('#grid').addEventListener('click', (event) => {
    const button = event.target.closest('[data-fav]'); if (!button) return;
    const id = String(button.dataset.fav);
    if (favorites.has(id)) favorites.delete(id); else favorites.add(id);
    saveFavorites();
    if (state.favOnly) loadRepos(true); else { button.classList.toggle('is-fav', favorites.has(id)); button.setAttribute('aria-label', favorites.has(id) ? 'Retirer des favoris' : 'Ajouter aux favoris'); }
  });
  $('#tabs').addEventListener('click', (event) => {
    const button = event.target.closest('[data-theme-filter]'); if (!button) return;
    state.theme = button.dataset.themeFilter;
    document.querySelectorAll('.tab').forEach((tab) => tab.classList.toggle('active', tab === button));
    loadRepos(true);
  });
  let debounce;
  $('#search').addEventListener('input', (event) => { clearTimeout(debounce); state.query = event.target.value.trim(); debounce = setTimeout(() => loadRepos(true), 250); });
  $('#lang').addEventListener('change', (event) => { state.lang = event.target.value; loadRepos(true); });
  $('#sort').addEventListener('change', (event) => { state.sort = event.target.value; loadRepos(true); });
  $('#favOnly').addEventListener('change', (event) => { state.favOnly = event.target.checked; loadRepos(true); });
  $('#more').addEventListener('click', () => loadRepos(false));
  $('#random').addEventListener('click', async () => { try { const repo = await getJSON('/api/random'); window.open(repo.url, '_blank', 'noopener,noreferrer'); } catch (_) { $('#meta').textContent = 'Ajoutez des données avec une mise à jour GitHub.'; } });
  const root = document.documentElement;
  const savedTheme = localStorage.getItem('sv-theme'); if (savedTheme === 'light' || savedTheme === 'dark') root.dataset.theme = savedTheme;
  $('#themeToggle').addEventListener('click', () => { root.dataset.theme = root.dataset.theme === 'light' ? 'dark' : 'light'; localStorage.setItem('sv-theme', root.dataset.theme); });
  document.addEventListener('keydown', (event) => { if (event.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) { event.preventDefault(); $('#search').focus(); } });
  const canvas = $('#sky'); const ctx = canvas.getContext('2d');
  function resizeCanvas() { const dpr = Math.min(window.devicePixelRatio || 1, 2); canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  window.addEventListener('resize', resizeCanvas); window.addEventListener('pointermove', (event) => { pointer = { x: event.clientX, y: event.clientY }; }); resizeCanvas();
  async function initSky() { try { const data = await getJSON('/api/sky'); skyRepos = data.items; } catch (_) { skyRepos = []; } }
  function drawSky(time) {
    const width = innerWidth, height = innerHeight; ctx.clearRect(0, 0, width, height);
    for (let i = 0; i < 90; i += 1) {
      const x = ((i * 137.5) % width), y = ((i * 79.3) % height), radius = .55 + (i % 4) * .26, alpha = .15 + .3 * (Math.sin(time / 900 + i) + 1) / 2;
      ctx.beginPath(); ctx.arc(x, y, radius, 0, Math.PI * 2); ctx.fillStyle = `rgba(202,231,218,${alpha})`; ctx.fill();
    }
    if (skyRepos.length) {
      const nearest = skyRepos.reduce((best, repo, i) => { const x = ((i * 137.5) % width), y = ((i * 79.3) % height), d = (x - pointer.x) ** 2 + (y - pointer.y) ** 2; return d < best.d ? { d, x, y, repo } : best; }, { d: 24 ** 2 });
      if (nearest.repo) { ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--gold'); ctx.font = '11px monospace'; ctx.fillText(nearest.repo.full_name, nearest.x + 12, nearest.y - 9); }
    }
    requestAnimationFrame(drawSky);
  }
  requestAnimationFrame(drawSky);
  initMeta(); initShooting(); initSky(); loadRepos(true);
})();
