class UserModel {
    constructor(db) {
        this.db = db;
    }

    findIdByEmail(email) {
        return this.db.get('SELECT id FROM users WHERE email = ?', [email]);
    }

    findById(userId) {
        return this.db.get('SELECT id, name, email FROM users WHERE id = ?', [userId]);
    }

    async create({ name, email, passwordHash }) {
        const { lastID } = await this.db.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
        return lastID;
    }

    async deleteById(userId) {
        const { changes } = await this.db.run('DELETE FROM users WHERE id = ?', [userId]);
        return changes;
    }
}

module.exports = UserModel;
