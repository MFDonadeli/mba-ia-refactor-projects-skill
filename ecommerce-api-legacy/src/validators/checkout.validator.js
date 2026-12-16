const { ValidationError } = require('../utils/errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{4,19}$/;

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';
const isPositiveIntegerLike = (value) => /^\d+$/.test(String(value)) && Number(value) > 0;

/**
 * Valida o body do checkout e devolve os dados normalizados.
 * Mantém os nomes de campo do contrato (usr, eml, pwd, c_id, card).
 */
function validateCheckout(body) {
    if (!body || typeof body !== 'object') throw new ValidationError();
    const { usr, eml, pwd, c_id: courseId, card } = body;

    if (!usr || !eml || !courseId || !card) throw new ValidationError();
    if (!isNonEmptyString(usr) || !isNonEmptyString(eml) || !EMAIL_PATTERN.test(eml.trim())) {
        throw new ValidationError();
    }
    if (!isPositiveIntegerLike(courseId)) throw new ValidationError();
    if (typeof card !== 'string' && typeof card !== 'number') throw new ValidationError();
    const cardNumber = String(card).replace(/[\s-]/g, '');
    if (!CARD_PATTERN.test(cardNumber)) throw new ValidationError();
    if (pwd !== undefined && pwd !== null && !isNonEmptyString(pwd)) throw new ValidationError();

    return {
        name: usr.trim(),
        email: eml.trim(),
        password: pwd || null,
        courseId: Number(courseId),
        cardNumber,
    };
}

module.exports = { validateCheckout };
