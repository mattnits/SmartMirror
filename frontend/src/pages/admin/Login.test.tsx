import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { afterEach, expect, test, vi } from 'vitest';

import { Login } from './Login';

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

function renderLogin() {
    const router = createMemoryRouter(
        [
            { path: '/login', Component: Login },
            { path: '/admin', element: <div>Admin dashboard</div> },
        ],
        { initialEntries: ['/login'] },
    );
    render(<RouterProvider router={router} />);
}

test('submits the password and navigates after a successful login without logging it', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ authenticated: true }),
    });
    vi.stubGlobal('fetch', fetchMock);
    const consoleLog = vi.spyOn(console, 'log').mockImplementation(() => {});

    renderLogin();
    fireEvent.change(screen.getByLabelText('Admin password'), {
        target: { value: 'example-test-password' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Admin dashboard')).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledWith(
        '/api/auth/login',
        expect.objectContaining({
            method: 'POST',
            credentials: 'same-origin',
            body: JSON.stringify({ password: 'example-test-password' }),
        }),
    );
    expect(consoleLog).not.toHaveBeenCalledWith('example-test-password');
});

test('shows an error and stays on login when the password is rejected', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 401 }));

    renderLogin();
    fireEvent.change(screen.getByLabelText('Admin password'), {
        target: { value: 'incorrect' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(
        await screen.findByText('Incorrect password, please try again'),
    ).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeTruthy();
});

test('shows the retry interval when login attempts are throttled', async () => {
    vi.stubGlobal(
        'fetch',
        vi.fn().mockResolvedValue(
            new Response(JSON.stringify({ detail: 'Too many login attempts' }), {
                status: 429,
                headers: { 'Retry-After': '60' },
            }),
        ),
    );
    vi.spyOn(console, 'error').mockImplementation(() => {});
    renderLogin();
    fireEvent.change(screen.getByLabelText('Admin password'), {
        target: { value: 'example-test-password' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(
        await screen.findByText('Too many sign-in attempts. Try again in 60 seconds.'),
    ).toBeTruthy();
    expect(screen.queryByText('Admin dashboard')).toBeNull();
});
