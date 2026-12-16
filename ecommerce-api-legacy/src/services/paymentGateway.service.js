const { PAYMENT_STATUS } = require('../models/payment.model');

// Gateway simulado: cartões iniciados por este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';
const VISIBLE_CARD_DIGITS = 4;

class PaymentGatewayService {
    constructor({ apiKey, logger }) {
        this.apiKey = apiKey;
        this.logger = logger;
    }

    charge({ cardNumber, amount }) {
        this.logger.info(`Processando pagamento de ${amount} no cartão final ${cardNumber.slice(-VISIBLE_CARD_DIGITS)}`);
        return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }
}

module.exports = PaymentGatewayService;
