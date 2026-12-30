// The map: a background from OpenFreeMap and, on top, our streets with their colours.
import {
  LngLatBounds,
  Map as MapLibre,
  NavigationControl,
  Popup,
  setWorkerUrl,
  type ExpressionSpecification,
  type GeoJSONSource,
  type StyleSpecification,
} from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
import type { Streets, StreetSummary } from './api';
import { CATEGORIES } from './categories';

const BACKGROUND_URL = 'https://tiles.openfreemap.org/styles/positron';
const PAMPLONA: [number, number] = [-1.6455, 42.8145];
const NO_STREETS: Streets = { type: 'FeatureCollection', features: [] };

// MapLibre draws in a second thread (a worker), so that the page does not freeze.
setWorkerUrl(workerUrl);

let map: MapLibre;
let streets = NO_STREETS;

export async function startMap(onStreetClick: (id: string) => void) {
  map = new MapLibre({
    container: 'map',
    style: await getBackground(),
    center: PAMPLONA,
    zoom: 13,
    minZoom: 11,
    attributionControl: { customAttribution: 'Streets © OpenStreetMap contributors' },
  });
  map.addControl(new NavigationControl({ showCompass: false }));
  await map.once('load');

  makeStreetNamesReadable();
  addStreetLayers();
  addMouseEvents(onStreetClick);
}

// If OpenFreeMap does not answer, our streets are still useful on a plain background.
async function getBackground(): Promise<StyleSpecification> {
  try {
    const response = await fetch(BACKGROUND_URL, { signal: AbortSignal.timeout(5000) });
    if (!response.ok) throw new Error(`OpenFreeMap answered ${response.status}`);
    return await response.json();
  } catch (error) {
    console.warn('The map has no background', error);
    return {
      version: 8,
      sources: {},
      layers: [{ id: 'background', type: 'background', paint: { 'background-color': '#e4e9e7' } }],
    };
  }
}

function addStreetLayers() {
  map.addSource('streets', { type: 'geojson', data: NO_STREETS });

  // "match" works like a dictionary: category -> colour.
  const colors = Object.entries(CATEGORIES).flatMap(([name, { color }]) => [name, color]);
  const color = ['match', ['get', 'category'], ...colors, 'black'] as unknown as ExpressionSpecification;
  // Lines get wider when the user zooms in.
  const width: ExpressionSpecification = ['interpolate', ['linear'], ['zoom'], 12, 2, 17, 8];
  // The first layer with text of the background: our streets go under it, to keep names readable.
  const firstText = map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id;
  const layout = { 'line-cap': 'round', 'line-join': 'round' } as const;

  // The dark edge of the selected street. Its filter starts empty, so it shows nothing.
  map.addLayer({
    id: 'selected-street',
    type: 'line',
    source: 'streets',
    filter: ['==', ['get', 'id'], ''],
    layout,
    paint: { 'line-color': '#1a1d21', 'line-width': ['interpolate', ['linear'], ['zoom'], 12, 8, 17, 16] },
  }, firstText);
  map.addLayer({
    id: 'streets',
    type: 'line',
    source: 'streets',
    layout,
    paint: {
      'line-color': color,
      'line-width': width,
      'line-opacity': ['case', ['to-boolean', ['get', 'namedAfter']], 1, 0.4],
    },
  }, firstText);
  // Invisible and wide, because a thin line is difficult to click.
  map.addLayer({
    id: 'click-area',
    type: 'line',
    source: 'streets',
    paint: { 'line-width': 16, 'line-opacity': 0 },
  });
}

// The background writes the street names in pale grey, which is hard to read on our colours.
function makeStreetNamesReadable() {
  for (const layer of map.getStyle().layers) {
    if (!layer.id.startsWith('highway-name')) continue;
    map.setPaintProperty(layer.id, 'text-color', '#1a1d21');
    map.setPaintProperty(layer.id, 'text-halo-color', 'white');
    map.setPaintProperty(layer.id, 'text-halo-width', 2);
  }
}

function addMouseEvents(onStreetClick: (id: string) => void) {
  const popup = new Popup({ closeButton: false, closeOnClick: false, offset: 10 });

  map.on('mousemove', 'click-area', (event) => {
    const { name, namedAfter } = event.features![0].properties as StreetSummary;
    map.getCanvas().style.cursor = 'pointer';
    popup.setLngLat(event.lngLat).setText(namedAfter ? `${name} · ${namedAfter}` : name).addTo(map);
  });
  map.on('mouseleave', 'click-area', () => {
    map.getCanvas().style.cursor = '';
    popup.remove();
  });
  map.on('click', 'click-area', (event) => onStreetClick(event.features![0].properties.id));
}

export function showStreets(newStreets: Streets) {
  streets = newStreets;
  map.getSource<GeoJSONSource>('streets')!.setData(streets);
}

export function highlightStreet(id: string) {
  map.setFilter('selected-street', ['==', ['get', 'id'], id]);
}

// For links such as /street/pam-0583, where the user has not chosen the street on the map.
export function moveToStreet(id: string) {
  const street = streets.features.find((feature) => feature.properties.id === id);
  if (!street) return;
  const bounds = new LngLatBounds();
  for (const line of street.geometry.coordinates) {
    for (const point of line) bounds.extend(point as [number, number]);
  }
  map.fitBounds(bounds, { padding: 80, maxZoom: 16 });
}
