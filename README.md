# System Vault — Shadow Monarch Edition
## Technical documentation | Version 3.0

Local password management application • Python / HTML / CSS / JavaScript

This guide describes the delivered source code, its data flow, security controls, installation, feature usage, extension points and verification limits. Version 3.0 replaces Orbit Lab with Shadow Dungeon and retains the URL and Clear additions from v2.1. No encrypted vault format change is required.

## 1. Architecture and technology

The application is a local client/server system. The browser interface or optional desktop WebView sends JSON requests to a Python HTTP server bound to `127.0.0.1:8765`. Python performs authentication, encryption, persistence and operating-system browser launching. There is no remote database or cloud synchronization. The desktop program starts the same server in a background thread and embeds its page using pywebview.

```text
Browser / pywebview desktop window
  | HTML, CSS, JavaScript + JSON API
  v
ThreadingHTTPServer (127.0.0.1:8765)
  | Handler -> session checks -> vault operations
  +--> cryptography (scrypt + AES-256-GCM) -> vault.enc
  +--> webbrowser.open() -> OS default browser
  +--> local wallpapers; separate game launch
```

Technology and responsibilities:

| Component | Role |
|---|---|
| Python 3.10+ | HTTP server, authentication, vault operations, local persistence |
| cryptography >=43 | AESGCM and Scrypt primitives |
| HTML/CSS | Form, inventory, login gate, original theme and layout |
| JavaScript | Fetch API, rendering, event handling, generator, clipboard, particles |
| pywebview >=5 | Optional native desktop window |
| pystray >=0.19 / Pillow >=10 | Tray menu and generated icon |
| Python webbrowser | Launches OS-configured browser for a saved website |

## 2. Repository structure

| File / directory | Responsibility |
|---|---|
| `index.html` | Main page, login gate, account form, inventory, dashboard and Shadow Dungeon launch panel; original inline styling |
| `app.js` | Client state, auth, account CRUD, search, flags, generator, URL click, notes, TOTP, settings and timers |
| `upgrade.css` | Aura colors, visual upgrades, toolbar, statistics and website link styling |
| `game_server.py` | Static-only game service on port 8766 |
| `game/index.html`, `game/game.css`, `game/game.js` | Game interface, styling and engine |
| `test_game.py` | Optional Playwright browser smoke test |
| `backgrounds/` | Original local wallpapers; supports JPG, JPEG, PNG, WebP and GIF |
| `server.py` | Static routes, JSON API, encryption, authorization, URL validation and opening |
| `desktop.py` | Starts server, creates WebView window and tray menu |
| `run_pwm.bat` | Installs core dependencies, starts browser mode |
| `run_desktop.bat` | Installs desktop dependencies, starts desktop mode |
| `requirements.txt` | Core dependency declaration |
| `requirements-desktop.txt` | Core plus desktop dependencies |
| `test_vault.py` | Temporary-vault HTTP integration tests |
| `README.md` | Quick-start instructions and security notes |
| `TECHNICAL_DOCUMENTATION.md` | This reference |
| `vault.enc` | Runtime-created encrypted JSON envelope; not shipped in the ZIP |

## 3. Installation, operation and upgrade

1. Extract the ZIP into a local directory you control. Install Python 3.10 or later with the Windows Python launcher (`py`).
2. Browser mode: double-click `run_pwm.bat`. Desktop mode: double-click `run_desktop.bat`; Windows may need WebView2. The launchers install dependencies from the requirements files. Do not run both modes together, because they share port 8765.
3. Manual browser commands: `python -m pip install -r requirements.txt`, then `python server.py`. Manual desktop commands: `python -m pip install -r requirements-desktop.txt`, then `python desktop.py`.
4. Open `http://127.0.0.1:8765` if the browser does not open automatically. Keep the terminal running. Closing it stops browser mode. The desktop window's close action exits the application; the tray menu also offers Show, Hide, Open browser and Exit.
5. First use: create a master password of at least 12 characters. Save the displayed recovery key offline before continuing. On subsequent starts, enter the master password.
6. Upgrade from the previous encrypted release: stop the old server, download an encrypted backup, and copy the existing `vault.enc` into the extracted new folder. Never overwrite an existing vault without a backup. The new release reads the same version-1 envelope and website field. An original plaintext `passwords.txt` can be imported only during first setup; recognized lines have three tab-separated fields. The source file is removed after encrypted saving, not securely erased.

## 4. Feature reference and user workflows

### Authentication and protection

- Master password: setup generates a random vault key and wraps it using the master password. Login unwraps the key and decrypts the data. There is no separate plaintext password record.
- AES-256 encryption: entries, URLs, notes, TOTP secrets, flags, settings and history are encrypted together on disk.
- Automatic lock: defaults to five minutes. Pointer and keyboard activity refreshes the server timer at most once per five seconds. A three-second client poll detects expired sessions. Manual LOCK ends the server session and clears visible client data.
- Password strength: a score from 0–4 uses length, character diversity and a small common-password list. Weak entries score below 3. It is not a breach check or entropy guarantee.
- Duplicate detection: exact password equality among active entries. Weak/reused indicators and dashboard totals are computed on the server.
- Clipboard: clicking a masked password or username copies it. The client attempts to clear the same value after the selected timeout, by default 30 seconds; it does not intentionally erase unrelated copied text. Browser permissions and clipboard history limit protection.
- Recovery: use Recovery mode, enter the offline recovery key and a new master password. Both wrapped credentials are replaced; a new recovery key is shown. Backups retain their original credentials. Loss of both credentials means loss of access.

### Account inventory

Register a site/app label and password (required), username/email, optional website URL and category. Save adds an entry. Edit loads the existing values; Save updates the same ID, and Cancel edit discards unsaved changes. Search matches label, username and website. Category filters include Gaming, Social, Work, Finance, Personal and Other. Favorites use the star control; Pin moves an entry above unpinned entries. Entries then sort by favorite status and label.

Click the masked password to copy it; Show reveals it for up to 15 seconds (or until toggled/locked). Delete moves it into Recently deleted. Restore returns it to active inventory; Permanently delete removes it from the current encrypted data. Prior backup files may still contain it.

### Version 2.1: website URLs

The account form explicitly labels Website URL (optional). Enter `example.com/login` or `https://example.com/login`. Bare addresses are prefixed with `https://`. Explicit HTTP is also accepted. The server checks the scheme, host, port and rejects embedded credentials, whitespace, backslashes and other malformed input. URL strings are saved inside the existing encrypted `website` field. No remote favicon lookup occurs; the original local initial icon remains.

The inventory displays the stored URL, including its path. Clicking it sends the saved account ID to `POST /api/open-website`. The server requires an unlocked session, retrieves the stored URL (rather than trusting a new URL supplied in the request), validates it again and calls `webbrowser.open(url, new=2)`. This requests a new tab in the operating system's default browser, including when the vault runs inside its desktop WebView. Browser behavior may vary by OS settings. A success notification means the launch request was accepted, not that the remote page loaded successfully. Never store passwords or access tokens in URL query strings; they could enter browser history. The program does not verify that destinations are trustworthy.

### Version 2.1: Generate and Clear

GENERATE produces 24 characters using `crypto.getRandomValues()` and rejection sampling over uppercase, lowercase, digits and symbols. Rejection sampling avoids modulo bias. Generation does not guarantee a character from every class. The result fills the password field and refreshes the strength indicator. SHOW toggles the field visibility. CLEAR empties only the password field, masks it, clears the strength indicator and returns focus to the field. It does not delete an account, erase the clipboard or reset the website, username, category or current edit ID. A blank password cannot be saved. Generate again or type a replacement before saving.

### Additional utilities and visual features

- Encrypted notes: Notes -> title and text -> Save. Open/edit loads the note; Delete removes it from current data.
- TOTP: 2FA -> title and Base32 secret -> Save. Generate code displays a six-digit code until the next 30-second boundary; Copy uses clipboard logic. A correct system clock is required. This is a code generator, not two-factor authentication for vault login itself.
- Statistics: active key count, weak count, reused count and favorites count.
- History: newest-first generic actions, maximum 200 records; no secret values intentionally logged. Read/copy and website launch are not recorded as history events. It is not a tamper-proof audit log.
- Settings: lock time, clipboard time, blue/purple/red aura, wallpaper selection and optional synthesized notification sounds. Wallpaper auto mode rotates every 30 seconds. Add supported images to `backgrounds/` and restart/reload to populate the selector.
- Encrypted backup: Settings -> Download encrypted backup. Restore accepts an encrypted `.json` or `.enc` file and the backup's master password, validates/decrypts it, replaces the entire vault and locks the session. Make a current backup first.
- Visual design: Shadow Monarch login gate, awakening notification/animations, holographic dashboard styling, interactive canvas particles, notification animations and original Solo Leveling backgrounds. Particle animation respects reduced-motion preference. Sound is off by default.
- Desktop/tray: the native wrapper embeds the same local application. Tray actions are Show vault, Hide window, Open browser and Exit. Hiding the window does not itself lock the vault; use LOCK or wait for inactivity timeout.

## 5. Data model and persistence

The `vault.enc` file is a JSON envelope; the data values inside it are encrypted and encoded as URL-safe Base64. Base64 alone is not encryption.

| Envelope field | Meaning |
|---|---|
| `version` | Integer 1; unchanged in version 2.1 |
| `master` | Random salt and AES-GCM-wrapped vault key using master-derived key |
| `recovery` | Independent salt and wrapped vault key using recovery-derived key |
| `data` | Encrypted serialized vault data |

Decrypted data from `fresh()` has six top-level fields: `entries`, `deleted`, `notes`, `totp`, `history`, `settings`.

| Object | Fields |
|---|---|
| Active entry | id, label, username, password, website, category, favorite, pinned |
| Deleted entry | Same fields plus deletedAt (Unix seconds) |
| Note | id, title, text |
| TOTP entry | id, title, secret (Base32) |
| History item | time (Unix seconds), message |
| Settings | idle, clipboard, theme, wallpaper, sound |

Entry IDs use `secrets.token_hex(12)`; session tokens and recovery keys use `secrets.token_urlsafe(32)`. `atomic()` writes a temporary file in the vault directory, flushes and fsyncs it, then replaces `vault.enc` using `os.replace`. The in-process reentrant lock serializes API access. There is no multi-process synchronization or multi-user isolation; only one server should access a vault.

## 6. Cryptographic design and threat model

`derive()` uses scrypt with a 16-byte random salt, 32-byte output, N=32768, r=8 and p=1. `seal()` generates a fresh 12-byte nonce per operation, calls AESGCM and stores nonce + authenticated ciphertext/tag. `wrap()` derives separate keys for the master and recovery credentials; their associated data is `master` or `recovery`. The vault payload uses associated data `vault-v1`. Authentication failures prevent decryption. Recovery rewraps the same data key; it does not create a new independent key for old backups.

The server holds the decrypted data, vault key and one session token in memory while unlocked. Each protected request supplies `X-Vault-Token`; the server compares it with `secrets.compare_digest`. Failed auth attempts trigger a shared two-second retry delay. A background sweeper checks expiration every two seconds. Client state is cleared on manual or detected automatic lock, but Python and JavaScript cannot promise secure memory erasure. The API validates Host and Origin where supplied, serves only allowlisted static resources, sets no-store, nosniff, no-referrer and a local-content CSP (inline scripts/styles are permitted). It binds to loopback and does not implement TLS or remote deployment security. Do not expose it to the network.

Important residual risks: weak master passwords can be attacked offline if the encrypted file is stolen; malware, browser extensions, compromised OS, process memory inspection, clipboard managers and physical access to an unlocked session can expose secrets. URL opening hands the destination to an external browser; HTTPS is preferred, but neither HTTPS nor URL validation guarantees site legitimacy. Permanent deletion is logical deletion, not forensic erasure. Backups are independent and must be protected. The product has no independent audit, no hardware-backed keystore, no breach lookup, and no guarantee of enterprise-grade security. Use dummy credentials for evaluation before relying on it.

## 7. HTTP API reference

Base address: `http://127.0.0.1:8765`. JSON POST requests require `Content-Type: application/json` and a body (maximum 20 MB). Protected endpoints require `X-Vault-Token`. The routes below describe intended client usage, not every method accepted by the handler. Successful operations return HTTP 200; invalid input or operation typically returns 400, unauthorized/expired session 401, invalid host/origin 403, unknown routes may return 404 or 400, and failed-auth cooldown returns 429.

| Method / endpoint | Inputs and response |
|---|---|
| GET /api/status | Public; initialized flag |
| GET /api/backgrounds | Public; local wallpaper filenames |
| POST /api/setup | password; token + recovery |
| POST /api/login | password; token |
| POST /api/recover | password (recovery key), newPassword; token + rotated recovery |
| GET /api/state | Sanitized entry metadata, flags, note/TOTP titles, history, settings; not passwords |
| GET /api/ping | Session validity; does not renew idle time |
| POST /api/touch | Empty object; renew idle timer |
| POST /api/lock | Empty object; invalidate session |
| POST /api/put | Entry fields or group=notes/totp; optional existing id |
| POST /api/read | id, optional group; full entry/note or current TOTP code |
| POST /api/flag | id, field=favorite/pinned; toggle |
| POST /api/delete | id, optional group; move active entry to trash or delete other items |
| POST /api/restore | group=deleted, id; restore |
| POST /api/settings | settings object; update validated/clamped options |
| GET /api/backup | Current encrypted envelope |
| POST /api/import | backup envelope, password; replace data and lock |
| POST /api/open-website | id of an active account; request default-browser launch |

Example conceptual body for account creation (use dummy values):

```json
{"label":"Example","username":"demo","password":"dummy-password",
 "website":"example.com/login","category":"Work","favorite":false,"pinned":false}
```

The URL becomes `https://example.com/login`. For opening it, supply only `{"id":"<saved entry id>"}` to `open-website`; the server selects the stored destination. Never log actual session tokens or secrets when debugging.

## 8. Source walkthrough and maintenance

In `server.py`, `derive/seal/unseal/wrap/unwrap` implement cryptography; `fresh/activity/strength/code` handle defaults, history, scoring and TOTP; `atomic/save` persist; `expire/sweeper` enforce idle timeout; `normalize_website` handles validation and normalization; `Handler.route` dispatches requests and authorizes them; `start` creates the loopback server. The `open-website` branch is deliberately protected and restricted to active saved entries.

In `app.js`, `api` handles JSON requests and token headers; `authUI/enter/locked/refresh` manage the gate and client state; `strength/meter` update the generator indicator; `resetForm` handles full account form reset; the `clearPassword` click handler resets only the password. `render` builds account DOM nodes and website click handlers. `renderExtras` builds notes, TOTP, trash, history and settings. `wall` selects backgrounds; timers handle wallpaper rotation, idle activity, ping and particles. `node()` uses textContent for data-driven text rather than injecting HTML.

In `desktop.py`, the server runs on a daemon thread; `webview.create_window` creates the native view and pystray provides its menu. The same backend opens links in both modes, so no separate WebView JavaScript bridge is needed. `upgrade.css` styles the URL and existing visual effects; `index.html` declares form controls and script entry point.

To extend: add a data field to server `put` validation and defaults/migration, then update form and edit handling, sanitized state, rendering and tests. Keep sensitive fields out of state responses unless needed. Add protected operations after token verification. Do not change cryptographic format without migration and compatibility tests. Add dependencies to the appropriate requirements file; use version pinning and dependency review for production distribution.

## 9. Testing and troubleshooting

Run `python test_vault.py` from the project folder with no other instance running. It uses a temporary directory and never writes to the live vault. It checks setup/login, authorization, encrypted storage, duplicate detection, pinning, trash/restore, notes, TOTP, backup/import, recovery, URL normalization, invalid URL rejection and an OS-browser call mocked with `unittest.mock`. `node --check app.js` checks JavaScript syntax when Node.js is installed; `python -m py_compile server.py desktop.py` checks Python syntax. The mocked launch test does not prove that Windows opens the correct browser.

Manual acceptance checklist (not completed in the build environment):

1. Start browser mode and create a disposable test vault. Save an account with `example.com/login`; verify displayed URL and click it. Confirm default browser opens the expected page. Repeat with an explicit HTTPS URL and desktop mode.
2. Edit the URL and save; restart and confirm it persists. Try invalid `javascript:` and `file:` URLs and confirm they are rejected. Leave URL blank and confirm account saves without a link.
3. Generate a password, reveal it, click CLEAR. Confirm field is blank/masked, strength label clears, and label/username/URL/category stay unchanged. Generate again and save. Repeat while editing an existing account; cancel and confirm original saved password still exists.
4. Check lock timeout, manual LOCK, clipboard permissions, recovery rotation, backup restoration, notes, TOTP against a trusted authenticator, wallpaper changes and tray Show/Hide/Exit.

| Symptom | Action |
|---|---|
| Python not found | Install Python and check `py --version` or `python --version` |
| Missing cryptography | Install `requirements.txt` using the same Python interpreter |
| Port 8765 already in use | Stop the other vault process; do not start both launchers |
| Desktop window fails | Install desktop requirements and Windows WebView2; try browser mode |
| Website won't open | Check saved URL, unlock session and OS default browser association; test browser mode |
| Clipboard fails | Allow clipboard access; clear sensitive clipboard manually |
| Login fails | Verify credentials; wait out two-second cooldown; use recovery key if necessary |
| Backup restore fails | Use the master password from the time that backup was made; preserve the existing backup |
| Wallpaper not listed | Place supported image in backgrounds and reload |
| TOTP mismatch | Verify Base32 secret and synchronize system clock |

## 10. Release verification and limitations

Version 3.0 retains the v2.1 vault encryption format, URL handling and Clear action. The game replaces Orbit Lab. Vault backend regression tests pass. Browser automation is blocked by the build environment's Chromium administrator policy; actual browser gameplay, Windows desktop/tray and mobile touch remain to be tested. No security audit has been performed.

## 11. Shadow Dungeon: user guide

Launch the vault normally, unlock it, then click LOCK VAULT & ENTER DUNGEON. The server invalidates the vault session before opening the default browser at `http://127.0.0.1:8766/`. Keep the launcher running. The game may also be opened directly at that address while the service runs; it does not require a vault login. Return to the vault using the header link and unlock again.

| Control | Action |
|---|---|
| WASD or arrow keys | Move |
| Space | Hold to attack nearby enemies |
| Shift | Class skill (20 MP, 3-second cooldown) |
| E | Extract a nearby fallen enemy into your shadow roster |
| Q | Summon a recruited shadow (10 MP, up to five active) |
| P | Pause or resume |
| Touch buttons | Equivalent movement, attacks, extraction and summons |

Choose Assassin (fast melee), Knight (high health, healing skill), or Mage (ranged area attacks). Select an unlocked rank and enter a gate. Cyan is the hunter, red enemies, orange bosses, purple allies and remains. Navigate obstacles; enemies and allies are spectral and can pass through obstacles. Each gate has three waves with a boss on wave three. Clear a rank to unlock the next rank, through E/D/C/B/A/S. Endless mode continues with increasingly difficult waves and a boss every third wave. After a wave, there is a short extraction window. Defeat or retreat ends the run but retains earned progression.

## 12. Game feature reference

| Feature | Implementation |
|---|---|
| Real-time combat | Canvas arena, frame-based movement, proximity attacks, HP/MP and cooldowns |
| Six ranks | Sequential unlocks; higher enemy HP, damage and rewards |
| XP and levels | XP from kills; level threshold is level × 60; two points per level |
| Shadows | Extract corpses within 65 pixels; summon roster members to fight automatically |
| Bosses | Larger orange enemies every third wave; bonus XP, gold and loot |
| Equipment | Weapon and armor slots; equip items in inventory; up to 80 items |
| Skills | Three independent upgrade branches: Power, Vitality, Agility |
| Daily quest | 15 enemy kills per local calendar day; claim 75 gold once |
| Shop | Random gear for 45 gold; heal 50 HP for 15 gold during a run |
| Procedural dungeon | Random obstacle layout and enemy spawn positions, not a multi-room map |
| Achievements | Six milestone titles displayed in progression panel |
| Leaderboard | Ten highest local run scores; no online competition |
| Auto-save | Every five seconds, on key progression events, blur and page exit |
| Effects | Canvas glow, attack bursts, hit particles and health bars |
| Audio | Optional synthesized ambient note sequence and sound effects, no external files |
| Controls | Keyboard and pointer-based touch buttons |
| Resume | Reload restores active run paused; use Pause / resume |
| Classes | Assassin, Knight, Mage; class selection locked during an active run |
| Loot | Common, Rare (27% roll), Legendary (8% roll); rank scales item power |
| Endless | Infinite waves, scaling enemies, personal best wave and local scores |

## 13. Game architecture and data model

```text
Vault origin 127.0.0.1:8765       Game origin 127.0.0.1:8766
  app.js -> protected API           game/index.html
  server.py -> vault.enc             game.js -> Canvas / Web Audio
  POST /api/game-launch              localStorage: shadow-dungeon-v1
      invalidates session
      opens game in default browser ---->
```

`game_server.py` uses a strict allowlist for `/`, `/game.js`, `/game.css`; no vault files, API routes or writes are exposed. Host validation, CSP (`connect-src 'none'`, no framing), and cross-origin opener policy are applied. The game does not fetch vault endpoints, hold tokens or share browser storage with the vault. Separate ports constitute separate web origins, not OS-level sandboxing. A compromised local machine or browser remains outside this isolation guarantee. The game and vault servers run in the same Python process but game HTTP requests have no direct access to vault data. No game data is included in encrypted vault backups.

The game uses browser localStorage under `shadow-dungeon-v1`. Profile fields include level, xp, gold, points, skills, gear, equipped, kills, bosses, clears, shadows, best, rank, achievements (`ach`), scores, quest, class, sound and run. Active run stores rank, mode, wave, hero HP/MP/position/cooldowns, enemies, corpses, allies, obstacles and kill count. It is ordinary editable local game data, not encrypted or tamper-resistant. Changing browser/profile or clearing site data may lose progress; separate browser and desktop contexts can have different profiles. Multiple game tabs can overwrite each other's saves; use one tab. No cloud sync or portable save export is provided.

## 14. Engine walkthrough and extension

`fresh`, `save`, `quest` manage state; `stats`, `xp`, `loot` compute progression; `start`, `wave`, `spawn`, `finish` implement gates; `move`, `chase`, `tick` implement movement and enemy/ally updates; `attack`, `hit`, `extract`, `summon` implement combat; `draw`, `burst` render effects; `tone` and `awakenAudio` synthesize audio; `renderUI` renders profile, shop, skills, achievements and scores; `frame` drives simulation using requestAnimationFrame and caps elapsed time. The code is deliberately dependency-free and consolidated into one game script. Add new classes in `classes`, tune waves in `spawn`/`wave`, and add milestones in `renderUI`. Keep game dependencies local and do not introduce vault API calls or weaken origin restrictions.

## 15. Game verification and troubleshooting

Run `node --check game/game.js`, `python -m py_compile game_server.py server.py desktop.py`, and `python test_vault.py`. Optional browser smoke test: install Playwright (`python -m pip install playwright`) and set `CHROMIUM` to a local Chromium executable, then run `python test_game.py` with both ports free. Browser smoke test requires an environment permitting loopback navigation; the build environment blocked it. HTTP isolation checks executed before that failure and passed. Manual acceptance: play an E gate, extract and summon, defeat its boss, confirm D unlock, buy/equip gear, claim quest, reload and resume, try endless and sound, check touch controls, then verify vault requires login. The game is a compact 2D arena RPG, not a full commercial game; balance, long sessions, accessibility and cross-browser behavior are not exhaustively tested.

If the game does not open, check port 8766 and manually navigate to the game address. If port 8765 or 8766 is occupied, stop the competing process. If audio is silent, enable Sound and interact with the page. If movement pauses after changing tabs, click Pause / resume. If progress disappears, check that the same browser profile is in use and localStorage is enabled. Installation dependencies may require internet once; runtime gameplay is offline.
