import {
    act,
    cleanup,
    fireEvent,
    render,
    screen,
    waitFor,
} from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'

import { AdminDashboard } from './AdminDashboard'

class FakeWebSocket extends EventTarget {
    static connections: FakeWebSocket[] = []

    onmessage: ((event: MessageEvent<string>) => void) | null = null
    readonly url: string
    closed = false

    constructor(url: string | URL) {
        super()
        this.url = String(url)
        FakeWebSocket.connections.push(this)
    }

    emit(message: unknown) {
        const event = new MessageEvent('message', { data: JSON.stringify(message) })
        this.onmessage?.(event)
        this.dispatchEvent(event)
    }

    close() {
        this.closed = true
    }
}

afterEach(() => {
    cleanup()
    FakeWebSocket.connections = []
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
})

function renderDashboard() {
    return render(
        <MemoryRouter>
            <AdminDashboard />
        </MemoryRouter>,
    )
}

test('waits for authentication before connecting and closes the socket on unmount', async () => {
    let releaseSession!: () => void
    const sessionGate = new Promise<void>((resolve) => {
        releaseSession = resolve
    })
    vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string) => {
            if (url === '/api/auth/session') {
                await sessionGate
                return { ok: true, json: async () => ({ authenticated: true }) }
            }
            throw new Error(`Unexpected request: ${url}`)
        }),
    )
    vi.stubGlobal('WebSocket', FakeWebSocket)

    const view = renderDashboard()
    expect(FakeWebSocket.connections).toHaveLength(0)

    await act(async () => releaseSession())
    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1))

    const socket = FakeWebSocket.connections[0]
    view.unmount()
    expect(socket.closed).toBe(true)
})

function mockApi() {
    const fetchMock = vi.fn(async (url: string, options?: RequestInit) => {
        if (url === '/api/auth/session') {
            return { ok: true, json: async () => ({ authenticated: true }) }
        }
        if (url === '/api/display/power' && options?.method === 'GET') {
            return { ok: true, json: async () => ({ power: 'on' }) }
        }
        if (url === '/api/display/power' && options?.method === 'PUT') {
            return { ok: true, json: async () => ({ power: 'off' }) }
        }
        throw new Error(`Unexpected request: ${url}`)
    })
    vi.stubGlobal('fetch', fetchMock)
    vi.stubGlobal('WebSocket', FakeWebSocket)
    return fetchMock
}

test('shows confirmed power and follows WebSocket updates without a reload', async () => {
    mockApi()
    renderDashboard()

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1))
    const socket = FakeWebSocket.connections[0]
    expect(socket.url).toContain('/api/display/events')

    act(() => socket.emit({ type: 'display.power', power: 'on' }))
    expect(await screen.findByText('Power is: on')).toBeTruthy()
    act(() => socket.emit({ type: 'display.power', power: 'off' }))
    expect(await screen.findByText('Power is: off')).toBeTruthy()
})

test('turns confirmed on state off and uses the backend response', async () => {
    const fetchMock = mockApi()
    renderDashboard()

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1))
    act(() =>
        FakeWebSocket.connections[0].emit({
            type: 'display.power',
            power: 'on',
        }),
    )
    expect(await screen.findByText('Power is: on')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /toggle power/i }))

    await waitFor(() =>
        expect(fetchMock).toHaveBeenCalledWith(
            '/api/display/power',
            expect.objectContaining({
                method: 'PUT',
                body: JSON.stringify({ power: 'off' }),
            }),
        ),
    )
    expect(await screen.findByText('Power is: off')).toBeTruthy()
})

test('redirects to login when a power command receives 401', async () => {
    vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string, options?: RequestInit) => {
            if (url === '/api/auth/session') {
                return { ok: true, json: async () => ({ authenticated: true }) }
            }
            if (url === '/api/display/power' && options?.method === 'PUT') {
                return {
                    ok: false,
                    status: 401,
                    json: async () => ({ detail: 'Authentication required' }),
                }
            }
            throw new Error(`Unexpected request: ${url}`)
        }),
    )
    vi.stubGlobal('WebSocket', FakeWebSocket)
    vi.spyOn(console, 'error').mockImplementation(() => {})

    render(
        <MemoryRouter initialEntries={['/admin']}>
            <Routes>
                <Route path="/admin" element={<AdminDashboard />} />
                <Route path="/login" element={<p>Sign in</p>} />
            </Routes>
        </MemoryRouter>,
    )

    await waitFor(() => expect(FakeWebSocket.connections).toHaveLength(1))
    act(() =>
        FakeWebSocket.connections[0].emit({
            type: 'display.power',
            power: 'on',
        }),
    )
    fireEvent.click(screen.getByRole('button', { name: /toggle power/i }))

    expect(await screen.findByText('Sign in')).toBeTruthy()
    expect(FakeWebSocket.connections[0].closed).toBe(true)
})
