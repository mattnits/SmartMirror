import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { MirrorDashboard } from './MirrorDashboard';

class FakeWebSocket extends EventTarget {
    static connections: FakeWebSocket[] = [];
    readonly url: string;
    closed = false;

    constructor(url: string) {
        super();
        this.url = url;
        FakeWebSocket.connections.push(this);
    }

    message(data: string) {
        this.dispatchEvent(new MessageEvent('message', { data }));
    }

    disconnect(code = 1006) {
        this.dispatchEvent(new CloseEvent('close', { code }));
    }

    close() {
        this.closed = true;
        this.disconnect(1000);
    }
}

beforeEach(() => {
    FakeWebSocket.connections = [];
    vi.stubGlobal('WebSocket', FakeWebSocket);
});

afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

function currentSocket() {
    expect(FakeWebSocket.connections.length).toBeGreaterThan(0);
    return FakeWebSocket.connections[FakeWebSocket.connections.length - 1];
}

test('shows the initial snapshot and subsequent power changes without controls', () => {
    render(<MirrorDashboard />);
    const socket = currentSocket();
    expect(new URL(socket.url).pathname).toBe('/api/display/events');

    act(() => socket.message(JSON.stringify({ type: 'display.power', power: 'on' })));
    expect(screen.getByText('Power is: on')).toBeTruthy();

    act(() => socket.message(JSON.stringify({ type: 'display.power', power: 'off' })));
    expect(screen.getByText('Power is: off')).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
});

test('ignores malformed and unrelated messages', () => {
    render(<MirrorDashboard />);
    const socket = currentSocket();

    act(() => {
        socket.message('invalid json');
        socket.message(JSON.stringify({ type: 'display.power', power: 'broken' }));
        socket.message(JSON.stringify({ type: 'other.event', power: 'on' }));
    });

    expect(screen.getByText('Power is: unknown')).toBeTruthy();
});

test('clears stale state on disconnect and synchronizes after reconnecting', () => {
    vi.useFakeTimers();
    render(<MirrorDashboard />);
    const socket = currentSocket();
    act(() => socket.message(JSON.stringify({ type: 'display.power', power: 'on' })));

    act(() => socket.disconnect());
    expect(screen.getByText('Power is: unknown')).toBeTruthy();
    act(() => vi.advanceTimersByTime(1000));
    expect(FakeWebSocket.connections).toHaveLength(2);

    act(() => {
        currentSocket().message(
            JSON.stringify({ type: 'display.power', power: 'off' }),
        );
    });
    expect(screen.getByText('Power is: off')).toBeTruthy();
});

test('increases reconnect delays and caps them at thirty seconds', () => {
    vi.useFakeTimers();
    render(<MirrorDashboard />);

    for (const delay of [1000, 2000, 4000, 8000, 16000, 30000, 30000]) {
        const count = FakeWebSocket.connections.length;
        act(() => currentSocket().disconnect());
        act(() => vi.advanceTimersByTime(delay - 1));
        expect(FakeWebSocket.connections).toHaveLength(count);
        act(() => vi.advanceTimersByTime(1));
        expect(FakeWebSocket.connections).toHaveLength(count + 1);
    }
});

test('stops reconnecting after an explicit policy rejection', () => {
    vi.useFakeTimers();
    render(<MirrorDashboard />);

    act(() => currentSocket().disconnect(1008));
    act(() => vi.advanceTimersByTime(60000));
    expect(FakeWebSocket.connections).toHaveLength(1);
    expect(screen.getByText('Display connection denied')).toBeTruthy();
});

test('closes its connection when unmounted', () => {
    const { unmount } = render(<MirrorDashboard />);
    const socket = currentSocket();
    unmount();
    expect(socket.closed).toBe(true);
});

test('cancels a scheduled reconnect when unmounted', () => {
    vi.useFakeTimers();
    const { unmount } = render(<MirrorDashboard />);
    act(() => currentSocket().disconnect());
    unmount();
    act(() => vi.advanceTimersByTime(60000));
    expect(FakeWebSocket.connections).toHaveLength(1);
});
