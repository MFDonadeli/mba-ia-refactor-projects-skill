const nodeEnv = process.env.NODE_ENV || 'development';

const settings = {
    nodeEnv,
    isProduction: nodeEnv === 'production',
    port: Number(process.env.PORT || 3000),
    databasePath: process.env.DATABASE_PATH || ':memory:',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
    adminToken: process.env.ADMIN_TOKEN || '',
    logLevel: process.env.LOG_LEVEL || 'info',
};

if (!Number.isInteger(settings.port) || settings.port <= 0) {
    throw new Error('PORT inválida');
}

if (settings.isProduction && !settings.adminToken) {
    throw new Error('ADMIN_TOKEN é obrigatório em produção');
}

module.exports = settings;
