// The panel on the right of the map: a street and the story of its name.
import type { Honoree, Place, Street } from './api';
import { CATEGORIES } from './categories';
import { create, createLink } from './dom';

const panel = document.querySelector<HTMLElement>('#detail')!;

export function showWelcome() {
  panel.replaceChildren(
    create('h1', 'What’s in a street name?'),
    create('p', 'A person, a story and a piece of Pamplona’s history. Choose a street on the map to read it.'),
  );
}

export function showMessage(text: string) {
  panel.replaceChildren(create('p', text));
}

export function showStreet(street: Street) {
  const story = street.honoree ?? street.place;
  panel.replaceChildren(...createStreetSign(street));
  if (story) {
    panel.append(...createStory(story, street.honoree));
    panel.append(create('p', explainMatch(street), 'note'));
  } else {
    panel.append(create('p', 'We have not found the story of this street yet.'));
  }
  panel.scrollTop = 0;
  // On a phone the panel is below the map, so we bring it into view.
  panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function createStreetSign(street: Street) {
  const sign = create('h1', street.name, 'sign');
  if (street.nameEu && street.nameEu !== street.name) {
    const basque = create('span', street.nameEu);
    basque.lang = 'eu';
    sign.append(basque);
  }
  const facts = [CATEGORIES[street.category].label, street.district].filter(Boolean);
  return [sign, create('p', facts.join(' · '), 'note')];
}

function createStory(story: Place, honoree: Honoree | null) {
  const heading = create('div', '', 'story-heading');
  if (story.photo) heading.append(createPhoto(story.photo, story.name));
  const facts = create('div');
  facts.append(create('h2', story.name));
  if (honoree) {
    facts.append(create('p', formatYears(honoree)), create('p', honoree.occupations.join(', ')));
  }
  heading.append(facts);

  const sources = create('p', 'Sources: ', 'sources');
  for (const source of story.sources) sources.append(createLink(source.name, source.url), ' ');
  if (story.photo) {
    // The page of the file in Commons has its author and its licence.
    const filePage = story.photo.replace('Special:FilePath/', 'File:');
    sources.append(createLink('Photo: Wikimedia Commons', filePage));
  }
  return [heading, create('p', story.bio), sources];
}

function createPhoto(url: string, name: string) {
  const photo = create('img');
  photo.src = `${url}?width=250`; // a small copy: some originals are bigger than 10 MB
  photo.alt = name;
  photo.addEventListener('error', () => photo.remove());
  return photo;
}

// Wikidata counts the years before Christ with negative numbers, and 0 is the year 1 BC.
function formatYear(year: number | null) {
  if (year === null) return '?';
  return year > 0 ? String(year) : `${1 - year} BC`;
}

function formatYears({ born, died }: Honoree) {
  if (born === null && died === null) return 'Dates unknown';
  return `${formatYear(born)} – ${formatYear(died)}`;
}

function explainMatch({ match }: Street) {
  if (match.verified) return 'Checked by a person.';
  const method = match.method === 'ai' ? 'chosen by an AI' : 'found automatically';
  return `This link was ${method} in Wikidata. No person has checked it yet.`;
}
