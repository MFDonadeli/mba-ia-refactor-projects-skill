const sqlite3 = require('sqlite3');

/**
 * Cria a conexão SQLite e expõe helpers baseados em Promise.
 * Transações são serializadas por uma fila, pois a conexão é única.
 */
function createDatabase(databasePath) {
    const raw = new sqlite3.Database(databasePath);
    let queue = Promise.resolve();

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

    const get = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });

    const all = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    const exec = (sql) => new Promise((resolve, reject) => {
        raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    });

    function transaction(work) {
        const result = queue.then(async () => {
            await exec('BEGIN');
            try {
                const value = await work();
                await exec('COMMIT');
                return value;
            } catch (err) {
                await exec('ROLLBACK').catch(() => {});
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    }

    const close = () => new Promise((resolve, reject) => {
        raw.close((err) => (err ? reject(err) : resolve()));
    });

    return { run, get, all, exec, transaction, close };
}

module.exports = { createDatabase };
