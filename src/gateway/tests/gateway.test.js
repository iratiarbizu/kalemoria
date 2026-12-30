// These tests call the running gateway, so all the services must be started.
import { test } from 'node:test';
import assert from 'node:assert/strict';

const GATEWAY_URL = 'http://localhost:3000';

test('a street arrives from the streets service', async () => {
  const response = await fetch(`${GATEWAY_URL}/api/streets/pam-0583`);
  const street = await response.json();
  assert.equal(response.status, 200);
  assert.equal(street.honoree.name, 'Pablo Sarasate');
});

test('the filters reach the streets service', async () => {
  const response = await fetch(`${GATEWAY_URL}/api/streets?category=person&gender=female`);
  const { features } = await response.json();
  assert.ok(features.length > 0);
  assert.ok(features.every((street) => street.properties.gender === 'female'));
});

test('the errors of the service reach the browser', async () => {
  const response = await fetch(`${GATEWAY_URL}/api/streets/pam-9999`);
  assert.equal(response.status, 404);
});

test('the documentation is published', async () => {
  const response = await fetch(`${GATEWAY_URL}/docs/json`);
  const documentation = await response.json();
  assert.equal(documentation.openapi, '3.1.0');
});
