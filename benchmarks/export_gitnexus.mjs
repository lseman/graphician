// Read native facts after timing; no extraction or query-policy changes.
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const require = createRequire(pathToFileURL(process.argv[2] + '/package.json'));
const { Database, Connection } = require('@ladybugdb/core');
const db = new Database(process.argv[3], 512 * 1024 * 1024, true, true);
const connection = new Connection(db);
try {
  const nodes = await (await connection.query('MATCH (n) RETURN n')).getAll();
  const edges = await (await connection.query(
    'MATCH (a)-[r:CodeRelation]->(b) RETURN a.id AS source, b.id AS target, r.type AS kind'
  )).getAll();
  process.stdout.write(JSON.stringify({nodes: nodes.map(row => row.n), edges},
    (_, value) => typeof value === 'bigint' ? Number(value) : value));
} finally {
  await connection.close();
  await db.close();
}
