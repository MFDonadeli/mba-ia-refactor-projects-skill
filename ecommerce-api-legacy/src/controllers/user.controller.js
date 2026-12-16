const { validateUserId } = require('../validators/user.validator');
const { NotFoundError } = require('../utils/errors');

class UserController {
    constructor({ db, userModel, enrollmentModel, paymentModel, auditLogModel }) {
        Object.assign(this, { db, userModel, enrollmentModel, paymentModel, auditLogModel });
    }

    /** Remove o usuário junto com suas matrículas e pagamentos, de forma atômica. */
    async remove(rawUserId) {
        const userId = validateUserId(rawUserId);

        await this.db.transaction(async () => {
            const user = await this.userModel.findById(userId);
            if (!user) throw new NotFoundError('Usuário não encontrado');

            await this.paymentModel.deleteByUserId(userId);
            await this.enrollmentModel.deleteByUserId(userId);
            await this.userModel.deleteById(userId);
            await this.auditLogModel.record(`Usuário ${userId} removido`);
        });

        return 'Usuário deletado';
    }
}

module.exports = UserController;
