/* Core planner: deliberately a classic script so it runs from file:// without CORS/module restrictions. */
(() => {
  const data = window.TextilePlannerData;
  if (!data || !data.colors || !data.products || !data.patterns || !data.phaseData || !data.defaultState) return;
  const {colors, products, patterns, phaseData, defaultState} = data;
  const $ = id => document.getElementById(id);
  // Static HTML is the fallback; if a host embeds only part of the page, safely stop.
  if (!document.body || !$('product') || !$('pattern') || !$('phases')) return;
  let state = {...defaultState};
  const validSeasons = Object.keys(products);
  function normalizeState(candidate = {}) {
    const next = {...defaultState, ...candidate};
    if (!validSeasons.includes(next.season)) next.season = defaultState.season;
    const seasonProducts = products[next.season] || products[defaultState.season];
    if (!seasonProducts.some(p => p.id === next.product)) next.product = seasonProducts[0].id;
    if (typeof next.pattern !== 'string') next.pattern = '';
    if (!colors.some(c => c[0] === next.color)) next.color = defaultState.color;
    return next;
  }
  const current = () => products[state.season].find(p => p.id === state.product) || products[state.season][0];
  const el = (tag, text = '', cls = '') => { const x = document.createElement(tag); x.textContent = text; if (cls) x.className = cls; return x; };
  function save() { try { localStorage.setItem('textilePlanner', JSON.stringify(state)); $('saveState').textContent = 'در این مرورگر ذخیره شد.'; } catch { $('saveState').textContent = 'ذخیره‌سازی در این مرورگر در دسترس نیست.'; } }
  function render() {
    const p = current();
    document.querySelectorAll('[data-season]').forEach(b => { const active = b.dataset.season === state.season; b.classList.toggle('active', active); b.setAttribute('aria-pressed', active); });
    $('product').replaceChildren(...products[state.season].map(x => new Option(x.name, x.id))); $('product').value = p.id; $('productNote').textContent = p.note;
    const ps = patterns[p.kind] || patterns.common; if (!ps.includes(state.pattern)) state.pattern = ps[0];
    $('pattern').replaceChildren(...ps.map(x => new Option(x, x))); $('pattern').value = state.pattern;
    $('width').value = state.width; $('capacity').value = state.capacity; $('colorName').textContent = `رنگ انتخاب‌شده: ${state.color}`;
    $('swatches').replaceChildren(...colors.map(c => { const b = el('button', '', `swatch ${c[0] === state.color ? 'active' : ''}`); b.type = 'button'; b.dataset.color = c[0]; b.style.backgroundColor = c[1]; b.title = c[0]; b.setAttribute('aria-label', c[0]); return b; }));
    $('sumSeason').textContent = state.season === 'summer' ? 'تابستان' : 'زمستان'; $('sumProduct').textContent = p.name; $('sumColor').textContent = state.color; $('sumPattern').textContent = state.pattern;
    $('sumWidth').textContent = state.width ? `${state.width} سانتی‌متر` : 'وارد نشده'; $('sumCapacity').textContent = state.capacity ? `${state.capacity} کیلوگرم/روز` : 'وارد نشده';
    $('phases').replaceChildren(...phaseData[p.kind].map(x => { const d = el('div', '', `phase ${x.wet ? 'wet' : ''}`); d.append(el('h3', x.title), el('p', x.description)); const q = el('p'); q.append(el('b', 'ماشین‌های شاخص: '), x.machines); d.append(q); if (x.wet) d.append(el('span', 'فرآیند تر', 'tag')); return d; }));
    const infra = [['برق و کنترل','تابلو برق، PLC/کنترل خط و پایش انرژی'],['HVAC','تهویه و کنترل دما/رطوبت متناسب با الیاف و فرآیند'],['هوای فشرده',p.kind === 'knit' || p.kind === 'denim' ? 'برای عملگرها و کنترل‌ها؛ پس از انتخاب ماشین نهایی شود' : 'فقط در صورت نیاز تجهیزات انتخابی؛ sizing انجام نمی‌شود'],['آب و فاضلاب',phaseData[p.kind].some(x => x.wet) ? 'آب فرآیندی، تصفیه و مدیریت پساب برای مسیر تر' : 'مصرف آب تابع رنگ و تکمیل نهایی است'],['مکش پرز','فیلتراسیون پرز در ریسندگی، بافندگی، raising و بازبینی'],['ایمنی و انبار','مسیر حمل رول، اطفای حریق، PPE و انبار مواد']];
    $('infra').replaceChildren(...infra.map(x => { const d = el('div'); d.append(el('b', x[0]), el('span', x[1])); return d; })); $('controlNotes').textContent = 'کنترل مشخصات ورودی، نمونه‌گیری بین‌فازی، GSM و عرض، ثبات رنگ/شست‌وشو و ثبت ردیابی هر رول توصیه می‌شود.'; save(); window.dispatchEvent(new CustomEvent('plannerchange', {detail: {product: p}}));
  }
  function exportJSON() { const out = {...state, productDetails: current(), exportedAt: new Date().toISOString()}; const u = URL.createObjectURL(new Blob([JSON.stringify(out, null, 2)], {type: 'application/json'})); const a = document.createElement('a'); a.href = u; a.download = 'textile-line-plan.json'; a.click(); setTimeout(() => URL.revokeObjectURL(u), 1000); }
  document.querySelectorAll('[data-season]').forEach(b => b.addEventListener('click', () => { state.season = b.dataset.season; state.product = products[state.season][0].id; state.pattern = ''; render(); }));
  $('product').addEventListener('change', e => { state.product = e.target.value; state.pattern = ''; render(); }); $('pattern').addEventListener('change', e => { state.pattern = e.target.value; render(); });
  $('width').addEventListener('input', e => { state.width = e.target.value; save(); render(); }); $('capacity').addEventListener('input', e => { state.capacity = e.target.value; save(); render(); }); $('swatches').addEventListener('click', e => { if (e.target.dataset.color) { state.color = e.target.dataset.color; render(); } });
  $('printBtn').addEventListener('click', () => window.print()); $('exportBtn').addEventListener('click', exportJSON); $('resetBtn').addEventListener('click', () => { try { localStorage.removeItem('textilePlanner'); } catch {} state = {...defaultState}; render(); });
  try { const x = JSON.parse(localStorage.getItem('textilePlanner')); if (x && typeof x === 'object') state = normalizeState(x); } catch {}
  state = normalizeState(state);
  try { render(); } catch (error) {
    console.error('Textile planner failed to render', error);
    const notice = $('appNotice');
    if (notice) { notice.hidden = false; notice.textContent = 'برنامه آماده نشد؛ صفحه را تازه‌سازی کنید.'; }
  }
  // Optional enhancement only. No module, import map, CDN, or network request is
  // needed for the landing page or planner controls.
  const sceneStatus = $('sceneStatus');
  if (sceneStatus) sceneStatus.textContent = 'نمای شماتیک سه‌بعدی اختیاری است؛ برنامه‌ریز اصلی آماده است.';
  const optionalScene = window.TextilePlannerScene;
  if (optionalScene && typeof optionalScene.initScene === 'function') {
    try { optionalScene.initScene($('sceneHost'), sceneStatus, $('machineName'), $('machineDetail'), current()); } catch (error) { console.warn('Optional scene skipped', error); }
  }

})();
