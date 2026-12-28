import { API_MIRROR_ACCESS_PATH } from '../urls';
import { ApiError } from './errors';

export async function checkMirrorAccess(signal?: AbortSignal): Promise<void> {
    const response = await fetch(API_MIRROR_ACCESS_PATH, {
        credentials: 'same-origin',
        cache: 'no-store',
        signal,
    });

    if (!response.ok) {
        throw new ApiError(response.status);
    }

    const result: unknown = await response.json();

    if (
        typeof result !== 'object' ||
        result === null ||
        !('authorized' in result) ||
        result.authorized !== true
    ) {
        throw new ApiError(403);
    }
}
