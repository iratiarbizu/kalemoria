// API gateway: the only backend service that the browser can reach.
import Fastify from 'fastify';
import cors from '@fastify/cors';
import swagger from '@fastify/swagger';
import swaggerUi from '@fastify/swagger-ui';

const services = {
  streets: process.env.STREETS_URL,
  assistant: process.env.ASSISTANT_URL,
  community: process.env.COMMUNITY_URL,
};

const app = Fastify({ logger: true });

// The web client is served from another port, so the browser needs permission to call us.
await app.register(cors, { origin: process.env.WEB_ORIGIN });

// Interactive documentation of the API, made from the file openapi.yaml.
await app.register(swagger, { mode: 'static', specification: { path: './openapi.yaml' } });
await app.register(swaggerUi, { routePrefix: '/docs' });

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

// Sends the request to a private service and returns its answer to the browser.
// The service uses the same address without /api: /api/streets?gender=female -> /streets?gender=female
async function forward(serviceUrl, request, reply) {
  const path = request.url.replace('/api', '');
  try {
    const response = await fetch(serviceUrl + path, { signal: AbortSignal.timeout(10000) });
    return reply.code(response.status).send(await response.json());
  } catch (error) {
    request.log.error(error);
    return reply.code(503).send({ detail: 'This service is not available now. Try again later.' });
  }
}

// Only the addresses in this list are public.
const streetsPaths = ['/api/streets', '/api/streets/:id', '/api/honorees/:id', '/api/stats'];
for (const path of streetsPaths) {
  app.get(path, (request, reply) => forward(services.streets, request, reply));
}

await app.listen({ host: '0.0.0.0', port: 3000 });
