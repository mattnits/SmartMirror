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

    const [hasPower, setHasPower] = useState<boolean>(false)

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
            await setDisplayPowerState(
                (hasPower ? 'on' : 'off') as unknown as DisplayState,
            )
            setHasPower(!hasPower)
        } catch (err) {
            console.error(err)
        }
    }, [hasPower])

    return (
        <Grid sx={{ width: '100%', height: '100%' }}>
            <Grid>
                <Button onClick={onTogglePower}>Toggle Power On</Button>
                <Grid>
                    <Typography>Power is: {hasPower ? 'On' : 'Off'}</Typography>
                </Grid>
            </Grid>
        </Grid>
    )
}
