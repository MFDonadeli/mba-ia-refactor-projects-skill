const { validateCheckout } = require('../validators/checkout.validator');
const { NotFoundError, ValidationError, PaymentDeclinedError } = require('../utils/errors');
const { hashPassword } = require('../utils/password');
const { PAYMENT_STATUS } = require('../models/payment.model');

class CheckoutController {
    constructor({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway }) {
        Object.assign(this, { db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway });
    }

    async checkout(body) {
        const { name, email, password, courseId, cardNumber } = validateCheckout(body);

        const course = await this.courseModel.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const existingUser = await this.userModel.findIdByEmail(email);
        if (!existingUser && !password) throw new ValidationError();

        const status = this.paymentGateway.charge({ cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

        const enrollmentId = await this.db.transaction(async () => {
            const user = await this.userModel.findIdByEmail(email);
            const userId = user
                ? user.id
                : await this.userModel.create({ name, email, passwordHash: hashPassword(password) });

            const newEnrollmentId = await this.enrollmentModel.create({ userId, courseId });
            await this.paymentModel.create({ enrollmentId: newEnrollmentId, amount: course.price, status });
            await this.auditLogModel.record(`Checkout curso ${courseId} por ${userId}`);
            return newEnrollmentId;
        });

        return { msg: 'Sucesso', enrollment_id: enrollmentId };
    }
}

module.exports = CheckoutController;
