import { Alert, Typography } from '@mui/material';
import Button from '@mui/material/Button';
import Grid from '@mui/material/Grid';
import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router';

import { getSession } from '../../api/auth';
import { setDisplayPowerState } from '../../api/display';
import { ApiError } from '../../api/errors';
import { useDisplayPower } from '../../hooks/useDisplayPower';
import { LOGIN_ENDPOINT } from '../../urls';

const connectionLabels = {
    connecting: 'Connecting…',
    connected: 'Connected',
    reconnecting: 'Reconnecting…',
    denied: 'Display connection denied',
};

export const AdminDashboard = () => {
    const navigate = useNavigate();
    const [authenticated, setAuthenticated] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [errorMessage, setErrorMessage] = useState('');
    const [sessionError, setSessionError] = useState('');
    const [sessionCheckAttempt, setSessionCheckAttempt] = useState(0);

    const { powerState, connectionState, setPowerState } =
        useDisplayPower(authenticated);

    useEffect(() => {
        let controller: AbortController | undefined;

        async function checkSession() {
            controller?.abort();

            const currentController = new AbortController();
            controller = currentController;
            try {
                await getSession(currentController.signal);
                if (currentController.signal.aborted) return;

                setAuthenticated(true);
                setSessionError('');
            } catch (error) {
                if (currentController.signal.aborted) return;

                if (error instanceof ApiError && error.status === 401) {
                    setAuthenticated(false);
                    navigate(LOGIN_ENDPOINT, { replace: true });
                    return;
                }
                setSessionError('Unable to verify your session. Please retry.');
            }
        }

        void checkSession();
        window.addEventListener('focus', checkSession);

        return () => {
            controller?.abort();
            window.removeEventListener('focus', checkSession);
        };
    }, [navigate, connectionState, sessionCheckAttempt]);

    const onTogglePower = useCallback(async () => {
        if (
            !authenticated ||
            sessionError ||
            connectionState !== 'connected' ||
            submitting
        ) {
            return;
        }
        setSubmitting(true);
        setErrorMessage('');

        try {
            const nextPower = powerState === 'on' ? 'off' : 'on';
            const result = await setDisplayPowerState(nextPower);
            setPowerState(result.power);
        } catch (error) {
            if (error instanceof ApiError && error.status === 401) {
                setAuthenticated(false);
                navigate(LOGIN_ENDPOINT, { replace: true });
                return;
            }
            setErrorMessage('Could not change display power. Please try again.');
        } finally {
            setSubmitting(false);
        }
    }, [
        authenticated,
        connectionState,
        navigate,
        powerState,
        setPowerState,
        sessionError,
        submitting,
    ]);

    return (
        <Grid sx={{ width: '100%', height: '100%' }}>
            {sessionError && (
                <Alert
                    severity="error"
                    action={
                        <Button
                            color="inherit"
                            onClick={() =>
                                setSessionCheckAttempt((attempt) => attempt + 1)
                            }
                        >
                            Retry
                        </Button>
                    }
                >
                    {sessionError}
                </Alert>
            )}
            {errorMessage && <Alert severity="error">{errorMessage}</Alert>}

            <Button
                onClick={onTogglePower}
                disabled={
                    !authenticated ||
                    Boolean(sessionError) ||
                    connectionState !== 'connected' ||
                    submitting
                }
            >
                Toggle Power
            </Button>

            <Typography>Power is: {powerState}</Typography>
            {!sessionError && (
                <Typography>
                    {authenticated
                        ? connectionLabels[connectionState]
                        : 'Checking session…'}
                </Typography>
            )}
        </Grid>
    );
};
