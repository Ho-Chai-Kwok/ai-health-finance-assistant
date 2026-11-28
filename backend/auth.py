"""Who is calling? Verifies Supabase Auth sign-ins.

The front end signs people in with Supabase Auth (email + password) and
sends the session's access token as `Authorization: Bearer <token>`. Here
we check that token's signature against the project's published signing
keys (JWKS, ES256), its audience and issuer, and read the user id (`sub`).
No call to Supabase per request, and no passwords ever reach this server.

SUPABASE_URL (e.g. https://abc.supabase.co) turns this on. Without it
(local development), every request is treated as one shared user.
"""
import os

import jwt
from jwt import PyJWKClient

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
ENABLED = bool(SUPABASE_URL)

_jwks = PyJWKClient(f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json", cache_keys=True) if ENABLED else None


class AuthError(Exception):
    pass


def user_id_from_header(authorization):
    """The signed-in user's id, None when auth is off, AuthError otherwise."""
    if not ENABLED:
        return None
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("Please sign in to save and see your meals.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        key = _jwks.get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=f"{SUPABASE_URL}/auth/v1",
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("Your session has expired. Please sign in again.")
    except Exception:
        raise AuthError("Please sign in again.")
    return claims["sub"]
