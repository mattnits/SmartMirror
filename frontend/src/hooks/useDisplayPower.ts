import { useEffect, useState } from 'react';

import type { DisplayState } from '../api/types';
import { API_DISPLAY_EVENTS_PATH } from '../urls';

type ConnectionState = 'connecting' | 'connected' | 'reconnecting' | 'denied';

const parsePowerMessage = (data: unknown): DisplayState | null => {
    if (typeof data !== 'string') return null;

    try {
        const event: unknown = JSON.parse(data);

        if (
            typeof event !== 'object' ||
            event === null ||
            !('type' in event) ||
            !('power' in event) ||
            event.type !== 'display.power'
        ) {
            return null;
        }

        if (
            event.power === 'on' ||
            event.power === 'off' ||
            event.power === 'unknown'
        ) {
            return event.power;
        }

        return null;
    } catch {
        return null;
    }
};

export const useDisplayPower = (enabled = true) => {
    const [powerState, setPowerState] = useState<DisplayState>('unknown');
    const [connectionState, setConnectionState] =
        useState<ConnectionState>('connecting');

    useEffect(() => {
        if (!enabled) return;
        let disposed = false;
        let socket: WebSocket | null = null;
        let reconnectTimer: number | undefined;
        let reconnectDelay = 1000;
        let cleanupSocket: (() => void) | undefined;

        const connect = () => {
            if (disposed) return;

            reconnectTimer = undefined;

            const url = new URL(API_DISPLAY_EVENTS_PATH, window.location.href);
            url.protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';

            const currentSocket = new WebSocket(url.toString());
            socket = currentSocket;

            function handleMessage(message: MessageEvent<unknown>): void {
                if (disposed || socket !== currentSocket) return;

                const power = parsePowerMessage(message.data);
                if (power === null) return;

                reconnectDelay = 1000;
                setPowerState(power);
                setConnectionState('connected');
            }

            function handleClose(event: CloseEvent): void {
                if (disposed || socket !== currentSocket) return;

                removeListeners();
                socket = null;
                cleanupSocket = undefined;
                setPowerState('unknown');

                if (event.code === 1008) {
                    setConnectionState('denied');
                    return;
                }

                setConnectionState('reconnecting');
                reconnectTimer = window.setTimeout(connect, reconnectDelay);
                reconnectDelay = Math.min(reconnectDelay * 2, 30000);
            }

            function removeListeners(): void {
                currentSocket.removeEventListener('message', handleMessage);
                currentSocket.removeEventListener('close', handleClose);
            }

            currentSocket.addEventListener('message', handleMessage);
            currentSocket.addEventListener('close', handleClose);

            cleanupSocket = () => {
                removeListeners();
                currentSocket.close();
            };
        };

        connect();

        return () => {
            disposed = true;
            window.clearTimeout(reconnectTimer);
            cleanupSocket?.();
            socket = null;
        };
    }, [enabled]);

    return { powerState, connectionState, setPowerState };
};
