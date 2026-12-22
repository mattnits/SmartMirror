# Raspberry Pi setup — session notes

**Session:** December 19, 2026

This records the initial Smart Mirror bench setup. It is a reminder of what we did and the commands involved, not a complete installation guide. Device names and account names below are examples; the actual values, passwords, and keys are kept out of the repository.

## Hardware and first boot

- Used a Raspberry Pi 4 Model B (2 GB RAM), a 64 GB microSD card, a Pi-rated USB-C power supply, and an external HDMI monitor.
- Installed the three passive heatsinks with power disconnected: large square on the CPU, rectangle on RAM, and small square on the USB controller.
- Wrote Raspberry Pi OS 64-bit with desktop to the microSD card using Raspberry Pi Imager on Windows. Imager customization included a hostname, Linux account, Wi-Fi, local time zone, keyboard layout, and SSH with password authentication for initial access. Raspberry Pi Connect was disabled for local-only access.
- Inserted the card, connected the monitor to HDMI 0 (the micro-HDMI port closest to USB-C), and connected power last. The Pi booted successfully.

The OS was reflashed once while troubleshooting a rejected password. The actual cause was the keyboard layout: the local keyboard was set to French, so some symbols were entered differently. Changing it to English (US) resolved the problem. Windows did not show the Linux partition in Explorer; Disk Management showed the card, so no manual partition deletion was needed before reflashing.

## Local access and SSH

Local networking and SSH access from Windows were reported working. The Pi account, hostname, and local IP can be checked on the Pi with:

```bash
whoami
hostname
hostname -I
```

The direct Windows connection used this form (replace the examples with the configured account and hostname):

```powershell
ssh pi-user@pi-hostname.local
```

If `.local` name resolution fails, use the local IP reported by `hostname -I`. After a deliberate OS reinstall, verify the new SSH host fingerprint on the Pi before removing an obsolete Windows `known_hosts` entry:

```bash
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

```powershell
ssh-keygen -R pi-hostname.local
```

The session also covered a dedicated Ed25519 key and a Windows OpenSSH alias. The private key stays on Windows; only its `.pub` file is copied to the Pi. These are the commands and example config recorded for that setup:

```powershell
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\mirror-pi"
Get-Content "$env:USERPROFILE\.ssh\mirror-pi.pub" | ssh pi-user@pi-hostname.local "umask 077; mkdir -p ~/.ssh; chmod 700 ~/.ssh; tr -d '\r' >> ~/.ssh/authorized_keys; chmod 600 ~/.ssh/authorized_keys"
```

```sshconfig
Host mirror-pi
    HostName pi-hostname.local
    User pi-user
    IdentityFile ~/.ssh/mirror-pi
    IdentitiesOnly yes
```

The alias belongs in `%USERPROFILE%\.ssh\config` (exactly `config`, not `config.txt`). The alias was reported working. `ssh -G mirror-pi` shows the resolved account, hostname, and key path if a connection uses the wrong values. A separate key-only login test was described during the session, but its result was not recorded.

## Monitor standby and wake

The timed monitor off/on test was reported successful: the monitor entered standby and woke again while the Pi and SSH remained active. From SSH, `wlopm` needed access to the graphical user's Wayland session. We found the session socket, set the environment, queried the connected output, and then sent the power commands:

```bash
ls /run/user/$(id -u)/ | grep wayland
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export WAYLAND_DISPLAY=wayland-0
wlopm
wlopm --off HDMI-A-1; sleep 10; wlopm --on HDMI-A-1
```

`wayland-0` and `HDMI-A-1` are examples; use the socket and output names reported on the Pi. The two `export` commands applied only to that SSH shell. Exact socket/output names, monitor power measurements, and a repeat test after reboot were not recorded.
