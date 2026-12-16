const { Router } = require('express');
const { asyncHandler } = require('../utils/asyncHandler');

module.exports = (reportController, requireAdmin) => {
    const router = Router();
    router.get('/api/admin/financial-report', requireAdmin, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport());
    }));
    return router;
};
