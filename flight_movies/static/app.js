const $ = id => document.getElementById(id);
const form = $('planner');
const button = $('submit');
let version = 0;
let busy = false;
const genreWeights = new Map();
const typeName = type => ({movie: 'Feature film', short: 'Short film', tvSeries: 'TV series', tvMiniSeries: 'TV miniseries', tvMovie: 'TV movie', tvEpisode: 'TV episode', tvSpecial: 'TV special', video: 'Video', videoGame: 'Video game', tvShort: 'TV short', unknown: 'Unknown type'}[type] || 'Other title');
const formatBytes = bytes => {
  if (bytes < 1000) return `${bytes} B`;
  if (bytes < 1000000) return `${(bytes / 1000).toFixed(2)} KB`;
  return `${(bytes / 1000000).toFixed(2)} MB`;
};
const duration = minutes => {
  const h = Math.floor(minutes / 60), m = minutes % 60;
  return h ? `${h}h${m ? ` ${m}m` : ''}` : `${m}m`;
};
function node(tag, text, className) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (className) el.className = className;
  return el;
}
function clearResult() {
  version++;
  $('output').hidden = true;
  $('empty').hidden = false;
  $('error').textContent = '';
  $('state').textContent = busy ? 'UPDATING YOUR PREFERENCES' : 'READY FOR TAKEOFF';
  $('status').textContent = '';
}
function renderWeights() {
  $('genre-weights').replaceChildren();
  const selected = Array.from(form.querySelectorAll('input[name="genre"]:checked'), el => el.value);
  for (const genre of selected) {
    const row = node('div', '', 'weight-row');
    const label = node('label', genre);
    const input = document.createElement('input');
    input.id = `weight-${genre}`; input.type = 'range'; input.min = '0'; input.max = '1'; input.step = '0.01';
    input.value = genreWeights.get(genre) ?? 1;
    label.htmlFor = input.id;
    const output = node('output', Number(input.value).toFixed(2));
    output.htmlFor = input.id;
    input.addEventListener('input', () => { genreWeights.set(genre, Number(input.value)); output.value = Number(input.value).toFixed(2); });
    row.append(label, output, input); $('genre-weights').append(row);
  }
  if (!selected.length) $('genre-weights').append(node('p', 'Select a genre above to adjust its weight.', 'hint'));
}
form.addEventListener('input', event => {
  clearResult();
  if (event.target.id === 'approach') updateApproachNote();
  if (event.target.name === 'genre') renderWeights();
  if (event.target.id === 'minimum-length') $('minimum-length-value').value = Number(event.target.value) === 0 ? 'No minimum' : `${event.target.value} min`;
  if (event.target.id === 'popularity') $('popularity-value').value = Number(event.target.value).toFixed(2);
});
function updateApproachNote() {
  $('approach-note').textContent = $('approach').value.startsWith('greedy') ? 'Approximate: may miss the optimal lineup. Stops at the first title that would overflow.' : 'Finds the optimal combined value.';
}
form.addEventListener('change', event => {
  if (event.target.id === 'approach') { clearResult(); updateApproachNote(); }
});
async function loadCatalog() {
  try {
    const response = await fetch('/api/catalog');
    if (!response.ok) throw new Error('Unable to load the movie catalog.');
    const catalog = await response.json();
    $('genres').replaceChildren();
    for (const genre of catalog.genres) {
      const label = node('label', '', 'genre');
      const input = document.createElement('input');
      input.type = 'checkbox'; input.name = 'genre'; input.value = genre;
      input.checked = ['Adventure', 'Sci-Fi'].includes(genre);
      label.append(input, node('span', genre));
      $('genres').append(label);
    }
    $('data-note').textContent = `${catalog.count.toLocaleString()} of ${catalog.total.toLocaleString()} Tag Genome movies have complete scores and a usable runtime. ${catalog.excluded.toLocaleString()} are excluded. Runtimes are from ${catalog.runtimeSource}, joined by movie IDs. `;
    const source = node('a', 'Runtime dataset'); source.href = catalog.runtimeUrl;
    $('data-note').append(source, `. Title types: IMDb; ${catalog.featureCount.toLocaleString()} feature films available with the movie filter. Popularity: ${catalog.popularitySource}.`);
    renderWeights();
    button.disabled = false;
  } catch (error) {
    $('error').textContent = `${error.message} Start the app with Python and open http://localhost:4151.`;
    $('genres').textContent = 'Catalog unavailable';
  }
}
form.addEventListener('submit', async event => {
  event.preventDefault();
  const minutes = Number($('hours').value) * 60 + Number($('minutes').value);
  const genres = Array.from(form.querySelectorAll('input[name="genre"]:checked'), el => el.value);
  const selectedWeights = Object.fromEntries(genres.map(g => [g, genreWeights.get(g) ?? 1]));
  const approach = $('approach').value;
  const preferMovies = $('prefer-movies').checked;
  const minimumMinutes = Number($('minimum-length').value);
  const popularityWeight = Number($('popularity').value);
  clearResult();
  if (!Number.isInteger(minutes) || minutes < 1 || minutes > 1440) {
    $('error').textContent = 'Enter a flight length between 1 minute and 24 hours.'; return;
  }
  if (!genres.length) { $('error').textContent = 'Choose at least one genre.'; return; }
  const requestVersion = version;
  busy = true; button.disabled = true;
  button.textContent = 'Finding your movies…';
  $('state').textContent = 'PLANNING YOUR FLIGHT';
  document.querySelector('.results').setAttribute('aria-busy', 'true');
  try {
    const response = await fetch('/api/solve', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({minutes, genres, genreWeights: selectedWeights, preferMovies, popularityWeight, minimumMinutes, approach})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Could not plan this flight.');
    if (requestVersion !== version) return;
    $('empty').hidden = true; $('output').hidden = false;
    $('used-approach').textContent = `${result.solverLabel} · ${result.exact ? 'Exact' : 'Approximate'}`;
    $('solve-runtime').textContent = result.seconds < 1 ? `${(result.seconds * 1000).toFixed(3)} ms` : `${result.seconds.toFixed(3)} s`;
    $('solve-memory').textContent = formatBytes(result.peakMemoryBytes);
    $('solve-memory').title = `${result.peakMemoryBytes.toLocaleString()} bytes. ${result.memoryMeasurement}`;
    $('movie-count').textContent = result.movies.length;
    $('watch-time').textContent = duration(result.minutes);
    $('time-left').textContent = duration(result.remaining);
    $('selection-note').textContent = result.movies.length ? `Selected for ${genres.join(' + ')}. ${preferMovies ? 'Feature films only.' : 'All title types, including TV and shorts.'} Minimum length: ${minimumMinutes} min. Popularity influence: ${popularityWeight.toFixed(2)}.` : 'No movies fit these settings. Try a lower minimum length or a longer watching window.';
    $('movie-list').replaceChildren(); $('timeline').replaceChildren();
    result.movies.forEach((movie, index) => {
      const row = document.createElement('li');
      const description = document.createElement('div');
      description.append(node('h3', movie.title), node('p', `${duration(movie.minutes)} · ${typeName(movie.titleType)} · ${Object.entries(movie.genres).map(([g, v]) => `${g} ${v.toFixed(1)}%`).join(' · ')}`));
      description.append(node('p', `Weighted genre match ${movie.match.toFixed(1)}% · MovieLens popularity ${movie.popularity.toFixed(1)}% (${movie.ratingCount.toLocaleString()} ratings)`));
      const score = node('div', `${movie.score.toFixed(1)}%`, 'match');
      score.append(node('small', 'combined score'));
      row.append(node('span', String(index + 1).padStart(2, '0'), 'order'), description, score);
      $('movie-list').append(row);
      const segment = document.createElement('span');
      segment.style.width = `${100 * movie.minutes / result.capacity}%`;
      $('timeline').append(segment);
    });
    $('solver-note').textContent = `${result.exact ? 'Optimal total value' : 'Greedy total value'}: ${result.value.toFixed(3)} · ${result.eligible.toLocaleString()} fitting titles · ${result.candidates.toLocaleString()} solver items · Runtime excludes preparation and network time. Memory is peak Python allocations in a separate run; existing inputs and catalog excluded.`;
    $('state').textContent = result.movies.length ? 'CLEARED FOR TAKEOFF' : 'MORE TIME NEEDED';
    $('status').textContent = `${result.movies.length} movies selected, ${duration(result.minutes)} watching time, ${duration(result.remaining)} left over.`;
  } catch (error) {
    if (requestVersion === version) {
      $('error').textContent = error.message;
      $('state').textContent = 'PLEASE TRY AGAIN';
    }
  } finally {
    busy = false; button.disabled = false;
    button.replaceChildren(document.createTextNode('Find my movies '), node('span', '↗'));
    document.querySelector('.results').setAttribute('aria-busy', 'false');
    if (requestVersion !== version) $('state').textContent = 'READY FOR TAKEOFF';
  }
});
loadCatalog();
