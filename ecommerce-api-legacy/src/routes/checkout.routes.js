const { Router } = require('express');
const { asyncHandler } = require('../utils/asyncHandler');

module.exports = (checkoutController) => {
    const router = Router();
    router.post('/api/checkout', asyncHandler(async (req, res) => {
        res.status(200).json(await checkoutController.checkout(req.body));
    }));
    return router;
};
