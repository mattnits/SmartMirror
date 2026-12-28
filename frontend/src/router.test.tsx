import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { routes } from './router';

vi.mock('./pages/admin', () => ({
    AdminDashboard: () => <div>Admin dashboard</div>,
}));

vi.mock('./pages/mirror', () => ({
    MirrorDashboard: () => <div>Mirror dashboard</div>,
}));

beforeEach(() => {
    vi.stubGlobal(
        'fetch',
        vi
            .fn()
            .mockResolvedValue(
                new Response(JSON.stringify({ authorized: true }), { status: 200 }),
            ),
    );
});

afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
});

test.each([
    ['/', 'Admin dashboard'],
    ['/mirror', 'Mirror dashboard'],
    ['/admin', 'Admin dashboard'],
])('renders route %s as %s', async (path, expected) => {
    const router = createMemoryRouter(routes, { initialEntries: [path] });

    render(<RouterProvider router={router} />);

    expect(await screen.findByText(expected)).toBeTruthy();
});

test('shows a not-found message for unknown paths', async () => {
    const router = createMemoryRouter(routes, { initialEntries: ['/missing'] });

    render(<RouterProvider router={router} />);

    expect(await screen.findByText('Page not found')).toBeTruthy();
});

test('waits for backend permission before rendering the mirror during navigation', async () => {
    let allowAccess: ((response: Response) => void) | undefined;
    const pending = new Promise<Response>((resolve) => {
        allowAccess = resolve;
    });
    const fetch = vi.fn().mockReturnValue(pending);
    vi.stubGlobal('fetch', fetch);
    const router = createMemoryRouter(routes, { initialEntries: ['/admin'] });
    render(<RouterProvider router={router} />);
    expect(await screen.findByText('Admin dashboard')).toBeTruthy();

    act(() => {
        void router.navigate('/mirror');
    });

    await waitFor(() => expect(fetch).toHaveBeenCalled());
    const [input] = fetch.mock.calls[0];
    const requestedUrl = input instanceof Request ? input.url : String(input);
    expect(new URL(requestedUrl, window.location.origin).pathname).toBe(
        '/api/mirror/access',
    );
    expect(screen.queryByText('Mirror dashboard')).toBeNull();

    await act(async () => {
        allowAccess?.(
            new Response(JSON.stringify({ authorized: true }), { status: 200 }),
        );
    });
    expect(await screen.findByText('Mirror dashboard')).toBeTruthy();
    router.dispose();
});

test.each([403, 500])(
    'blocks mirror rendering when the backend returns %s',
    async (status) => {
        vi.stubGlobal(
            'fetch',
            vi.fn().mockResolvedValue(
                new Response(JSON.stringify({ detail: 'Access unavailable' }), {
                    status,
                }),
            ),
        );
        const router = createMemoryRouter(routes, { initialEntries: ['/mirror'] });
        render(<RouterProvider router={router} />);

        expect(await screen.findByText('Mirror access unavailable')).toBeTruthy();
        expect(screen.queryByText('Mirror dashboard')).toBeNull();
        router.dispose();
    },
);

test('blocks mirror rendering when permission cannot be checked', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Connection lost')));
    const router = createMemoryRouter(routes, { initialEntries: ['/mirror'] });
    render(<RouterProvider router={router} />);

    expect(await screen.findByText('Mirror access unavailable')).toBeTruthy();
    expect(screen.queryByText('Mirror dashboard')).toBeNull();
    router.dispose();
});

test('requires explicit authorization in the backend response', async () => {
    vi.stubGlobal(
        'fetch',
        vi
            .fn()
            .mockResolvedValue(
                new Response(JSON.stringify({ authorized: false }), { status: 200 }),
            ),
    );
    const router = createMemoryRouter(routes, { initialEntries: ['/mirror'] });
    render(<RouterProvider router={router} />);

    expect(await screen.findByText('Mirror access unavailable')).toBeTruthy();
    expect(screen.queryByText('Mirror dashboard')).toBeNull();
    router.dispose();
});
