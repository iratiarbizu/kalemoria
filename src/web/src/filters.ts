// The form on the left of the map.
import type { Filters } from './api';
import { CATEGORIES, type Category } from './categories';
import { create } from './dom';

// Almost all the people lived after the year 1000. At the two ends the slider means
// "no limit", so the few older ones are not lost.
const FIRST_YEAR = 1000;
const LAST_YEAR = new Date().getFullYear();

const form = document.querySelector<HTMLFormElement>('#filters')!;
const personFilters = document.querySelector<HTMLFieldSetElement>('#person-filters')!;
const era = document.querySelector<HTMLOutputElement>('#era')!;
const fromYear = form.querySelector<HTMLInputElement>('[name=fromYear]')!;
const toYear = form.querySelector<HTMLInputElement>('[name=toYear]')!;

export function startFilters(onChange: () => void) {
  addCategories();
  for (const slider of [fromYear, toYear]) {
    slider.min = String(FIRST_YEAR);
    slider.max = String(LAST_YEAR);
  }
  // "defaultValue" is the value that the slider gets back with the button "Clear filters".
  fromYear.defaultValue = String(FIRST_YEAR);
  toYear.defaultValue = String(LAST_YEAR);
  updateForm();

  // "input" happens while the slider moves and only updates the text. "change" happens
  // when the user releases it, and only then we ask the server.
  form.addEventListener('input', keepYearsInOrder);
  form.addEventListener('input', updateForm);
  form.addEventListener('change', onChange);
  form.addEventListener('reset', () => {
    // The browser empties the form just after this event, so we wait for it.
    setTimeout(() => {
      updateForm();
      onChange();
    });
  });
}

export function readFilters(): Filters {
  const data = new FormData(form);
  return {
    categories: data.getAll('category') as Category[],
    gender: (data.get('gender') as string | null) ?? '',
    fromYear: Number(fromYear.value) > FIRST_YEAR ? fromYear.value : '',
    toYear: Number(toYear.value) < LAST_YEAR ? toYear.value : '',
  };
}

function addCategories() {
  for (const [category, { label, color }] of Object.entries(CATEGORIES)) {
    const checkbox = create('input');
    checkbox.type = 'checkbox';
    checkbox.name = 'category';
    checkbox.value = category;
    checkbox.defaultChecked = true;

    const swatch = create('span', '', 'swatch');
    swatch.style.background = color;

    const row = create('label');
    row.append(checkbox, swatch, label);
    document.querySelector('#categories')!.append(row);
  }
}

// If one slider passes the other, it pushes it.
function keepYearsInOrder(event: Event) {
  if (Number(fromYear.value) <= Number(toYear.value)) return;
  if (event.target === fromYear) toYear.value = fromYear.value;
  else fromYear.value = toYear.value;
}

function updateForm() {
  const filters = readFilters();
  era.textContent = `${filters.fromYear || 'any year'} and ${filters.toYear || 'today'}`;
  personFilters.disabled = !filters.categories.includes('person');
}
