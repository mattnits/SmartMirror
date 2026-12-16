# Smart Mirror

A custom-built smart mirror powered by a Raspberry Pi, designed to provide a centralized and configurable display for everyday information and smart home interactions.

The project is being developed from scratch, with a focus on modularity, privacy, maintainability, and ease of use.

## Development quick start

Use uv 0.13.15 and Node.js 24.24.0. The version files pin Python 3.14.11 and Node.js 24.24.0. No Raspberry Pi hardware or external API credentials are needed for the current scaffold.

From the repository root, run the setup script. It checks the required tool versions and installs the locked backend and frontend dependencies.

Windows PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

Linux Bash:

```bash
bash -n scripts/setup.sh
bash scripts/setup.sh
```

Start both development servers from the repository root:

```text
uv run --project backend --locked python scripts/dev.py
```

Open `http://127.0.0.1:5173`. The backend health endpoint is
`http://127.0.0.1:8000/api/health`. Press Ctrl+C to stop both servers.

See [Developer setup](docs/SETUP.md) and
[Configuration](docs/CONFIG.md) for more detail.

Start the backend and frontend in separate terminals from their respective directories:

```text
backend:  uv run --locked uvicorn app.main:app --reload
frontend: npm run dev
```

On Windows PowerShell, use `npm.cmd run dev`. Open the URL printed by Vite. The backend health endpoint is `http://127.0.0.1:8000/api/health`.

`SMART_MIRROR_LOG_LEVEL` is optional and defaults to `INFO`.

## Features

### Planned Features

- Real-time clock and date display.
- Current weather conditions and forecasts.
- Shared calendar integration with TimeTree.
- Expandable widgets for detailed information.
- Presence-based display activation using an mmWave sensor.
- Configurable display schedules and power management.
- Custom profiles with independent layouts, settings, and privacy controls.
- Guest mode for hiding personal information.
- Local voice commands using a custom wake phrase.
- Remote configuration through a mobile-friendly web interface.
- Persistent settings and local data caching.
- Remote software deployment and automatic startup.

## Architecture

The application follows a modular client-server architecture, with both the frontend and backend hosted locally on a Raspberry Pi.

The frontend consists of two primary interfaces:

- **Mirror Dashboard:** Displays information and responds to user interactions.
- **Administration Dashboard:** Allows authorized users to configure and control the mirror from a phone or computer on the local network.

The backend manages application state, external integrations, hardware communication, scheduling, profiles, and voice commands.

## Technology Stack

| Component        | Technology              |
| ---------------- | ----------------------- |
| Frontend         | React, TypeScript, Vite |
| Backend          | Python, FastAPI         |
| Database         | SQLite, SQLAlchemy      |
| Communication    | REST API, WebSockets    |
| Operating System | Raspberry Pi OS         |
| Display          | Chromium Kiosk Mode     |
| Version Control  | Git, GitHub             |
| CI/CD            | GitHub Actions          |

## Hardware

- Raspberry Pi 4 Model B (2 GB RAM)
- HDMI monitor
- Two-way mirror glass
- mmWave presence sensor
- USB microphone
- Custom-built enclosure

## Security and Privacy

The smart mirror is designed to operate primarily on a local network without requiring cloud hosting or public internet exposure.

- Remote administration is restricted to authenticated users on the local network.
- Voice recognition is intended to be processed locally.
- Sensitive credentials are stored outside of version control.
- Profile-based privacy controls prevent unauthorized access to personal information.
- Audio recordings are not permanently stored.

## Repository Structure

```text
smart-mirror/
├── backend/       # Backend application and services
├── frontend/      # Mirror and administration interfaces
├── deployment/    # Installation and deployment scripts
├── docs/          # Technical documentation
├── .github/       # CI/CD workflows
└── README.md
```

## Project Status

**Early development**

## Known Limitations

TimeTree integration currently relies on an unofficial web API through a custom-built client. Changes to TimeTree's internal API may require updates to the integration.

Hardware compatibility and application performance are subject to validation on the target Raspberry Pi.
