import { API_DISPLAY_POWER_PATH } from '../urls';
import { ApiError } from './errors';
import type { DisplayState } from './types';

export async function getDisplayPowerState(): Promise<DisplayState> {
    const response = await fetch(API_DISPLAY_POWER_PATH, { method: 'GET' });

    if (!response.ok) {
        throw new ApiError(response.status);
    }

    return response.json();
}

export async function setDisplayPowerState(
    power: DisplayState,
): Promise<{ power: DisplayState }> {
    const response = await fetch(API_DISPLAY_POWER_PATH, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ power }),
    });

    if (!response.ok) {
        throw new ApiError(response.status);
    }

    return response.json();
}
