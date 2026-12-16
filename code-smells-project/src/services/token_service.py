"""Emissão e verificação de tokens assinados (itsdangerous, já incluído no Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

SALT_TOKEN = "auth-token"


class TokenInvalidoError(Exception):
    pass


class TokenService:
    def __init__(self, secret_key, max_age_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=SALT_TOKEN)
        self._max_age = max_age_seconds

    def gerar(self, usuario):
        return self._serializer.dumps({"id": usuario["id"], "tipo": usuario["tipo"]})

    def verificar(self, token):
        try:
            return self._serializer.loads(token, max_age=self._max_age)
        except (BadSignature, SignatureExpired) as err:
            raise TokenInvalidoError() from err
