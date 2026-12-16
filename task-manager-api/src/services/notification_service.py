"""Integração externa de e-mail (SMTP). Desativada enquanto SMTP_HOST não for configurado."""
import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, host, port, user, password, smtp_factory=smtplib.SMTP):
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._smtp_factory = smtp_factory

    @property
    def enabled(self):
        return bool(self._host)

    def send_email(self, recipient, subject, body):
        if not self.enabled:
            logger.debug("SMTP não configurado; e-mail '%s' não enviado", subject)
            return False
        message = EmailMessage()
        message["From"] = self._user
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        try:
            with self._smtp_factory(self._host, self._port) as server:
                server.starttls()
                if self._user:
                    server.login(self._user, self._password)
                server.send_message(message)
        except (smtplib.SMTPException, OSError):
            logger.exception("Falha ao enviar e-mail para o usuário")
            return False
        logger.info("E-mail '%s' enviado", subject)
        return True

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        return self.send_email(user.email, subject, body)
