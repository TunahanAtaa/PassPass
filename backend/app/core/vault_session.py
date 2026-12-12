"""Server-side in-memory vault session store.

Manages the lifecycle of derived vault encryption keys in memory.
When a user logs in, their vault key is derived from their password via KDF
and stored here, associated with a unique vault_token (UUID).

The vault_token is returned to the client as an opaque session identifier.
It is NOT the encryption key itself — the key never leaves the server.

Architecture:
    Login → KDF(password, salt) → vault_key
         → vault_session.create(user_id, vault_key) → vault_token
         → client receives vault_token (opaque UUID)

    CRUD request → X-Vault-Token header → vault_session.get(token, user_id) → key
                 → encrypt/decrypt with key

Security guarantees:
    - Encryption keys are stored only in server memory, never on disk/DB.
    - Each vault_token is bound to a specific user_id (cross-user access denied).
    - Sessions expire automatically (TTL matches JWT expiration).
    - Revocation removes the key from memory immediately.

Limitations (acceptable for current architecture):
    - In-memory store is lost on server restart (users must re-login).
    - Not suitable for multi-process/multi-server deployments without
      a shared session backend (e.g., Redis). This is documented for
      future improvement.
"""

import uuid
import threading
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass

from app.core.config import settings


@dataclass
class _VaultSession:
    """Internal session record holding a vault key and metadata."""
    user_id: uuid.UUID
    vault_key: bytearray  # mutable so it can be zeroed in place
    expires_at: datetime


def _zero(buf: bytearray) -> None:
    """Overwrite a bytearray with zeros in place.

    Best-effort: copies handed out by get() (immutable bytes) and the
    original KDF output cannot be wiped, but the long-lived copy held by
    the store is cleared.
    """
    for i in range(len(buf)):
        buf[i] = 0


class VaultSessionStore:
    """Thread-safe in-memory store for vault encryption keys.

    Usage:
        store = VaultSessionStore()
        token = store.create(user_id, vault_key)
        key = store.get(token, user_id)   # Returns key or None
        store.revoke(token, user_id)      # Explicit cleanup
    """

    def __init__(self) -> None:
        self._sessions: dict[str, _VaultSession] = {}
        self._lock = threading.Lock()

    def create(self, user_id: uuid.UUID, vault_key: bytes) -> str:
        """Store a vault key and return its session token.

        Args:
            user_id: The authenticated user's ID.
            vault_key: The derived 32-byte vault encryption key.

        Returns:
            A UUID string (vault_token) that the client uses to reference
            this session. This token is NOT the encryption key.
        """
        vault_token = uuid.uuid4().hex
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )

        with self._lock:
            # Clean expired sessions opportunistically
            self._cleanup_expired()

            self._sessions[vault_token] = _VaultSession(
                user_id=user_id,
                vault_key=bytearray(vault_key),
                expires_at=expires_at,
            )

        return vault_token

    def get(self, vault_token: str, user_id: uuid.UUID) -> bytes | None:
        """Retrieve a vault key by token, with user ownership verification.

        Returns the vault key only if:
            1. The token exists in the store.
            2. The session has not expired.
            3. The user_id matches the session's user_id.

        Args:
            vault_token: The session token from the client.
            user_id: The authenticated user's ID (from JWT).

        Returns:
            The 32-byte vault encryption key, or None if the session
            is invalid, expired, or belongs to a different user.
        """
        with self._lock:
            session = self._sessions.get(vault_token)

            if session is None:
                return None

            # Check expiration
            if datetime.now(timezone.utc) >= session.expires_at:
                del self._sessions[vault_token]
                _zero(session.vault_key)
                return None

            # Ownership verification: prevent cross-user access
            if session.user_id != user_id:
                return None

            return bytes(session.vault_key)

    def revoke(self, vault_token: str, user_id: uuid.UUID) -> bool:
        """Remove a vault session, zeroing the key in place.

        The session is only revoked if it belongs to ``user_id``, so a user
        cannot terminate another user's vault session.

        Args:
            vault_token: The session token to revoke.
            user_id: The authenticated user's ID (from JWT).

        Returns:
            True if a session was revoked, False otherwise.
        """
        with self._lock:
            session = self._sessions.get(vault_token)
            if session is None or session.user_id != user_id:
                return False
            del self._sessions[vault_token]
            _zero(session.vault_key)
            return True

    def _cleanup_expired(self) -> None:
        """Remove all expired sessions. Must be called under lock."""
        now = datetime.now(timezone.utc)
        expired_tokens = [
            token for token, session in self._sessions.items()
            if now >= session.expires_at
        ]
        for token in expired_tokens:
            session = self._sessions.pop(token)
            _zero(session.vault_key)


# Module-level singleton instance
vault_session_store = VaultSessionStore()
