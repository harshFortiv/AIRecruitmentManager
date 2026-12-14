import hashlib
import hmac
import secrets


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Legacy password-hash helper retained for old profile compatibility only.

    Supabase Auth is the sole login/password provider; this hash is not used to
    authenticate users after the Supabase Auth migration.
    """
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    """Legacy verifier retained only for migration rollback tooling."""
    try:
        salt, expected = encoded.split(":", 1)
        actual = hash_password(password, bytes.fromhex(salt)).split(":", 1)[1]
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False
