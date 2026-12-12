import { describe, it, expect, vi, beforeEach } from 'vitest';
import { authService } from '../services/auth.service';
import { ApiError } from '../lib/api-client';
import { tokenStorage } from '../utils/token-storage';

describe('authService.logout', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('POSTs to /api/v1/auth/logout with Bearer and X-Vault-Token headers', async () => {
    tokenStorage.setTokens('jwt-123', 'vault-456');
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(null, { status: 204 }));

    await expect(authService.logout()).resolves.toBeUndefined();

    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/auth/logout',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer jwt-123',
          'X-Vault-Token': 'vault-456',
        }),
      })
    );
  });

  it('rejects with ApiError when the server responds with an error', async () => {
    tokenStorage.setTokens('expired-jwt', 'vault-456');
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'Could not validate credentials' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    await expect(authService.logout()).rejects.toBeInstanceOf(ApiError);
  });
});
