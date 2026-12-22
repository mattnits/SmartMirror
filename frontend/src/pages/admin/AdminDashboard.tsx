import { Typography } from '@mui/material'
import Button from '@mui/material/Button'
import Grid from '@mui/material/Grid'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { getSession } from '../../api/auth'
import { setDisplayPowerState } from '../../api/display'
import { ApiError } from '../../api/errors'
import type { DisplayState } from '../../api/types'
import { LOGIN_ENDPOINT } from '../../urls'

const isDisplayPowerEvent = (
    value: unknown,
): value is { type: 'display.power'; power: DisplayState } => {
    if (typeof value !== 'object' || value === null) return false

    const event = value as Record<string, unknown>

    return (
        event.type === 'display.power' &&
        (event.power === 'on' || event.power === 'off' || event.power === 'unknown')
    )
}

export const AdminDashboard = () => {
    const navigate = useNavigate()
    const [powerState, setPowerState] = useState<DisplayState>('unknown')

    const onSocketMessageArrived = useCallback((message: MessageEvent<unknown>) => {
        if (typeof message.data !== 'string') return
        try {
            const event: unknown = JSON.parse(message.data)

            if (isDisplayPowerEvent(event)) {
                setPowerState(event.power)
            }
        } catch {
            console.warn('Ignoring malformed display event')
        }
    }, [])

    useEffect(() => {
        let cancelled = false
        let socket: WebSocket | null = null

        const checkSession = async () => {
            try {
                await getSession()
            } catch {
                if (!cancelled) navigate(LOGIN_ENDPOINT)
                return
            }
            if (cancelled) return

            const scheme = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
            socket = new WebSocket(
                `${scheme}//${window.location.host}/api/display/events`,
            )

            socket.addEventListener('message', onSocketMessageArrived)
        }

        void checkSession()

        return () => {
            socket?.removeEventListener('message', onSocketMessageArrived)
            cancelled = true
            socket?.close()
        }
    }, [navigate])

    const onTogglePower = useCallback(async () => {
        try {
            const nextPower: DisplayState =
                powerState === 'off' || powerState === 'unknown' ? 'on' : 'off'

            const state = await setDisplayPowerState(nextPower)
            setPowerState(state.power)
        } catch (error) {
            if (error instanceof ApiError && error.status === 401) {
                navigate(LOGIN_ENDPOINT, { replace: true })
                return
            }
            console.error(error)
        }
    }, [powerState])

    return (
        <Grid sx={{ width: '100%', height: '100%' }}>
            <Grid>
                <Button onClick={onTogglePower}>Toggle Power</Button>
                <Grid>
                    <Typography>Power is: {powerState}</Typography>
                </Grid>
            </Grid>
        </Grid>
    )
}
