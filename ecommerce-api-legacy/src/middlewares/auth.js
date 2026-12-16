const crypto = require('crypto');
const { UnauthorizedError } = require('../utils/errors');

const BEARER_PREFIX = 'Bearer ';

function safeEqual(a, b) {
    const left = crypto.createHash('sha256').update(a).digest();
    const right = crypto.createHash('sha256').update(b).digest();
    return crypto.timingSafeEqual(left, right);
}

/** Exige o token de administrador (ADMIN_TOKEN) no header Authorization: Bearer <token>. */
function createRequireAdmin(adminToken) {
    return function requireAdmin(req, res, next) {
        const header = req.headers.authorization || '';
        if (!header.startsWith(BEARER_PREFIX)) return next(new UnauthorizedError());
        const token = header.slice(BEARER_PREFIX.length).trim();
        if (!token || !safeEqual(token, adminToken)) return next(new UnauthorizedError());
        next();
    };
}

module.exports = { createRequireAdmin };
