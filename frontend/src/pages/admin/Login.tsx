import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import { useCallback, useState, type KeyboardEvent } from 'react';
import { useNavigate } from 'react-router';
import { attemptSignIn } from '../../api/auth';
import { ADMIN_ENDPOINT } from '../../urls';

export function Login() {
    const [password, setPassword] = useState<string>('');
    const [error, setError] = useState<string>('');

    const navigate = useNavigate();

    const onSignIn = useCallback(async () => {
        try {
            await attemptSignIn(password);
            navigate(ADMIN_ENDPOINT);
        } catch (err) {
            console.error(err);
            setError(err instanceof Error ? err.message : 'Sign in failed');
        }
    }, [password]);

    const onKeyDown = useCallback(
        (e: KeyboardEvent<HTMLDivElement>) => {
            if (e.code === 'Enter') {
                onSignIn();
            }
        },
        [onSignIn],
    );

    return (
        <Box
            component="main"
            sx={{
                display: 'grid',
                placeItems: 'center',
                px: 2,
                py: 4,
                bgcolor: 'background.default',
            }}
        >
            <Paper
                elevation={3}
                sx={{ width: '100%', maxWidth: 400, p: { xs: 3, sm: 4 } }}
            >
                <Stack spacing={3}>
                    <Box sx={{ pb: 2 }}>
                        <Typography component="h1" variant="h4" gutterBottom>
                            Smart Mirror
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                            Sign in to manage your mirror.
                        </Typography>
                    </Box>
                    {error && (
                        <Box sx={{ my: '0 !important', paddingBottom: 1 }}>
                            <Typography variant="body2" color="error">
                                {error}
                            </Typography>
                        </Box>
                    )}

                    <TextField
                        label="Admin password"
                        type="password"
                        autoComplete="current-password"
                        fullWidth
                        onChange={(e) => setPassword(e.target.value)}
                        sx={{ my: '0 !important' }}
                        onKeyDown={onKeyDown}
                    />

                    <Button
                        type="button"
                        variant="contained"
                        size="large"
                        fullWidth
                        onClick={onSignIn}
                    >
                        Sign in
                    </Button>
                </Stack>
            </Paper>
        </Box>
    );
}
