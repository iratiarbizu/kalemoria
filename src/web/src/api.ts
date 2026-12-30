// All the calls to the gateway live in this file.
import type { FeatureCollection, MultiLineString } from 'geojson';
import type { Category } from './categories';

const GATEWAY_URL = 'http://localhost:3000';

export interface Filters {
  categories: Category[];
  gender: string; // empty means "all"
  fromYear: string; // empty means "no limit"
  toYear: string;
}

// What the map knows about each street.
export interface StreetSummary {
  id: string;
  name: string;
  category: Category;
  namedAfter: string | null;
}

export type Streets = FeatureCollection<MultiLineString, StreetSummary>;

export interface Place {
  name: string;
  bio: string;
  photo: string | null;
  sources: { name: string; url: string }[];
}

// A person or saint has the same data as a place, plus gender, dates and occupations.
export interface Honoree extends Place {
  gender: string | null;
  born: number | null;
  died: number | null;
  occupations: string[];
}

export interface Street {
  id: string;
  name: string;
  nameEu: string | null;
  category: Category;
  district: string | null;
  honoree: Honoree | null;
  place: Place | null;
  match: { method: string | null; verified: boolean };
}

export interface DistrictStats {
  name: string;
  streets: number;
  withStory: number;
  women: number;
  men: number;
}

async function get<Answer>(path: string): Promise<Answer> {
  const response = await fetch(`${GATEWAY_URL}/api${path}`);
  if (!response.ok) throw new Error(`The gateway answered ${response.status}`);
  return response.json();
}

// Gender and era are only for people, so people travel in their own request. Without this,
// choosing "Women" would also remove all the places and events from the map.
export async function getStreets(filters: Filters): Promise<Streets> {
  const requests: Promise<Streets>[] = [];

  if (filters.categories.includes('person')) {
    const people = new URLSearchParams({ category: 'person' });
    if (filters.gender) people.set('gender', filters.gender);
    if (filters.fromYear) people.set('fromYear', filters.fromYear);
    if (filters.toYear) people.set('toYear', filters.toYear);
    requests.push(get(`/streets?${people}`));
  }

  const others = filters.categories.filter((category) => category !== 'person');
  if (others.length > 0) {
    const query = new URLSearchParams(others.map((category) => ['category', category]));
    requests.push(get(`/streets?${query}`));
  }

  const answers = await Promise.all(requests);
  return { type: 'FeatureCollection', features: answers.flatMap((answer) => answer.features) };
}

export function getStreet(id: string) {
  return get<Street>(`/streets/${encodeURIComponent(id)}`);
}

export function getStats() {
  return get<DistrictStats[]>('/stats?groupBy=district');
}
