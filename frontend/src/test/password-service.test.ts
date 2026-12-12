import { describe, it, expect, vi, beforeEach } from 'vitest';
import { passwordService } from '../services/password.service';
import { tokenStorage } from '../utils/token-storage';

// List and delete require a live vault session on the backend, so the
// X-Vault-Token header must be sent with them (not only with decrypting calls).
describe('passwordService vault-session headers', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    tokenStorage.setTokens('jwt-abc', 'vault-xyz');
  });

  const expectVaultHeaders = (fetchSpy: ReturnType<typeof vi.spyOn>, url: string, method: string) => {
    expect(fetchSpy).toHaveBeenCalledWith(
      url,
      expect.objectContaining({
        method,
        headers: expect.objectContaining({
          Authorization: 'Bearer jwt-abc',
          'X-Vault-Token': 'vault-xyz',
        }),
      })
    );
  };

  it('listPasswords sends X-Vault-Token', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ items: [], count: 0 }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    await passwordService.listPasswords();

    expectVaultHeaders(fetchSpy, 'http://localhost:8000/api/v1/passwords', 'GET');
  });

  it('deletePassword sends X-Vault-Token', async () => {
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(null, { status: 204 }));

    await passwordService.deletePassword('entry-1');

    expectVaultHeaders(fetchSpy, 'http://localhost:8000/api/v1/passwords/entry-1', 'DELETE');
  });
});
