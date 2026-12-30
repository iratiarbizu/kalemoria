// The screen /stats: how many streets are named after women and after men.
import { getStats, type DistrictStats } from './api';
import { create } from './dom';

const screen = document.querySelector<HTMLElement>('#stats-screen')!;

export async function showStats() {
  try {
    const districts = await getStats();
    const women = sum(districts.map((district) => district.women));
    const men = sum(districts.map((district) => district.men));
    screen.replaceChildren(
      create('h1', 'Who does Pamplona remember?'),
      create('p', 'Streets named after a person, without saints.'),
      createBar('Women', women, women + men),
      createBar('Men', men, women + men),
      create('h2', 'Districts by share of women'),
      create('p', 'The darker the red, the more of its people are women.'),
      createDistrictGrid(districts),
      create('p', describeCoverage(districts), 'note'),
    );
  } catch {
    screen.replaceChildren(create('p', 'The statistics are not available now. Try again in a moment.'));
  }
}

function sum(numbers: number[]) {
  return numbers.reduce((total, number) => total + number, 0);
}

function getShareOfWomen({ women, men }: DistrictStats) {
  return women + men > 0 ? women / (women + men) : 0;
}

function toPercent(share: number) {
  return `${Math.round(share * 100)}%`;
}

function createBar(label: string, count: number, total: number) {
  const row = create('div', '', 'bar-row');
  const track = create('div', '', 'track');
  const bar = create('div', '', `bar ${label.toLowerCase()}`);
  bar.style.width = toPercent(count / total);
  track.append(bar, create('span', String(count)));
  row.append(create('span', label), track);
  return row;
}

function createDistrictGrid(districts: DistrictStats[]) {
  const grid = create('ul', '', 'districts');
  const sorted = [...districts].sort((a, b) => getShareOfWomen(b) - getShareOfWomen(a));
  for (const district of sorted) {
    const share = getShareOfWomen(district);
    const card = create('li', '', share > 0.5 ? 'dark' : '');
    // Mixes our red with white: 0% of women is almost white and 100% is the full red.
    card.style.background = `color-mix(in srgb, #c8102e ${5 + share * 95}%, white)`;
    card.append(
      create('h3', district.name),
      create('strong', toPercent(share)),
      create('span', `Women ${district.women} · Men ${district.men}`),
    );
    grid.append(card);
  }
  return grid;
}

function describeCoverage(districts: DistrictStats[]) {
  const streets = sum(districts.map((district) => district.streets));
  const withStory = sum(districts.map((district) => district.withStory));
  return `Based on the ${withStory} streets, of ${streets}, whose story we have found. Many districts have few people, so one street can change their share a lot.`;
}
