
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.db.database import SessionLocal
from app.models.rate_limit import RateLimitRecord


LOGIN_IP_LIMIT = 20
LOGIN_IDENTIFIER_LIMIT = 5
LOGIN_WINDOW_SECONDS = 60

REGISTRATION_IP_LIMIT = 3
REGISTRATION_WINDOW_SECONDS = 60 * 60


class RateLimitExceededError(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = max(1, retry_after)
        super().__init__("Too many requests.")


def _hash_identifier(scope: str, identifier: str) -> str:
    secret = settings.JWT_SECRET_KEY.get_secret_value().encode("utf-8")
    message = f"{scope}:{identifier}".encode("utf-8")

    return hmac.new(
        secret,
        message,
        hashlib.sha256,
    ).hexdigest()


def _consume_limit(
    scope: str,
    identifier: str,
    limit: int,
    window_seconds: int,
) -> None:
    now = datetime.now(timezone.utc)
    window_timestamp = int(now.timestamp()) // window_seconds
    window_start = datetime.fromtimestamp(
        window_timestamp * window_seconds,
        tz=timezone.utc,
    )
    expires_at = window_start + timedelta(seconds=window_seconds)

    key_hash = _hash_identifier(scope, identifier)

    statement = (
        insert(RateLimitRecord)
        .values(
            scope=scope,
            key_hash=key_hash,
            window_start=window_start,
            request_count=1,
            expires_at=expires_at,
        )
        .on_conflict_do_update(
            constraint="uq_rate_limit_scope_key_window",
            set_={
                "request_count": RateLimitRecord.request_count + 1,
                "updated_at": now,
            },
        )
        .returning(RateLimitRecord.request_count)
    )

    with SessionLocal.begin() as db:
        request_count = db.execute(statement).scalar_one()

    if request_count > limit:
        retry_after = int((expires_at - now).total_seconds()) + 1
        raise RateLimitExceededError(retry_after)


def enforce_login_rate_limit(
    client_identifier: str,
    normalized_email: str,
) -> None:
    _consume_limit(
        scope="login_ip",
        identifier=client_identifier,
        limit=LOGIN_IP_LIMIT,
        window_seconds=LOGIN_WINDOW_SECONDS,
    )

    _consume_limit(
        scope="login_identifier",
        identifier=f"{client_identifier}:{normalized_email}",
        limit=LOGIN_IDENTIFIER_LIMIT,
        window_seconds=LOGIN_WINDOW_SECONDS,
    )


def enforce_registration_rate_limit(
    client_identifier: str,
) -> None:
    _consume_limit(
        scope="registration_ip",
        identifier=client_identifier,
        limit=REGISTRATION_IP_LIMIT,
        window_seconds=REGISTRATION_WINDOW_SECONDS,
    )
