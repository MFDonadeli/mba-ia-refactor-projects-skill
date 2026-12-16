const { PAYMENT_STATUS } = require('../models/payment.model');

const UNKNOWN_STUDENT = 'Unknown';

class ReportController {
    constructor({ courseModel }) {
        this.courseModel = courseModel;
    }

    async financialReport() {
        const rows = await this.courseModel.findAllWithEnrollmentsAndPayments();
        const reportByCourse = new Map();

        for (const row of rows) {
            if (!reportByCourse.has(row.course_id)) {
                reportByCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
            }
            const courseData = reportByCourse.get(row.course_id);
            if (row.enrollment_id === null) continue;

            if (row.payment_status === PAYMENT_STATUS.PAID) {
                courseData.revenue += row.payment_amount;
            }
            courseData.students.push({
                student: row.student_name ?? UNKNOWN_STUDENT,
                paid: row.payment_amount ?? 0,
            });
        }

        return [...reportByCourse.values()];
    }
}

module.exports = ReportController;
