const { Router } = require('express');
const { asyncHandler } = require('../utils/asyncHandler');

module.exports = (userController, requireAdmin) => {
    const router = Router();
    router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
        res.send(await userController.remove(req.params.id));
    }));
    return router;
};
