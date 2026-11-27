<img width="1387" height="893" alt="image" src="https://github.com/user-attachments/assets/98c0082c-9779-457e-9c95-8f95dddcc023" />
<img width="1918" height="1031" alt="image" src="https://github.com/user-attachments/assets/77f8e187-987d-4015-986b-3f66626f2f76" />
<img width="1863" height="996" alt="image" src="https://github.com/user-attachments/assets/ec5f381c-7689-410d-a7ec-6bd9e55f2aca" />


# System Vault — Shadow Monarch Edition

Local Python password vault with the original Solo Leveling wallpapers and Shadow Dungeon panel. Python 3.10+ recommended.

## Windows
Extract the ZIP completely. Double-click `run_pwm.bat` to install the encryption dependency and start the browser version. For the optional native window and tray, use `run_desktop.bat` instead (requires WebView2 on Windows). Do not run both at once. The vault listens on http://127.0.0.1:8765 and the game on http://127.0.0.1:8766 (loopback only). Keep the terminal running. Close it to stop the browser version.

Manual setup: `python -m pip install -r requirements.txt`, then `python server.py`. Desktop: `python -m pip install -r requirements-desktop.txt`, then `python desktop.py`.

## First use
Create a unique master password of at least 12 characters. Store the displayed recovery key offline; it is not displayed again. Recovery mode replaces the master password and rotates the recovery key. Without either credential there is no recovery. Backups retain the credentials in effect when made. If upgrading an existing installation, copy its passwords.txt into this folder before first setup; the application imports tab-separated entries and deletes the plaintext file after saving the encrypted vault. Deletion is not secure erasure; old copies may remain. The uploaded archive had an empty passwords.txt.

## Features
Inventory: search, categories, favorites, pinning, edit, masked click-to-copy, temporary reveal, website links with letter icons, secure random 24-character generator, heuristic strength and exact reuse warnings. Recently deleted items can be restored or permanently deleted manually. Notes and TOTP secrets are encrypted. TOTP uses standard 6-digit SHA-1 / 30-second codes and requires an accurate system clock. Settings: lock timeout, clipboard timeout, aura color, wallpapers (put additional JPG/PNG/WebP/GIF files into backgrounds and reload), sounds, encrypted backups and restore. History logs generic actions, not secret values. Original wallpapers remain available; Shadow Dungeon replaces Orbit Lab. Tray provides show/hide, browser launch and exit.

## Security and limitations
AES-256-GCM encrypts the entire vault with a random key; independent scrypt-derived master and recovery keys wrap it. A fresh random nonce is used per encryption. The local server holds the unlocked key in process memory, uses an in-memory session token, expires it after inactivity and saves atomically. A local attacker, malware, malicious extensions, or a compromised OS can still access unlocked secrets. Python cannot guarantee memory wiping. Clipboard clearing is best effort: browser permissions, window focus, desktop webview compatibility, closing the application, or clipboard history may prevent clearing. It only attempts to clear the same copied text. Strength is a heuristic, not a breach database. The application is not independently audited. Keep encrypted backups separately. Restore replaces the entire vault after validating the backup password. No external favicon requests are made; website icons are local initials. Desktop/tray support is optional and not validated on Windows in the build environment. Browser UI was syntax-checked, not fully browser-tested. External Google Fonts were removed to avoid third-party requests; local fallback fonts are used.

## Version 2.1
The explicit Website URL field accepts full HTTP/HTTPS links or bare domains (default HTTPS). Click a saved URL to launch the operating system's default browser through the authenticated backend, including in desktop mode. CLEAR next to GENERATE empties only the password field and resets its visibility/strength indicator. See `TECHNICAL_DOCUMENTATION.md` for architecture, API, security, feature workflows and testing.

## Version 3.0 — Shadow Dungeon
Unlock the vault and click LOCK VAULT & ENTER DUNGEON. The vault locks and the game opens separately in your default browser. WASD/arrows move, Space attacks, E extracts, Q summons, Shift uses class skill, P pauses. Touch buttons are also available. Progress is saved separately in browser localStorage. See the updated technical documentation for all 20 game features, security boundaries, and testing limitations.
