import './style.css';
import { getHealth } from './api';

const list = document.querySelector<HTMLUListElement>('#services')!;

function addRow(text: string, status: string) {
  const row = document.createElement('li');
  row.className = status;
  row.textContent = text;
  list.append(row);
}

async function showStatus() {
  try {
    const services = await getHealth();
    list.replaceChildren();
    for (const [name, health] of Object.entries(services)) {
      const dataStore = health.dataStore ? ` → ${health.dataStore}` : '';
      addRow(`${name}${dataStore}: ${health.status}`, health.status);
    }
  } catch {
    list.replaceChildren();
    addRow('gateway: down', 'down');
  }
}

showStatus();
// The data stores need a few seconds to start, so we keep checking.
setInterval(showStatus, 5000);
