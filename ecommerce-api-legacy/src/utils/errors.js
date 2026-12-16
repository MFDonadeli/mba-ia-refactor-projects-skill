class AppError extends Error {
    constructor(message, status = 400) {
        super(message);
        this.status = status;
    }
}

class ValidationError extends AppError {
    constructor(message = 'Bad Request') { super(message, 400); }
}

class UnauthorizedError extends AppError {
    constructor(message = 'Unauthorized') { super(message, 401); }
}

class NotFoundError extends AppError {
    constructor(message = 'Not Found') { super(message, 404); }
}

class PaymentDeclinedError extends AppError {
    constructor(message = 'Pagamento recusado') { super(message, 400); }
}

module.exports = { AppError, ValidationError, UnauthorizedError, NotFoundError, PaymentDeclinedError };
