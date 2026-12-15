const chunkBytes = 512 * 1024;
const storageLimit = 128 * 1024 * 1024;
const filesTable = 'eskala_planos_archivos';
const chunksTable = 'eskala_planos_fragmentos';

export class PlanStorageFull extends Error {
  constructor() {
    super('Se alcanzó el espacio reservado para planos en ESKALA.');
    this.name = 'PlanStorageFull';
  }
}

export async function planStorage(db) {
  // Keep the existing permissions tables independent from PDF writes.
  await db.batch([
    db.prepare(`CREATE TABLE IF NOT EXISTS ${filesTable} (
      path TEXT PRIMARY KEY, version TEXT NOT NULL, size INTEGER NOT NULL, manifest TEXT
    )`),
    db.prepare(`CREATE TABLE IF NOT EXISTS ${chunksTable} (
      path TEXT NOT NULL REFERENCES ${filesTable}(path) ON DELETE CASCADE,
      part INTEGER NOT NULL, bytes BLOB NOT NULL, PRIMARY KEY (path, part)
    )`),
  ]);

  async function get(path) {
    const row = await db.prepare(`SELECT version, size, manifest FROM ${filesTable} WHERE path=?`).bind(path).first();
    if (!row) return null;
    const asset = {etag: row.version, size: row.size};
    if (row.manifest !== null) return {...asset, json: () => JSON.parse(row.manifest)};
    let part = 0;
    let remaining = row.size;
    return {
      ...asset,
      body: new ReadableStream({
        async pull(controller) {
          const item = await db.prepare(`SELECT bytes FROM ${chunksTable} WHERE path=? AND part=?`)
            .bind(path, part).first();
          const bytes = item && new Uint8Array(item.bytes);
          if (!bytes || bytes.length !== Math.min(chunkBytes, remaining)) {
            controller.error(new Error('El PDF no se pudo leer completo.'));
            return;
          }
          controller.enqueue(bytes);
          part += 1;
          remaining -= bytes.length;
          if (!remaining) controller.close();
        },
      }),
    };
  }

  async function put(path, content, options = {}) {
    const version = crypto.randomUUID();
    if (typeof content === 'string') {
      const size = new TextEncoder().encode(content).length;
      const expected = options.onlyIf;
      let statement;
      if (expected?.etagMatches) {
        statement = db.prepare(`UPDATE ${filesTable} SET version=?, size=?, manifest=? WHERE path=? AND version=?`)
          .bind(version, size, content, path, expected.etagMatches);
      } else {
        const conflict = expected
          ? 'DO NOTHING'
          : 'DO UPDATE SET version=excluded.version, size=excluded.size, manifest=excluded.manifest';
        statement = db.prepare(`INSERT INTO ${filesTable} (path,version,size,manifest) VALUES (?,?,?,?)
          ON CONFLICT(path) ${conflict}`).bind(path, version, size, content);
      }
      const result = await statement.run();
      return result.meta.changes ? {etag: version} : null;
    }

    const size = content.byteLength;
    const create = db.prepare(`INSERT INTO ${filesTable} (path, version, size, manifest)
      SELECT ?,?,?,NULL WHERE (SELECT COALESCE(SUM(size),0) FROM ${filesTable} WHERE manifest IS NULL)+?<=?`)
      .bind(path, version, size, size, storageLimit);
    const insert = db.prepare(`INSERT INTO ${chunksTable} (path, part, bytes)
      SELECT ?,?,? WHERE EXISTS (SELECT 1 FROM ${filesTable} WHERE path=? AND version=?)`);
    const fragments = [];
    for (let offset = 0, part = 0; offset < size; offset += chunkBytes, part += 1) {
      fragments.push(insert.bind(path, part, content.slice(offset, offset + chunkBytes), path, version));
    }
    const [result] = await db.batch([create, ...fragments]);
    if (!result.meta.changes) throw new PlanStorageFull();
    return {etag: version};
  }

  async function remove(paths) {
    if (!Array.isArray(paths)) paths = [paths];
    if (!paths.length) return;
    const statement = db.prepare(`DELETE FROM ${filesTable} WHERE path=?`);
    await db.batch(paths.map(path => statement.bind(path)));
  }

  return {get, put, delete: remove};
}
