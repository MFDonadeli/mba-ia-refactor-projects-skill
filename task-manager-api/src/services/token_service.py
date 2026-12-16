"""Emissão e verificação de tokens assinados (itsdangerous, já incluído no Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

TOKEN_SALT = "auth-token"


class InvalidTokenError(Exception):
    pass


class TokenService:
    def __init__(self, secret_key, max_age_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)
        self._max_age_seconds = max_age_seconds

    def generate(self, user):
        return self._serializer.dumps({"id": user.id})

    def read_user_id(self, token):
        try:
            payload = self._serializer.loads(token, max_age=self._max_age_seconds)
        except (BadSignature, SignatureExpired):
            raise InvalidTokenError() from None
        return payload.get("id")
