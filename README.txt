# Smart Mirror

A custom-built smart mirror powered by a Raspberry Pi, designed to provide a centralized and configurable display for everyday information and smart home interactions.

The project is being developed from scratch, with a focus on modularity, privacy, maintainability, and ease of use.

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

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| Communication | REST API, WebSockets |
| Operating System | Raspberry Pi OS |
| Display | Chromium Kiosk Mode |
| Version Control | Git, GitHub |
| CI/CD | GitHub Actions |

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