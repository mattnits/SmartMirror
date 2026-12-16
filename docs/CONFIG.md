# Configuration

The current backend supports one environment variable:

| Variable                 | Default | Allowed values                                  |
| ------------------------ | ------- | ----------------------------------------------- |
| `SMART_MIRROR_LOG_LEVEL` | `INFO`  | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |

It is optional. Set it in the terminal before starting the development
servers if you want a different log level. The current application does not
load `.env` files. No external API credentials or Raspberry Pi hardware are
needed for the current scaffold.

Keep any future credentials on the backend and outside version control.
Document new variables here when the application starts using them.
