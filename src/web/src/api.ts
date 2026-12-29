// All the calls to the gateway live in this file.
const GATEWAY_URL = 'http://localhost:3000';

export interface ServiceHealth {
  status: 'ok' | 'down';
  dataStore?: string;
}

export async function getHealth(): Promise<Record<string, ServiceHealth>> {
  const response = await fetch(`${GATEWAY_URL}/api/health`);
  if (!response.ok) throw new Error(`The gateway answered ${response.status}`);
  return response.json();
}
