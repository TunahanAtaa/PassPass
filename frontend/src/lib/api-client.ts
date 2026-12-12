/**
 * PassPass Centralized API Client
 *
 * Configurable HTTP client managing base URLs, automatic auth headers,
 * and comprehensive error formatting for FastAPI responses.
 */

import { tokenStorage } from '../utils/token-storage';
import type { ApiValidationErrorDetail } from '../types/api';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export interface RequestOptions extends RequestInit {
  params?: Record<string, string>;
  skipAuth?: boolean;
  skipVaultAuth?: boolean;
}

export class ApiError extends Error {
  status: number;
  detail?: string | ApiValidationErrorDetail[];

  constructor(message: string, status: number, detail?: string | ApiValidationErrorDetail[]) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

/**
 * Extracts a human-readable error message from a FastAPI error response body.
 */
export function extractErrorMessage(errorData: unknown, status: number): { message: string; detail?: string | ApiValidationErrorDetail[] } {
  if (typeof errorData === 'object' && errorData !== null) {
    const data = errorData as Record<string, unknown>;

    // FastAPI HTTPException { "detail": "Invalid credentials" } or { "detail": "Email already registered" }
    if (typeof data.detail === 'string') {
      return { message: data.detail, detail: data.detail };
    }

    // FastAPI Validation Error { "detail": [{ "loc": [...], "msg": "...", "type": "..." }] }
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      const messages = (data.detail as ApiValidationErrorDetail[])
        .map((d) => d.msg.replace(/^Value error, /, ''))
        .filter(Boolean);
      const combinedMessage = messages.join('. ') || 'Validation error';
      return { message: combinedMessage, detail: data.detail as ApiValidationErrorDetail[] };
    }

    // Generic { "message": "..." }
    if (typeof data.message === 'string') {
      return { message: data.message };
    }
  }

  // HTTP status fallback messages
  switch (status) {
    case 400:
      return { message: 'Bad request' };
    case 401:
      return { message: 'Invalid credentials or session expired' };
    case 403:
      return { message: 'Access forbidden' };
    case 404:
      return { message: 'Resource not found' };
    case 409:
      return { message: 'A user with this email already exists' };
    case 422:
      return { message: 'Invalid input data' };
    case 500:
      return { message: 'Internal server error. Please try again later.' };
    default:
      return { message: `Request failed with status ${status}` };
  }
}

export async function apiClient<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { params, headers, skipAuth = false, skipVaultAuth = false, ...customConfig } = options;

  let url = `${API_BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  if (params) {
    const searchParams = new URLSearchParams(params);
    url += `?${searchParams.toString()}`;
  }

  const defaultHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  };

  // Inject Authorization header if token exists and not skipped
  if (!skipAuth) {
    const accessToken = tokenStorage.getAccessToken();
    if (accessToken) {
      defaultHeaders['Authorization'] = `Bearer ${accessToken}`;
    }
  }

  // Inject X-Vault-Token header if vault token exists and not skipped
  if (!skipVaultAuth) {
    const vaultToken = tokenStorage.getVaultToken();
    if (vaultToken) {
      defaultHeaders['X-Vault-Token'] = vaultToken;
    }
  }

  const config: RequestInit = {
    method: 'GET',
    headers: {
      ...defaultHeaders,
      ...(headers as Record<string, string>),
    },
    ...customConfig,
  };

  try {
    const response = await fetch(url, config);

    if (!response.ok) {
      const errorData = await response.json().catch(() => null);
      const { message, detail } = extractErrorMessage(errorData, response.status);
      throw new ApiError(message, response.status, detail);
    }

    // Return null for 204 No Content
    if (response.status === 204) {
      return null as unknown as T;
    }

    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof Error) {
      // Network/CORS/fetch errors
      if (error.name === 'TypeError' && error.message.includes('fetch')) {
        throw new ApiError('Unable to connect to the backend server. Please check your connection.', 0);
      }
      throw new ApiError(error.message, 0);
    }
    throw new ApiError('An unexpected error occurred', 0);
  }
}

export { API_BASE_URL };
