// Community service: users and saved routes.
import express from 'express';
import { MongoClient } from 'mongodb';

const mongo = new MongoClient(process.env.MONGO_URL, { serverSelectionTimeoutMS: 3000 });
const db = mongo.db();

const app = express();

// Check that the service can reach MongoDB.
// If the ping fails, Express answers with a 500 error and the gateway reports "down".
app.get('/health', async (request, response) => {
  await db.command({ ping: 1 });
  response.json({ status: 'ok', dataStore: 'MongoDB' });
});

app.listen(3000, () => console.log('Community service listening on port 3000'));
