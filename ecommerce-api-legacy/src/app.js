const crypto = require('crypto');
const express = require('express');

const { createDatabase } = require('./database/connection');
const { createSchema } = require('./database/schema');
const { seed } = require('./database/seed');

const UserModel = require('./models/user.model');
const CourseModel = require('./models/course.model');
const EnrollmentModel = require('./models/enrollment.model');
const PaymentModel = require('./models/payment.model');
const AuditLogModel = require('./models/auditLog.model');

const PaymentGatewayService = require('./services/paymentGateway.service');

const CheckoutController = require('./controllers/checkout.controller');
const ReportController = require('./controllers/report.controller');
const UserController = require('./controllers/user.controller');

const checkoutRoutes = require('./routes/checkout.routes');
const reportRoutes = require('./routes/report.routes');
const userRoutes = require('./routes/user.routes');

const { createRequireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');

function resolveAdminToken(settings, logger) {
    if (settings.adminToken) return settings.adminToken;
    const generated = crypto.randomBytes(24).toString('hex');
    logger.warn(`ADMIN_TOKEN não definido; token gerado para esta execução: ${generated}`);
    return generated;
}

/** Composition root: monta dependências, rotas e middlewares. */
async function createApp({ settings, logger }) {
    const db = createDatabase(settings.databasePath);
    await createSchema(db);
    await seed(db);

    const userModel = new UserModel(db);
    const courseModel = new CourseModel(db);
    const enrollmentModel = new EnrollmentModel(db);
    const paymentModel = new PaymentModel(db);
    const auditLogModel = new AuditLogModel(db);

    const paymentGateway = new PaymentGatewayService({ apiKey: settings.paymentGatewayKey, logger });

    const checkoutController = new CheckoutController({
        db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway,
    });
    const reportController = new ReportController({ courseModel });
    const userController = new UserController({ db, userModel, enrollmentModel, paymentModel, auditLogModel });

    const requireAdmin = createRequireAdmin(resolveAdminToken(settings, logger));

    const app = express();
    app.use(express.json());
    app.use(checkoutRoutes(checkoutController));
    app.use(reportRoutes(reportController, requireAdmin));
    app.use(userRoutes(userController, requireAdmin));
    app.use(createErrorHandler(logger));

    return { app, db };
}

module.exports = { createApp };
