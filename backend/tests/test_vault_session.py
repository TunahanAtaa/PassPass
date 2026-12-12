"""Unit tests for the in-memory vault session store (revoke ownership + zeroing)."""

import uuid
from datetime import datetime, timedelta, timezone

from app.core.vault_session import VaultSessionStore

KEY = bytes(range(32))


def _stored_buffer(store: VaultSessionStore, token: str) -> bytearray:
    return store._sessions[token].vault_key


class TestVaultKeyStorage:

    def test_key_stored_as_bytearray(self):
        store = VaultSessionStore()
        token = store.create(uuid.uuid4(), KEY)
        assert isinstance(_stored_buffer(store, token), bytearray)

    def test_get_returns_immutable_bytes_copy(self):
        store = VaultSessionStore()
        user_id = uuid.uuid4()
        token = store.create(user_id, KEY)

        key = store.get(token, user_id)
        assert type(key) is bytes
        assert key == KEY
        # Returned value is a copy, not the stored buffer
        assert key is not _stored_buffer(store, token)


class TestRevoke:

    def test_revoke_own_session(self):
        store = VaultSessionStore()
        user_id = uuid.uuid4()
        token = store.create(user_id, KEY)

        assert store.revoke(token, user_id) is True
        assert store.get(token, user_id) is None

    def test_revoke_zeroes_key_in_place(self):
        store = VaultSessionStore()
        user_id = uuid.uuid4()
        token = store.create(user_id, KEY)
        buf = _stored_buffer(store, token)

        store.revoke(token, user_id)

        assert buf == bytearray(len(KEY))  # same object, now all zeros

    def test_cannot_revoke_other_users_session(self):
        store = VaultSessionStore()
        owner, attacker = uuid.uuid4(), uuid.uuid4()
        token = store.create(owner, KEY)
        buf = _stored_buffer(store, token)

        assert store.revoke(token, attacker) is False
        assert store.get(token, owner) == KEY
        assert buf == bytearray(KEY)

    def test_revoke_unknown_token_is_noop(self):
        store = VaultSessionStore()
        assert store.revoke("does-not-exist", uuid.uuid4()) is False


class TestExpiry:

    def _expire(self, store: VaultSessionStore, token: str) -> None:
        store._sessions[token].expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)

    def test_cleanup_expired_zeroes_key(self):
        store = VaultSessionStore()
        token = store.create(uuid.uuid4(), KEY)
        buf = _stored_buffer(store, token)
        self._expire(store, token)

        # create() runs _cleanup_expired opportunistically
        store.create(uuid.uuid4(), KEY)

        assert token not in store._sessions
        assert buf == bytearray(len(KEY))

    def test_get_expired_session_zeroes_key(self):
        store = VaultSessionStore()
        user_id = uuid.uuid4()
        token = store.create(user_id, KEY)
        buf = _stored_buffer(store, token)
        self._expire(store, token)

        assert store.get(token, user_id) is None
        assert buf == bytearray(len(KEY))
