import {
    act,
    cleanup,
    fireEvent,
    render,
    screen,
    waitFor,
} from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import { afterEach, expect, test, vi } from 'vitest';

import { AdminDashboard } from './AdminDashboard';

class FakeWebSocket extends EventTarget {
    static connections: FakeWebSocket[] = [];

    onmessage: ((event: MessageEvent<string>) => void) | null = null;
    readonly url: string;
    closed = false;

    constructor(url: string | URL) {
        super();
        this.url = String(url);
        FakeWebSocket.connections.push(this);
    }

    emit(message: unknown) {
        const event = new MessageEvent('message', { data: JSON.stringify(message) });
        this.onmessage?.(event);
        this.dispatchEvent(event);
    }

    close() {
        this.closed = true;
    }

    disconnect(code = 1006) {
        this.dispatchEvent(new CloseEvent('close', { code }));
    }
}

afterEach(() => {
    cleanup();
    vi.useRealTimers();
    FakeWebSocket.connections = [];
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
});

function renderDashboard() {
    return render(
        <MemoryRouter>
            <AdminDashboard />
        </MemoryRouter>,
    );
}

function renderAdminRoutes() {
    return render(
        <MemoryRouter initialEntries={['/admin']}>
            <Routes>
                <Route path="/admin" element={<AdminDashboard />} />
                <Route path="/login" element={<p>Sign in</p>} />
            </Routes>
        </MemoryRouter>,
    );
}

test.each([1006, 1008])(
    'redirects after socket closure %s when its session is invalid',
    async (code) => {
        let sessionValid = true;
        vi.stubGlobal(
            'fetch',
            vi.fn(async () =>
                sessionValid
                    ? new Response(JSON.stringify({ authenticated: true }))
                    : new Response(
                          JSON.stringify({ detail: 'Authentication required' }),
                          {
                              status: 401,
                          },
                      ),
            ),
        );
        vi.stubGlobal('WebSocket', FakeWebSocket);
        renderAdminRoutes();
        await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
        const socket = FakeWebSocket.connections[0];
        act(() => socket.emit({ type: 'display.power', power: 'on' }));
        sessionValid = false;
        act(() => socket.disconnect(code));

        expect(await screen.findByText('Sign in')).toBeTruthy();
    },
);

test('rechecks the administrator session when the browser regains focus', async () => {
    let sessionValid = true;
    vi.stubGlobal(
        'fetch',
        vi.fn(async () =>
            sessionValid
                ? new Response(JSON.stringify({ authenticated: true }))
                : new Response(JSON.stringify({ detail: 'Authentication required' }), {
                      status: 401,
                  }),
        ),
    );
    vi.stubGlobal('WebSocket', FakeWebSocket);
    renderAdminRoutes();
    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    sessionValid = false;
    act(() => window.dispatchEvent(new Event('focus')));

    expect(await screen.findByText('Sign in')).toBeTruthy();
});

test('shows a retryable connection error instead of login on session check failure', async () => {
    let available = false;
    vi.stubGlobal(
        'fetch',
        vi.fn(async () => {
            if (!available) throw new TypeError('Connection lost');
            return new Response(JSON.stringify({ authenticated: true }));
        }),
    );
    vi.stubGlobal('WebSocket', FakeWebSocket);
    renderAdminRoutes();

    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.queryByText('Sign in')).toBeNull();
    expect(FakeWebSocket.connections).toHaveLength(0);
    available = true;
    fireEvent.click(screen.getByRole('button', { name: /retry/i }));
    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    expect(screen.queryByRole('alert')).toBeNull();
});

test('shows server failure as a session check error without redirecting to login', async () => {
    vi.stubGlobal(
        'fetch',
        vi.fn(async () => new Response('Unavailable', { status: 503 })),
    );
    vi.stubGlobal('WebSocket', FakeWebSocket);
    renderAdminRoutes();

    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.queryByText('Sign in')).toBeNull();
    expect(FakeWebSocket.connections).toHaveLength(0);
});

test('waits for authentication before connecting and closes the socket on unmount', async () => {
    let releaseSession!: () => void;
    const sessionGate = new Promise<void>((resolve) => {
        releaseSession = resolve;
    });
    vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string) => {
            if (url === '/api/auth/session') {
                await sessionGate;
                return { ok: true, json: async () => ({ authenticated: true }) };
            }
            throw new Error(`Unexpected request: ${url}`);
        }),
    );
    vi.stubGlobal('WebSocket', FakeWebSocket);

    const view = renderDashboard();
    expect(FakeWebSocket.connections).toHaveLength(0);

    await act(async () => releaseSession());
    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));

    const socket = FakeWebSocket.connections[0];
    view.unmount();
    expect(socket.closed).toBe(true);
});

function mockApi() {
    const fetchMock = vi.fn(async (url: string, options?: RequestInit) => {
        if (url === '/api/auth/session') {
            return { ok: true, json: async () => ({ authenticated: true }) };
        }
        if (url === '/api/display/power' && options?.method === 'GET') {
            return { ok: true, json: async () => ({ power: 'on' }) };
        }
        if (url === '/api/display/power' && options?.method === 'PUT') {
            return { ok: true, json: async () => ({ power: 'off' }) };
        }
        throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal('fetch', fetchMock);
    vi.stubGlobal('WebSocket', FakeWebSocket);
    return fetchMock;
}

test('shows confirmed power and follows WebSocket updates without a reload', async () => {
    mockApi();
    renderDashboard();

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    const socket = FakeWebSocket.connections[0];
    expect(socket.url).toContain('/api/display/events');

    act(() => socket.emit({ type: 'display.power', power: 'on' }));
    expect(await screen.findByText('Power is: on')).toBeTruthy();
    act(() => socket.emit({ type: 'display.power', power: 'off' }));
    expect(await screen.findByText('Power is: off')).toBeTruthy();
});

test('can request wake when the connected controller reports unknown power', async () => {
    const fetchMock = mockApi();
    renderDashboard();

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    act(() => {
        FakeWebSocket.connections[0].emit({
            type: 'display.power',
            power: 'unknown',
        });
    });
    const button = screen.getByRole('button', {
        name: /toggle power/i,
    }) as HTMLButtonElement;
    expect(button.disabled).toBe(false);
    fireEvent.click(button);

    await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
            '/api/display/power',
            expect.objectContaining({
                method: 'PUT',
                body: JSON.stringify({ power: 'on' }),
            }),
        );
    });
});

test('turns confirmed on state off and uses the backend response', async () => {
    const fetchMock = mockApi();
    renderDashboard();

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    act(() =>
        FakeWebSocket.connections[0].emit({
            type: 'display.power',
            power: 'on',
        }),
    );
    expect(await screen.findByText('Power is: on')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /toggle power/i }));

    await waitFor(() =>
        expect(fetchMock).toHaveBeenCalledWith(
            '/api/display/power',
            expect.objectContaining({
                method: 'PUT',
                body: JSON.stringify({ power: 'off' }),
            }),
        ),
    );
    expect(await screen.findByText('Power is: off')).toBeTruthy();
});

test('redirects to login when a power command receives 401', async () => {
    vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string, options?: RequestInit) => {
            if (url === '/api/auth/session') {
                return { ok: true, json: async () => ({ authenticated: true }) };
            }
            if (url === '/api/display/power' && options?.method === 'PUT') {
                return {
                    ok: false,
                    status: 401,
                    json: async () => ({ detail: 'Authentication required' }),
                };
            }
            throw new Error(`Unexpected request: ${url}`);
        }),
    );
    vi.stubGlobal('WebSocket', FakeWebSocket);
    vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
        <MemoryRouter initialEntries={['/admin']}>
            <Routes>
                <Route path="/admin" element={<AdminDashboard />} />
                <Route path="/login" element={<p>Sign in</p>} />
            </Routes>
        </MemoryRouter>,
    );

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    act(() =>
        FakeWebSocket.connections[0].emit({
            type: 'display.power',
            power: 'on',
        }),
    );
    fireEvent.click(screen.getByRole('button', { name: /toggle power/i }));

    expect(await screen.findByText('Sign in')).toBeTruthy();
    expect(FakeWebSocket.connections[0].closed).toBe(true);
});

test('disables power control while disconnected and synchronizes after reconnecting', async () => {
    mockApi();
    renderDashboard();
    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    const socket = FakeWebSocket.connections[0];
    act(() => socket.emit({ type: 'display.power', power: 'on' }));

    vi.useFakeTimers();
    act(() => socket.disconnect());
    expect(screen.getByText('Power is: unknown')).toBeTruthy();
    const button = screen.getByRole('button', {
        name: /toggle power/i,
    }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);

    act(() => vi.advanceTimersByTime(1000));
    expect(FakeWebSocket.connections).toHaveLength(2);
    act(() => {
        FakeWebSocket.connections[1].emit({ type: 'display.power', power: 'off' });
    });
    expect(screen.getByText('Power is: off')).toBeTruthy();
    expect(button.disabled).toBe(false);
});

test('shows hardware command failures and preserves confirmed power state', async () => {
    vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string, options?: RequestInit) => {
            if (url === '/api/auth/session') {
                return new Response(JSON.stringify({ authenticated: true }));
            }
            if (url === '/api/display/power' && options?.method === 'PUT') {
                return new Response(
                    JSON.stringify({ detail: 'Display command failed' }),
                    {
                        status: 503,
                    },
                );
            }
            throw new Error(`Unexpected request: ${url}`);
        }),
    );
    vi.stubGlobal('WebSocket', FakeWebSocket);
    vi.spyOn(console, 'error').mockImplementation(() => {});
    renderDashboard();
    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1));
    act(() => {
        FakeWebSocket.connections[0].emit({ type: 'display.power', power: 'on' });
    });
    fireEvent.click(screen.getByRole('button', { name: /toggle power/i }));

    const error = await screen.findByRole('alert');
    expect(error.textContent?.trim()).toBeTruthy();
    expect(screen.getByText('Power is: on')).toBeTruthy();
});
