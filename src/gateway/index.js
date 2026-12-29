// API gateway: the only backend service that the browser can reach.
import Fastify from 'fastify';
import cors from '@fastify/cors';

const services = {
  streets: process.env.STREETS_URL,
  assistant: process.env.ASSISTANT_URL,
  community: process.env.COMMUNITY_URL,
};

const app = Fastify({ logger: true });

// The web client is served from another port, so the browser needs permission to call us.
await app.register(cors, { origin: process.env.WEB_ORIGIN });

async function checkService(url) {
  try {
    const response = await fetch(`${url}/health`, { signal: AbortSignal.timeout(5000) });
    return response.ok ? await response.json() : { status: 'down' };
  } catch {
    // One broken service must not break the whole answer.
    return { status: 'down' };
  }
}

// Asks the three services at the same time and joins their answers.
app.get('/api/health', async () => {
  const [streets, assistant, community] = await Promise.all([
    checkService(services.streets),
    checkService(services.assistant),
    checkService(services.community),
  ]);
  return { gateway: { status: 'ok' }, streets, assistant, community };
});

await app.listen({ host: '0.0.0.0', port: 3000 });
