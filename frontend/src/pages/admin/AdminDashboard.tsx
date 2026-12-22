import { Typography } from '@mui/material'
import Button from '@mui/material/Button'
import Grid from '@mui/material/Grid'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { getSession } from '../../api/auth'
import { setDisplayPowerState } from '../../api/display'
import type { DisplayState } from '../../api/types'
import { LOGIN_ENDPOINT } from '../../urls'

export const AdminDashboard = () => {
    const navigate = useNavigate()

    const [powerState, setPowerState] = useState<DisplayState>(
        'unknown' as DisplayState,
    )

    useEffect(() => {
        async function checkSession() {
            try {
                const session = await getSession()
                console.log(session)
            } catch {
                navigate(LOGIN_ENDPOINT)
            }
        }

        void checkSession()
    }, [])

    const onTogglePower = useCallback(async () => {
        try {
            let newState: DisplayState = 'on'
            if (powerState !== 'unknown') {
                newState = powerState === 'on' ? 'off' : 'on'
            }
            const state = await setDisplayPowerState(newState)
            setPowerState(state.power)
        } catch (err) {
            console.error(err)
        }
    }, [powerState])

    return (
        <Grid sx={{ width: '100%', height: '100%' }}>
            <Grid>
                <Button onClick={onTogglePower}>Toggle Power On</Button>
                <Grid>
                    <Typography>Power is: {powerState}</Typography>
                </Grid>
            </Grid>
        </Grid>
    )
}
