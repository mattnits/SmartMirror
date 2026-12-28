import { API_LOGIN_PATH, API_SESSION_PATH } from '../urls';
import { ApiError } from './errors';

export async function getSession(signal?: AbortSignal): Promise<void> {
    const response = await fetch(API_SESSION_PATH, {
        method: 'GET',
        credentials: 'same-origin',
        cache: 'no-store',
        signal,
    });

    if (!response.ok) {
        throw new ApiError(response.status);
    }
}

export async function attemptSignIn(password: string): Promise<void> {
    const response = await fetch(API_LOGIN_PATH, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ password }),
    });

    if (response.ok) return;
    if (response.status === 401) {
        throw new Error('Incorrect password, please try again');
    }
    if (response.status === 429) {
        const retryAfter = Number(response.headers.get('Retry-After'));

        if (Number.isInteger(retryAfter) && retryAfter > 0) {
            throw new Error(
                `Too many sign-in attempts. Try again in ${retryAfter} seconds.`,
            );
        }

        throw new Error('Too many sign-in attempts. Please try again shortly.');
    }

    throw new Error(`HTTP error: ${response.status}`);
}
