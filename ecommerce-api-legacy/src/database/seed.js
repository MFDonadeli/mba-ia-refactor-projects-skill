const { hashPassword } = require('../utils/password');
const { PAYMENT_STATUS } = require('../models/payment.model');

/** Dados iniciais de teste (mesmos do projeto original; senha agora em hash). */
async function seed(db) {
    const existing = await db.get('SELECT COUNT(*) AS total FROM users');
    if (existing.total > 0) return;

    await db.transaction(async () => {
        await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', hashPassword('123')]);
        await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?), (?, ?, ?)',
            ['Clean Architecture', 997.0, 1, 'Docker', 497.0, 1]);
        await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [1, 1]);
        await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [1, 997.0, PAYMENT_STATUS.PAID]);
    });
}

module.exports = { seed };
