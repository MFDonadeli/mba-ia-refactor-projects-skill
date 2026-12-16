const { ValidationError } = require('../utils/errors');

function validateUserId(rawId) {
    if (!/^\d+$/.test(String(rawId)) || Number(rawId) <= 0) throw new ValidationError();
    return Number(rawId);
}

module.exports = { validateUserId };
