import hashlib
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, Dict, Optional, Tuple, Union
import bcrypt
import jwt
from jwt import InvalidTokenError, PyJWKClient
from app.core.config import settings
from app.core.logging import logger

_PASSWORD_POLICY_RE = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,128}$")


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    access_jti: str
    refresh_jti: str
    token_family: str
    refresh_expires_at: datetime


def validate_password_strength(password: str) -> str:
    """Enforce baseline password complexity for registered/updated local accounts."""
    if not password or not _PASSWORD_POLICY_RE.match(password):
        raise ValueError(
            "Password must be 8-128 characters and include at least one uppercase letter, one lowercase letter, and one digit."
        )
    return password


def hash_token_value(raw_token: str) -> str:
    """Hash opaque session/reset tokens with SHA-256 before persistence."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def get_password_hash(password: str) -> str:
    """Hash a plaintext password using bcrypt with work factor 12."""
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: Optional[str]) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    if not hashed_password or not plain_password:
        return False
    try:
        pwd_bytes = plain_password.encode("utf-8")[:72]
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(pwd_bytes, hash_bytes)
    except Exception:
        return False


def create_access_token(
    subject: Union[str, Any],
    role: str = "citizen",
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[Dict[str, Any]] = None,
    jti: Optional[str] = None,
) -> str:
    """Create a signed local JWT access token with strict issuer/audience/type claims."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    token_jti = jti or uuid.uuid4().hex

    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": "access",
        "jti": token_jti,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        to_encode.update(extra_claims)

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(
    subject: Union[str, Any],
    role: str = "citizen",
    expires_delta: Optional[timedelta] = None,
    jti: Optional[str] = None,
    token_family: Optional[str] = None,
) -> str:
    """Create a signed local JWT refresh token bound to a token family."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    token_jti = jti or uuid.uuid4().hex
    family = token_family or uuid.uuid4().hex

    to_encode = {
        "sub": str(subject),
        "role": role,
        "type": "refresh",
        "jti": token_jti,
        "fam": family,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_token_pair(
    subject: Union[str, Any],
    role: str = "citizen",
    token_family: Optional[str] = None,
) -> TokenPair:
    """Create an access/refresh token pair with shared family metadata for rotation tracking."""
    access_jti = uuid.uuid4().hex
    refresh_jti = uuid.uuid4().hex
    family = token_family or uuid.uuid4().hex
    refresh_expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    access_token = create_access_token(subject=subject, role=role, jti=access_jti)
    refresh_token = create_refresh_token(
        subject=subject,
        role=role,
        jti=refresh_jti,
        token_family=family,
    )
    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        access_jti=access_jti,
        refresh_jti=refresh_jti,
        token_family=family,
        refresh_expires_at=refresh_expires_at,
    )


def decode_local_token(token: str, expected_type: str = "access") -> Optional[Dict[str, Any]]:
    """Decode and strictly validate a backend-issued JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": ["exp", "iat", "sub", "type", "jti", "iss", "aud"]},
        )
        if payload.get("type") != expected_type:
            return None
        return payload
    except InvalidTokenError:
        return None


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_keys=True, lifespan=300)


def clear_jwks_cache() -> None:
    _get_jwks_client.cache_clear()


def decode_supabase_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify a Supabase Auth JWT via JWKS (RS256/ES256) or configured HS256 secret."""
    if not settings.SUPABASE_URL and not settings.SUPABASE_JWT_SECRET and not settings.SUPABASE_JWKS_URL:
        return None

    try:
        header = jwt.get_unverified_header(token)
    except InvalidTokenError:
        return None

    alg = header.get("alg")
    if not alg or alg.lower() == "none":
        return None

    expected_issuer = settings.effective_supabase_issuer or None
    expected_audience = settings.SUPABASE_JWT_AUDIENCE

    try:
        if alg in ("RS256", "ES256"):
            jwks_url = settings.effective_supabase_jwks_url
            if not jwks_url:
                return None
            jwk_client = _get_jwks_client(jwks_url)
            signing_key = jwk_client.get_signing_key_from_jwt(token)
            decode_kwargs: Dict[str, Any] = {
                "algorithms": [alg],
                "audience": expected_audience,
                "options": {"require": ["exp", "sub", "aud"]},
            }
            if expected_issuer:
                decode_kwargs["issuer"] = expected_issuer
            payload = jwt.decode(token, signing_key.key, **decode_kwargs)
        elif alg == "HS256":
            if not settings.SUPABASE_JWT_SECRET:
                return None
            decode_kwargs = {
                "algorithms": ["HS256"],
                "audience": expected_audience,
                "options": {"require": ["exp", "sub", "aud"]},
            }
            if expected_issuer:
                decode_kwargs["issuer"] = expected_issuer
            payload = jwt.decode(token, settings.SUPABASE_JWT_SECRET, **decode_kwargs)
        else:
            return None

        # Supabase access tokens carry role="authenticated" (never trust it for admin RBAC)
        if payload.get("role") not in ("authenticated", "anon"):
            return None
        return payload
    except InvalidTokenError as exc:
        logger.debug(f"Supabase JWT verification failed: {exc}")
        return None
    except Exception as exc:
        logger.warning(f"Unexpected error verifying Supabase JWT: {exc}")
        return None


def verify_bearer_token(token: str) -> Optional[Tuple[str, Dict[str, Any]]]:
    """
    Validate an incoming Bearer access token as either a local backend access JWT
    or a Supabase Auth JWT. Never accepts refresh tokens as access credentials.
    """
    if not token:
        return None
    try:
        header = jwt.get_unverified_header(token)
        unverified_claims = jwt.decode(token, options={"verify_signature": False})
    except InvalidTokenError:
        return None

    alg = header.get("alg", "")
    iss = unverified_claims.get("iss")

    if alg in ("RS256", "ES256"):
        claims = decode_supabase_token(token)
        return ("supabase", claims) if claims else None

    if alg == "HS256":
        if iss == settings.JWT_ISSUER:
            claims = decode_local_token(token, expected_type="access")
            return ("local", claims) if claims else None
        if settings.effective_supabase_issuer and iss == settings.effective_supabase_issuer:
            claims = decode_supabase_token(token)
            return ("supabase", claims) if claims else None
        if not iss and settings.SUPABASE_JWT_SECRET:
            claims = decode_supabase_token(token)
            return ("supabase", claims) if claims else None

    return None


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Backward-compatible helper decoding a valid local access or refresh token."""
    return decode_local_token(token, expected_type="access") or decode_local_token(
        token, expected_type="refresh"
    )
