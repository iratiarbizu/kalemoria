// Starts the app and decides which screen to show for each address.
import './style.css';
import { getStreet, getStreets } from './api';
import { showMessage, showStreet, showWelcome } from './detail';
import { readFilters, startFilters } from './filters';
import { highlightStreet, moveToStreet, showStreets, startMap } from './map';
import { showStats } from './stats';

const mapScreen = document.querySelector<HTMLElement>('#map-screen')!;
const statsScreen = document.querySelector<HTMLElement>('#stats-screen')!;
const streetCount = document.querySelector<HTMLElement>('#street-count')!;

// /street/pam-0583 -> pam-0583. In any other address, undefined.
function getStreetId() {
  return location.pathname.match(/^\/street\/([^/]+)$/)?.[1];
}

// ---------- Screens ----------

// Changes the address without loading the page again, so the map keeps its position and filters.
function goTo(path: string) {
  history.pushState(null, '', path);
  showScreen();
}

function showScreen() {
  const isStats = location.pathname === '/stats';
  statsScreen.hidden = !isStats;
  mapScreen.hidden = isStats;
  for (const link of document.querySelectorAll('nav a')) {
    const isCurrent = (link.getAttribute('href') === '/stats') === isStats;
    link.setAttribute('aria-current', isCurrent ? 'page' : 'false');
  }
  if (isStats) showStats();
  else showSelectedStreet();
}

async function showSelectedStreet() {
  const id = getStreetId();
  highlightStreet(id ?? '');
  if (!id) return showWelcome();
  try {
    const street = await getStreet(id);
    // The user may have chosen another street while this one was on its way.
    if (getStreetId() === id) showStreet(street);
  } catch {
    if (getStreetId() === id) showMessage('We could not load this street. Try again in a moment.');
  }
}

// ---------- Map ----------

let lastRequest = 0;

async function updateStreets() {
  const request = ++lastRequest;
  try {
    const streets = await getStreets(readFilters());
    // If the filters changed again while we waited, this answer is old.
    if (request !== lastRequest) return;
    showStreets(streets);
    streetCount.textContent = `${streets.features.length} streets on the map`;
  } catch {
    if (request !== lastRequest) return;
    streetCount.textContent = 'The streets are not available now. Reload the page in a moment.';
  }
}

// ---------- Start ----------

// Links to our own screens use goTo. The other links work as always.
document.addEventListener('click', (event) => {
  const link = (event.target as Element).closest('a');
  const opensNewTab = event.metaKey || event.ctrlKey || event.shiftKey;
  if (!link?.getAttribute('href')?.startsWith('/') || opensNewTab) return;
  event.preventDefault();
  goTo(link.pathname);
});

startFilters(updateStreets);
await startMap((id) => goTo(`/street/${id}`));
// The browser's back and forward buttons.
window.addEventListener('popstate', showScreen);
showScreen();
await updateStreets();
moveToStreet(getStreetId() ?? '');
