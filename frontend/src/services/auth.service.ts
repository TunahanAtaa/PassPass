/**
 * Authentication Service
 *
 * Interacts with FastAPI /api/v1/auth endpoints:
 * - register: POST /api/v1/auth/register
 * - login: POST /api/v1/auth/login
 * - logout: POST /api/v1/auth/logout
 * - getMe: GET /api/v1/auth/me
 */

import { apiClient } from '../lib/api-client';
import type { LoginRequest, RegisterRequest, TokenResponse, UserResponse } from '../types/auth';

export const authService = {
  /**
   * Registers a new user with email and password.
   */
  async register(data: RegisterRequest): Promise<UserResponse> {
    return apiClient<UserResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
      skipAuth: true,
      skipVaultAuth: true,
    });
  },

  /**
   * Authenticates user credentials and retrieves JWT access token + vault session token.
   */
  async login(data: LoginRequest): Promise<TokenResponse> {
    return apiClient<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
      skipAuth: true,
      skipVaultAuth: true,
    });
  },

  /**
   * Revokes the vault session on the server (wipes the vault key from server memory).
   * Sends the Bearer JWT and the X-Vault-Token header from token storage, so it must
   * be called BEFORE local tokens are cleared.
   */
  async logout(): Promise<void> {
    await apiClient<void>('/api/v1/auth/logout', {
      method: 'POST',
    });
  },

  /**
   * Fetches profile of currently authenticated user using Bearer token.
   */
  async getMe(): Promise<UserResponse> {
    return apiClient<UserResponse>('/api/v1/auth/me', {
      method: 'GET',
    });
  },
};
