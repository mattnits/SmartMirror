import Grid from '@mui/material/Grid';
import Typography from '@mui/material/Typography';

import { useDisplayPower } from '../../hooks/useDisplayPower';

const connectionLabels = {
    connecting: 'Connecting…',
    connected: 'Connected',
    reconnecting: 'Reconnecting…',
    denied: 'Display connection denied',
};

export const MirrorDashboard = () => {
    const { powerState, connectionState } = useDisplayPower();

    return (
        <Grid sx={{ width: '100%', height: '100%' }}>
            <Typography>Power is: {powerState}</Typography>
            <Typography>{connectionLabels[connectionState]}</Typography>
        </Grid>
    );
};
