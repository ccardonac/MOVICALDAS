"""Adaptador Argon2id y derivados de las credenciales opacas."""

from hashlib import sha256
from hmac import new as new_hmac
from secrets import token_urlsafe

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type


class ArgonCredentials:
    """Verifica contraseñas con Argon2id y genera valores aleatorios de 256 bits."""

    def __init__(self) -> None:
        self.hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, type=Type.ID)
        # Equipara el costo de comprobar credenciales para una cuenta desconocida.
        self.dummy_hash = self.hasher.hash(token_urlsafe(32))

    def hash_password(self, password: str) -> str:
        """Calcula un hash salado utilizando los parámetros de la instalación."""
        return self.hasher.hash(password)

    def verify(self, password_hash: str | None, password: str) -> bool:
        """Responde de forma uniforme ante contraseñas incorrectas o cuentas ausentes."""
        try:
            return self.hasher.verify(password_hash or self.dummy_hash, password) and bool(
                password_hash
            )
        except (VerificationError, InvalidHashError):
            return False

    def new_token(self) -> str:
        """Crea un valor aleatorio apto para cookies y enlaces."""
        return token_urlsafe(32)

    def digest(self, token: str) -> str:
        """Deriva el identificador persistente sin guardar el secreto de sesión."""
        return sha256(token.encode()).hexdigest()

    def csrf(self, token: str) -> str:
        """Deriva un valor de CSRF distinto de la cookie HTTPOnly."""
        return new_hmac(token.encode(), b"movicaldas/csrf/v1", sha256).hexdigest()
