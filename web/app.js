import { CATALOG, SAMPLE_RUNS } from './data.js';
import { LARGE_RUNS } from './large-pools.js';

const ALL_RUNS = [...SAMPLE_RUNS, ...LARGE_RUNS];

const $ = selector => document.querySelector(selector);
const format = value => new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(value);
const escape = value => String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
const catalog = new Map(CATALOG.map(item => [item.id, item]));
// Each mode keeps its own inputs while the page stays open.
const runs = new Map();
let activeRequest;
const usingServer = location.protocol === 'http:' || location.protocol === 'https:';

$('#run').innerHTML = '<option value="own">My own loot</option><optgroup label="Sample dungeon runs">'
  + SAMPLE_RUNS.map(run => `<option value="${run.id}">${escape(run.name)}</option>`).join('')
  + '</optgroup><optgroup label="Large dungeon pools">'
  + LARGE_RUNS.map(run => `<option value="${run.id}">${escape(run.name)}</option>`).join('') + '</optgroup>';

function selectedSample() { return ALL_RUNS.find(run => run.id === $('#run').value); }
function currentRun() {
  const id = $('#run').value;
  if (!runs.has(id)) {
    const sample = selectedSample();
    runs.set(id, { quantities: { ...sample?.quantities }, custom: [], budget: String(sample?.budget ?? 50) });
  }
  return runs.get(id);
}
function items() {
  const run = currentRun();
  const sample = selectedSample();
  const base = sample ? sample.items || Object.keys(sample.quantities).map(id => catalog.get(id)) : CATALOG;
  return [...base, ...run.custom].map(item => ({ ...item, quantity: run.quantities[item.id] || 0 }));
}
function message(text, error = false) {
  $('#status').textContent = text;
  $('#status').classList.toggle('error', error);
}
function validWeight(input) {
  const value = Number(input.value);
  return input.value !== '' && Number.isFinite(value) && value >= 0 && value <= 100_000
    && Math.abs(value * 100 - Math.round(value * 100)) < 0.000001;
}
function validQuantity(input) {
  return input.value !== '' && Number.isInteger(Number(input.value)) && Number(input.value) >= 1 && Number(input.value) <= 999;
}
function validQuantities() {
  return [...document.querySelectorAll('.qty:not(:disabled)')].every(validQuantity);
}
function updateButton() {
  $('#solve').disabled = !usingServer || !validWeight($('#budget')) || !validQuantities() || !items().some(item => item.quantity);
}
function updateSelection() {
  const found = items().filter(item => item.quantity);
  const weight = found.reduce((sum, item) => sum + Math.round(item.weight * 100) * item.quantity, 0);
  const count = found.reduce((sum, item) => sum + item.quantity, 0);
  const over = weight - Math.round(Number($('#budget').value) * 100);
  $('#selection-summary').textContent = count ? `${format(count)} items selected · ${format(weight / 100)} weight`
    + (validWeight($('#budget')) ? (over > 0 ? ` · ${format(over / 100)} over budget` : ' · everything fits') : '') : 'No items selected.';
}
function changed() {
  activeRequest?.abort(); activeRequest = null;
  $('#result').hidden = true;
  $('#solve').textContent = 'Find best loot';
  updateButton(); updateSelection();
  if (!usingServer) message('Start python3 web/server.py and open http://localhost:4150 to use your Python solvers.', true);
  else if (!validWeight($('#budget'))) message('Enter a weight budget from 0 to 100,000, with at most two decimals.', true);
  else if (!validQuantities()) message('Quantities must be whole numbers from 1 to 999.', true);
  else message(items().some(item => item.quantity) ? 'Ready to find the most valuable loot that fits.' : 'Check the items you found to start.');
}
function renderLoot() {
  $('#loot').innerHTML = items().map(item => `<tr class="${item.quantity ? 'checked' : ''}"><td><label class="item-label"><input type="checkbox" data-found="${escape(item.id)}" ${item.quantity ? 'checked' : ''}>${escape(item.name)}</label></td><td><input class="qty" data-quantity="${escape(item.id)}" aria-label="Quantity: ${escape(item.name)}" type="number" min="1" max="999" step="1" required value="${item.quantity || 1}" ${item.quantity ? '' : 'disabled'}></td><td>${format(item.weight)}</td><td>${format(item.value)}</td></tr>`).join('');
  changed();
}
function renderRun() {
  const sample = selectedSample();
  $('#budget').value = currentRun().budget;
  $('#run-note').textContent = sample
    ? `Fictional sample haul, not guaranteed dungeon loot. ${sample.description} Change any quantity or the budget to experiment.`
    : 'Choose what you actually found from this small starter catalog, or add any missing items below.';
  $('#reset-sample').hidden = !sample;
  $('#loot-heading').textContent = sample ? 'Sample haul' : 'What did you find?';
  $('#custom-details').open = false;
  $('#custom-form').reset();
  $('.table-scroll').scrollTop = 0;
  renderLoot();
}
$('#run').addEventListener('change', renderRun);
$('#budget').addEventListener('input', () => { currentRun().budget = $('#budget').value; changed(); });
$('#loot').addEventListener('change', event => {
  if (!event.target.matches('[data-found]')) return;
  const checkbox = event.target;
  const row = checkbox.closest('tr');
  const quantity = row.querySelector('.qty');
  quantity.disabled = !checkbox.checked;
  if (!validQuantity(quantity)) quantity.value = 1;
  currentRun().quantities[checkbox.dataset.found] = checkbox.checked ? Number(quantity.value) : 0;
  row.classList.toggle('checked', checkbox.checked);
  changed();
});
$('#loot').addEventListener('input', event => {
  if (!event.target.matches('[data-quantity]')) return;
  if (validQuantity(event.target)) currentRun().quantities[event.target.dataset.quantity] = Number(event.target.value);
  changed();
});
$('#clear').addEventListener('click', () => { currentRun().quantities = {}; renderLoot(); });
$('#reset-sample').addEventListener('click', () => { runs.delete($('#run').value); renderRun(); });
$('#custom-form').addEventListener('submit', event => {
  event.preventDefault();
  const name = $('#custom-name').value.trim();
  const value = Number($('#custom-value').value);
  if (!name || name.length > 80) { message('Give the item a name of up to 80 characters.', true); return; }
  if (!validWeight($('#custom-weight')) || $('#custom-value').value === '' || !Number.isSafeInteger(value) || value < 0 || value > 1_000_000_000 || !validQuantity($('#custom-quantity'))) {
    message('Use a nonnegative weight (up to two decimals), a whole gold value, and a quantity from 1 to 999.', true); return;
  }
  if (items().length >= 500) { message('Use at most 500 item types per loot list.', true); return; }
  const id = `custom-${crypto.randomUUID()}`;
  currentRun().custom.push({ id, name, weight: Number($('#custom-weight').value), value });
  currentRun().quantities[id] = Number($('#custom-quantity').value);
  $('#custom-form').reset();
  $('#custom-details').open = false;
  renderLoot();
  // Scroll only the table to the newly added item.
  const scroll = $('.table-scroll'); scroll.scrollTop = scroll.scrollHeight;
});
$('#solve').addEventListener('click', async () => {
  if ($('#solve').disabled) return;
  const budget = Number($('#budget').value);
  const found = items().filter(item => item.quantity > 0);
  activeRequest?.abort();
  const request = new AbortController();
  activeRequest = request;
  $('#solve').disabled = true;
  $('#solve').textContent = 'Solving in Python…';
  message('Running your project’s Python solvers…');
  try {
    // server.py -> web_adapter.solve_payload -> models/*.py solve(...).
    // There is no JavaScript knapsack solver or browser fallback.
    const response = await fetch('/api/solve', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items: found, budget }), signal: request.signal
    });
    const data = await response.json().catch(() => { throw new Error('Python API unavailable. Run python3 web/server.py instead of a static file server.'); });
    if (activeRequest !== request) return;
    if (!response.ok) throw new Error(data.error || 'The Python solver failed.');
    if (data.backend !== 'python') throw new Error('Expected a response from the Python backend.');
    const result = data.result;
    $('#totals').textContent = `${format(result.totalValue)} gold · ${format(result.totalWeight)} / ${format(budget)} weight · ${format(result.remaining)} to spare`;
    for (const list of ['take', 'leave']) {
      $(`#${list}`).innerHTML = result[list].length ? result[list].map(item => `<li>${format(item.quantity)} × ${escape(item.name)}</li>`).join('') : `<li class="hint">${list === 'take' ? 'Nothing fits with a positive value.' : 'Nothing. It all fits!'}</li>`;
    }
    const greedy = data.algorithms.find(algorithm => algorithm.id === 'greedy_sort').totalValue;
    const totalWeight = found.reduce((sum, item) => sum + Math.round(item.weight * 100) * item.quantity, 0);
    $('#comparison').textContent = result.totalValue > greedy
      ? `Your Python greedy sort finds ${format(greedy)} gold. Your Python DP finds ${format(result.totalValue - greedy)} gold more.`
      : totalWeight <= Math.round(budget * 100) ? 'Everything fits in this budget—no tradeoff is needed.' : 'Some loot must stay behind to meet your weight budget.';
    $('#algorithm-rows').innerHTML = data.algorithms.map(algorithm => `<tr><td>${escape(algorithm.name)}${algorithm.exact ? '' : ' (heuristic)'}</td><td>${format(algorithm.totalValue)}</td><td>${format(algorithm.basicOps)}</td><td>${format(algorithm.elapsedMs)}</td></tr>`).join('');
    $('#adapter-note').textContent = `${format(data.input.weightedCopies)} individual weighted items · capacity ${format(data.input.solverCapacity)} after integer scaling and GCD reduction. ${format(data.input.weightlessCopiesTaken)} positive-value weightless copies included separately. Ops and time cover the Python solver calls only.`;
    $('#result').hidden = false;
    $('#solve').textContent = 'Find best loot';
    activeRequest = null;
    updateButton();
    message('Done. Solved by your Python models.dp_traditional.solve function.');
  } catch (error) {
    if (activeRequest !== request) return;
    activeRequest = null;
    $('#solve').textContent = 'Find best loot';
    updateButton();
    message(error.name === 'TypeError' ? 'Could not reach Python. Run python3 web/server.py and open http://localhost:4150.' : error.message || 'The Python request failed.', true);
  }
});
$('#server-help').hidden = usingServer;
renderRun();
