const settings = require('./config/settings');
const { createLogger } = require('./config/logger');
const { createApp } = require('./app');

const logger = createLogger(settings.logLevel);

createApp({ settings, logger })
    .then(({ app }) => {
        app.listen(settings.port, () => logger.info(`LMS API rodando na porta ${settings.port}`));
    })
    .catch((err) => {
        logger.error('Falha ao iniciar a aplicação:', err);
        process.exit(1);
    });
