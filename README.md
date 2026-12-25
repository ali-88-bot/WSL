# WSL

A desktop GUI application (Python + CustomTkinter) designed to manage and automate **Windscribe** VPN client sessions on Windows. It provides a streamlined interface for credential management, session control, and registry cleanup operations.

## Features

- **Pick the CLI folder**: Select the folder containing `windscribe-cli.exe`; the path is remembered and shown with a status indicator.
- **Open**: Starts the Windscribe app (and its Windows service) if it is closed.
- **Clean**: Quits Windscribe and all related background processes, then deletes specific registry keys.
- **Logout**: Runs `windscribe-cli logout`.
- **Accounts list**: Add or remove as many rows as you like (user / password / email). Every change is saved immediately.
- **Login**: Per-row button that logs that account in through `windscribe-cli`.
- **Output panel**: Shows every command that was run and what it printed.

## What "Clean" does

In order:

1. Stops the `WindscribeService` Windows service.
2. Force-quits every running process whose name contains `windscribe`, `wsappcontrol`, or `wstunnel`.
3. Runs the following commands, with a 2-second pause between them:

```bat
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\NetControlPort" /f
reg delete "HKCU\Software\Windscribe\Windscribe2" /f
```

These are keys under `HKEY_CURRENT_USER`, i.e. only the current user's settings are touched. Windscribe will behave like a fresh install the next time it starts (settings and login state for that user are gone).

## Run from source

### Requirements

- Windows 10/11
- Python 3.9+
- The Windscribe desktop app installed (provides `windscribe-cli.exe` and `Windscribe.exe`)

```bash
pip install -r requirements.txt
```

### Usage

```bash
python wsl_ctk.py
```

1. Click **windscribe-cli** and select the Windscribe install folder (default: `C:\Program Files\Windscribe`).
2. Fill in the account rows with **+ Add account** and press **Login** on the one you want.
3. Use **Clean**, **Logout**, and **Open** as needed.

> **Run as administrator for Clean.** The Windscribe service and some of its processes are protected, so stopping them normally requires an elevated terminal. Without it, the registry keys are still deleted, but the output panel will warn that processes are still running.

## Login command

WSL first tries `windscribe-cli login <user> <password>`. If that exits with an error, it retries by feeding the username and password to the interactive prompts. If your version of the CLI expects different arguments, edit `_login` in `wsl_ctk.py`.

## Data Storage

Credentials persist locally in plaintext format at `%APPDATA%/WSL/wsl_data.json`. For enhanced security, consider integrating OS-level credential managers such as Windows Credential Manager or the macOS Keychain.

## License

MIT License — see the LICENSE file for details.

## Download

Get the latest release from the [Releases page](../../releases/latest):

| Platform | Download |
|---|---|
| Windows 10/11 | [WSL-windows.exe](../../releases/latest/download/WSL-windows.exe) |
| Linux | [WSL-linux.tar.gz](../../releases/latest/download/WSL-linux.tar.gz) |
| macOS (Intel) | [WSL-macos-x64.zip](../../releases/latest/download/WSL-macos-x64.zip) |
| macOS (Apple Silicon) | [WSL-macos-arm64.zip](../../releases/latest/download/WSL-macos-arm64.zip) |

> **Note:** Windows is the primary supported platform. The application relies on native Windows tools (`reg`, `tasklist`, `taskkill`, `sc`) and specific CLI binaries that are typically only available on Windows installations. Builds may not function correctly on other operating systems due to missing dependencies or incompatible system calls.