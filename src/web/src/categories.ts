// The five categories of a street name, with the colour of each one on the map.
export type Category = 'person' | 'saint' | 'place' | 'event' | 'other';

export const CATEGORIES: Record<Category, { label: string; color: string }> = {
  person: { label: 'Person', color: '#c8102e' },
  saint: { label: 'Saint', color: '#7a4fb5' },
  place: { label: 'Place', color: '#1f6e6a' },
  event: { label: 'Event', color: '#b87400' },
  other: { label: 'Other', color: '#7d868c' },
};
