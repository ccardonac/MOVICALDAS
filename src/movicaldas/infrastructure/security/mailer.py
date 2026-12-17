"""Correo transaccional de recuperación. El token viaja en un fragmento URL."""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from movicaldas.shared.config import Settings

logger = logging.getLogger(__name__)


def send_recovery_email(settings: Settings, recipient: str, token: str) -> None:
    """Envía un enlace de uso único sin escribir la dirección o el token en logs."""
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = recipient
    message["Subject"] = "Recuperación de cuenta MOVICALDAS"
    message.set_content(
        "Usa este enlace para cambiar tu contraseña en MOVICALDAS. Vence en 20 minutos.\n\n"
        f"{settings.public_origin}/#reset-token={token}\n\n"
        "Si no solicitaste el cambio, puedes ignorar este mensaje."
    )
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as connection:
            if settings.smtp_starttls:
                connection.starttls(context=ssl.create_default_context())
            if settings.smtp_username:
                connection.login(settings.smtp_username, settings.smtp_password)
            connection.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.warning("El proveedor SMTP no pudo entregar un mensaje de recuperación.")
