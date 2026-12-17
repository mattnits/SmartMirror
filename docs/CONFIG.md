# Configuration

The backend supports these optional environment variables:

- `SMART_MIRROR_LOG_LEVEL`: Defaults to `INFO`. Accepts `DEBUG`, `INFO`,
  `WARNING`, `ERROR`, or `CRITICAL`.
- `SMART_MIRROR_DB_PATH`: Defaults to `backend/data/smartmirror.db`. Sets the
  location of the SQLite database file.

Set variables in the terminal before starting the backend. A relative database
path is resolved from the `backend` directory, regardless of where the command
is run. Absolute paths and `~` are also supported. The database location is
configured, but the application does not use a persistent database yet.

The application does not load `.env` files. Keep future credentials outside
version control.
