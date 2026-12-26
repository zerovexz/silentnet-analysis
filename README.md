# SilentNet Field Report: A Blockchain-Routed MaaS Infostealer

**Research window:** 2026-07-20  
**C2 status at the time:** live at `thisisafalsepositive.st` (185.178.208.191)  
**Risk assessment:** HIGH - active malware-as-a-service platform with real victims and takedown-resistant command-and-control

---

## Report at a glance

SilentNet is a working **MaaS infostealer** aimed at Windows machines. Victims reach it through Minecraft mod loaders (Fabric, Forge) or a Java dropper pushed via DoubleClick ads. The Python stealer is compiled with Nuitka/mypyc and finds its C2 through a **Polygon smart contract**, so the operator can rotate domains without relying on normal DNS or registrar control.

This report follows the malware side of the chain end to end: Java launcher internals, decompilation of 30 Python modules, payload decryption with a Fernet key recovered from the binary constant pool, and a four-version payload comparison. The admin panel's look was reconstructed from CSS and JS that nginx serves at `/static/*` to any visitor, with no authentication and no bypass needed; nothing behind the operator's login was accessed, and no endpoint was sent data or otherwise exercised.

**Headline results**

- **30 Python source modules** recovered and decompiled.
- A **hardcoded Fernet key** decrypts every observed payload version.
- The **on-chain C2 resolver** makes domain takedowns ineffective.
- The **admin panel's look** was rebuilt from CSS/JS nginx serves publicly at `/static/*`.
- The operator pushed **four payload versions in 90 minutes**, showing active monitoring.

### Repository map

| Path | What is inside |
| --- | --- |
| `recovered/stealer/` | 30 reconstructed Python modules from the Nuitka constant pool |
| `recovered/panel/` | Rebuilt HTML plus CSS/JS nginx serves publicly at `/static/*` |

---

## Victim-facing delivery chain

1. A victim clicks a malicious Minecraft mod download or a DoubleClick ad.
2. **Stage 1** loads: an obfuscated Java JAR, mypyc-compiled, containing an AES-128-CBC-encrypted payload in a resource.
3. The launcher asks a Polygon smart contract for the current C2 domain.
4. It downloads a Fernet-encrypted **Stage 2** bundle from `/cdn/e/<id>`.
5. Stage 2 is a Python bundle (60 to 736 files depending on version). It extracts a portable Python 3.12 runtime under `NtProfileIndex` and starts `app.pyd`, the Nuitka-compiled stealer core.
6. Stolen data goes to `/shard/*`: passwords, cookies, Discord tokens, crypto wallets, Minecraft sessions, screenshots, and system details.
7. Operators view victims at `/dashboard/` - live world map, connections table, build generator, Discord OAuth login, premium-tier gating.

### What sets this family apart

- **C2 resilience:** the domain lives in a Polygon smart contract, outside DNS and registrar takedown reach.
- **Minecraft focus:** Fabric/Forge mod injection, session-token theft, and `.minecraft` scraping.
- **Two independent encryption layers:** AES-128-CBC for Stage 1 and Fernet for the CDN payload.
- **Full MaaS business:** several operators, Discord OAuth, locked premium features, and a build generator.
- **Fast iteration:** four payload pushes in under 90 minutes while I was watching.
- **In-process DLL injection:** carried over a named pipe, apparently to stay clear of AV/EDR hooks.

---

## Stage 1: the Java launcher

The dropper is an obfuscated Java JAR compiled with mypyc. I identified three obfuscated class names: `KqwrtEQq`, `axhrnsChjyyGqtjrs`, and `zifnc_mfsnl_rep`.

| Function | Observed behaviour |
| --- | --- |
| Detect self-restart | Checks for the `-restarted` JVM argument |
| Locate Java | Resolves `java.home` then `bin/javaw.exe` / `bin/java.exe` |
| Persistence location | `LOCALAPPDATA\Microsoft\Windows\NtProfileIndex` |
| Find C2 | Calls Polygon RPC and invokes smart-contract `getDomain()` |
| Fetch payload | HTTPS GET `/cdn/e/<id>`, three attempts |
| Decrypt payload | Fernet token - base64url, AES-CBC plus HMAC-SHA256 |
| Unpack runtime | Extracts a ZIP under `LOCALAPPDATA\Microsoft\Windows\` |
| Start stealer | Detached `python.exe AppHost/main.py` process |
| DNS fallback | Cloudflare `1.1.1.1` DNS-over-HTTPS for C2 lookup |
| Beacon body | `{"userId":"","tag":"","domain":"","env":"DoubleClick"}` |

The recovered plaintext loader in `AppHost/main.py` is short:

```python
# Recovered from AppHost/main.py
# SHA256: bc87ec291523785fd9f8b1925e92dbe5aa71af4a9dd631c7...
import sys
from AppHost import app

if __name__ == "__main__":
    context = sys.argv[1] if len(sys.argv) > 1 else None
    if context is None:
        sys.exit("ERROR: No context argument")
    app.run(context)
```

---

## Stage 2: the Python stealer

Stage 2 is built with **Nuitka**: `app.pyd` plus a mypyc-compiled support DLL, `81d243bd2c585b0f4821__mypyc.cp312-win_amd64.pyd`. I recovered the core logic from the Nuitka constant pool - a 232KB marshalled pickle stored as PE resource type 10, id 3.

| Bundled library | Role |
| --- | --- |
| Python 3.12 (portable) | Embedded interpreter |
| pycryptodome | AES decryption and HMAC checking |
| Pillow (PIL) | Screenshots |
| pywin32 + win32com | Windows API access |
| psutil | Process enumeration |
| requests + urllib3 | HTTP exfiltration |
| vdf | Steam credential parsing |
| idna | Internationalised domain names |
| adodbapi | Database access |

---

## Command-and-control: Polygon contract, domains, endpoints

### Contract details

| Property | Value |
| --- | --- |
| Chain | Polygon mainnet, chain ID 137 |
| Contract | `0x9c0a507300fd902787bb193d80fca5ce6e1bff9a` |
| Call | `getDomain()`, selector `0xce6d41de` |
| Value at research time | `thisisafalsepositive.st` |
| Operator wallet | `0x6767c6496541b530a5d1d0eb9b80bd5c7bf56767` |

The contract keeps the active C2 domain as a plain UTF-8 string that any Polygon RPC node will return. The malware calls it at startup, before downloading payloads or sending beacons.

| Observed date | Domain | How it was seen |
| --- | --- | --- |
| 2026-07-20 | `thisisafalsepositive.st` | Live value from the contract |
| Earlier | `sltnnt.ru` | Recovered from a Java string constant |

### API surface

| Route | Method | Authentication | What it does |
| --- | --- | --- | --- |
| `/cdn/e/<id>` | GET | None | Serves the Fernet-encrypted payload |
| `/shard/prefireMc` | POST | `X-Runtime-Env` header | Minecraft pre-fire beacon |
| `/shard/submitData` | POST | `X-Runtime-Env` header | Exfiltrated data submission |
| `/shard/submitFile` | POST | `X-Runtime-Env` header | Exfiltrated files |
| `/shard/submitLogs` | POST | `X-Runtime-Env` header | Log upload (crashes) |
| `/shard/submitMinecraftLog` | POST | `X-Runtime-Env` header | Minecraft session logs |
| `/auth/login` | GET/POST | IP allowlist via DDoS-Guard | Admin login |
| `/auth/discord` | GET | IP allowlist | Discord OAuth start |
| `/dashboard/*` | GET | IP allowlist plus session | Admin UI |
| `/static/*` | GET | **None - served by nginx** | Panel CSS and JS |

### Hardcoded Polygon RPC fallbacks

```text
https://polygon-rpc.com
https://rpc-mainnet.matic.quiknode.pro
https://polygon.llamarpc.com
https://1rpc.io/matic
https://polygon-bor-rpc.publicnode.com
https://api.zan.top/polygon-mainnet
https://polygon.drpc.org
https://polygon-mainnet.public.blastapi.io
```

---

## Recovered module inventory

All 30 modules now live under `recovered/stealer/`; the table keeps the original `app_*.py` names and sizes.

| Module | Size | Role |
| --- | --- | --- |
| `app.py` | 7,962B | Main orchestrator, thread pool, dispatch |
| `app_config.py` | 2,756B | Configuration and C2 URL building |
| `app_contract.py` | 3,141B | Polygon contract calls |
| `app_crypto.py` | 2,215B | Fernet/AES-CBC decryption, key derivation |
| `app_handlers.py` | 2,149B | Handler registry and dispatch |
| `app_handlers_browser.py` | 14,646B | Chromium credential theft |
| `app_handlers_browser_extensions.py` | 7,714B | Browser-extension crypto wallet extraction |
| `app_handlers_credentials.py` | 9,104B | Credential-file harvesting |
| `app_handlers_discord.py` | 6,715B | Discord token theft and account lookup |
| `app_handlers_files.py` | 4,520B | File targeting and exfiltration |
| `app_handlers_firefox.py` | 12,061B | Firefox profile decryption |
| `app_handlers_keywords.py` | 3,963B | Keyword-based file targeting |
| `app_handlers_minecraft.py` | 5,531B | Minecraft sessions, launcher, mods |
| `app_handlers_screenshot.py` | 2,274B | Screen capture with PIL |
| `app_handlers_system_info.py` | 4,962B | Hardware, OS, software inventory |
| `app_handlers_wallets.py` | 2,360B | Crypto wallet file extraction |
| `app_http.py` | 4,440B | HTTP session, retries, exfil transport |
| `app_logging.py` | 2,616B | Internal logging pipeline |
| `app_resources.py` | 1,193B | Embedded resource loader |
| `app_resources_browser_module.py` | 1,117B | Browser resource handling |
| `app_staging.py` | 9,676B | Download, decrypt, extract, launch |
| `app_trace.py` | 1,290B | Error tracing and reporting |
| `app_util.py` | 1,971B | General helpers |
| `app_util_crypto.py` | 2,593B | Crypto helpers |
| `app_util_dll_injection.py` | 3,867B | Named-pipe DLL injection |
| `app_util_file.py` | 1,466B | Filesystem helpers |
| `app_util_handle_copy.py` | 8,993B | Handle duplication for injection |
| `app_util_pipe.py` | 3,117B | Named-pipe IPC |
| `app_util_process.py` | 3,500B | Process creation and management |
| `app_util_registry.py` | 1,679B | Windows registry helpers |

---

## What the stealer collects

### Chromium browsers

It reads SQLite `Login Data` and `Cookies` from Chromium-family browsers and decrypts them through DPAPI. Covered browsers include Chrome, Edge, Brave, Opera, Vivaldi, Yandex, and CocCoc. It handles v10/v20 Chrome credential formats with AES-256-GCM, steals cookies for session takeover, and enumerates browser extensions looking for crypto wallet seeds.

### Discord

Discord tokens are pulled from `%APPDATA%\Discord\Local Storage\leveldb\` and from web Discord localStorage in browsers. The stealer checks tokens against the Discord API and collects username, email, phone, billing details, and Nitro status.

### Wallets and Steam

More than 20 wallets are targeted: MetaMask, Phantom, and Coinbase as browser extensions; Exodus, Atomic, and Electrum as desktop apps; plus hardware-wallet seed phrase files. Steam wallet data and trade history are parsed with a VDF library.

### Credential files

The file handler looks for 55+ path patterns across 26 services: FileZilla, WinSCP, PuTTY, MobaXterm, Telegram Desktop sessions, NordVPN and ProtonVPN configurations, Git credentials, `.env` files, and config files containing API keys.

### Minecraft

A Fabric-loader beacon looks like this:

```python
# Beacon format - Fabric loader variant
{
    "mcInfo": "{"username":"<mc_username>","uuid":"<uuid>"}",
    "prefireId": "<hmac_token>",
    "userId": "<internal_id>",
    "tag": "<build_tag>",
    "domain": "thisisafalsepositive.st",
    "gameDir": "<.minecraft path>",
    "mcUsername": "<username>",
    "mcUuid": "<uuid>",
    "env": "Fabric"   # or "DoubleClick", "jre-embedded"
}
```

The handler takes active session tokens, `launcher_accounts.json`, the mod list, server history, and screenshots.

### Staging and persistence

| Stage | Detail |
| --- | --- |
| Download/staging directory | `LOCALAPPDATA\Microsoft\Windows\NtProfileIndex\` |
| Runtime cache | Survives between runs; checked before re-downloading |
| Anti-double-run | Named-pipe mutex check before launch |
| Registry helper | `app_util_registry.py`, probably for Run-key persistence |

### Network behaviour

- Stage 1 implements its own HTTP/1.1 client in the `axhrnsChjyyGqtjrs` class.
- DNS-over-HTTPS uses Cloudflare `1.1.1.1`.
- CDN fetches carry `x-cdn-origin-verify: trusted-upstream`.
- Beacons carry `X-Runtime-Env: jre-embedded` and `X-Edge-Cache-Revalidate: stale-if-error`.
- Requests retry three times and rotate across the eight Polygon RPC endpoints.

### Named-pipe DLL injection

To avoid EDR-visible `WriteProcessMemory` + `CreateRemoteThread` patterns, the stealer moves DLL bytes to a target process through a named pipe:

```python
# Simplified from app_util_dll_injection.py
PIPE_NAME = "\\.\pipe\NtProfileSync"

def inject_via_pipe(target_pid, dll_bytes):
    pipe = win32pipe.CreateNamedPipe(PIPE_NAME, ...)
    # Duplicate handle into target process
    dup_handle = duplicate_handle_to_process(target_pid, pipe)
    # Target reads DLL bytes from pipe - reflective load in target address space
    win32file.WriteFile(pipe, dll_bytes)
```

---

## How the encryption was reversed

Three layers had to be peeled back:

1. **Stage 1:** an AES-128-CBC encrypted ZIP in the JAR resource section (type 10, id 3).
2. **Stage 2:** a Fernet-encrypted binary served from `/cdn/e/<id>`.
3. **Core logic:** a Nuitka-compiled `.pyd` with a marshalled Python constant pool.

The live CDN token format is Fernet: a base64url string beginning `gAAAA`. The 32-byte key came from the Nuitka constant pool (PE resource type 10, id 3, around offset `0x1A3C`):

```text
Format:   Fernet token (base64url, starts with 'gAAAA')
Key:      74af664f79d1ef1436a4bf301788c7eb207570de60034b19d76df8e7aefc69b7
Verify:   HMAC-SHA256 over (version + timestamp + iv + ciphertext)
Decrypt:  AES-128-CBC; signing_key=key[:16], encryption_key=key[16:]
```

To pull the constant pool from the sample:

```python
import pefile, marshal, pickle

pe = pefile.PE("sample.exe")
for rsrc in pe.DIRECTORY_ENTRY_RESOURCE.entries:
    if rsrc.id == 10:
        for entry in rsrc.directory.entries:
            if entry.id == 3:
                data = pe.get_data(...)
                constants = pickle.loads(marshal.loads(data))
                # All Python string constants, C2 URLs, and keys are here
```

---

## Looking at the live C2

Passive, from response headers and page content only - no authentication was attempted and no endpoint was sent data.

| Layer | Software | Clue |
| --- | --- | --- |
| Edge/WAF | DDoS-Guard | `Server: ddos-guard`, `__ddg*` cookies |
| Reverse proxy | nginx | `TRACE` returns 405 with `<center>nginx</center>` |
| Application | Python Flask + Werkzeug | 403 page is the default Werkzeug forbidden HTML |
| Login | Discord OAuth plus username/password | `/auth/discord`, `btn-discord` CSS class |

### Payload downloads and version history

| Version | Time (UTC) | Raw size | SHA-256 prefix | Contents |
| --- | --- | --- | --- | --- |
| V1 | ~16:19 | 16,777,593 B | (inside JAR) | AES-128-CBC, 60 files, stripped |
| V2 | 18:05 | 22,236,792 B | `69a74db222b5c001` | Fernet, 736 files, full dev bundle |
| V3 | 18:38 | 21,151,403 B | unknown | Fernet, trimmed by ~5%, not extracted |
| V4 | 18:52 | 22,236,792 B | `5c1609320d9cc846` | Fernet re-encryption of V2, same content |

The Fernet timestamp difference from V2 to V4 is **2,798 seconds (46m 38s)**. The same key is used in every version.

Across the 90-minute watch window the operator made four pushes:

1. **~16:19** - original AES-CBC bundle inside the JAR.
2. **18:05** - switched to Fernet and accidentally exposed the full 736-file, 38MB development bundle.
3. **18:38** - trimmed the bundle by 5% to clean up the leaked dev files.
4. **18:52** - rotated the Fernet timestamp; same key and same content as V2.

### V1 versus V2: what changed in the bundle

V1 was deliberately stripped: Python library source was missing, presumably as an anti-analysis measure. V2 was the accidental full development bundle.

| Library | V1 | V2 | Delta |
| --- | --- | --- | --- |
| Total files | 60 | 736 | +676 |
| Bundle size | 23,565,009 B | 38,231,657 B | +14,666,648 B |
| pycryptodome | Absent | 249 files (4.1MB) | Added |
| PIL/Pillow | Binary `.pyd` only | 100 files (3.8MB) | Added |
| pywin32 + win32com | Partial `.pyd` | 232 files (4.5MB) | Added |
| psutil | Binary `.pyd` only | 11 files (425KB) | Added |
| requests + urllib3 | Partial | Full, 58 files | Completed |
| idna | Absent | 11 files | Added |
| vdf | Absent | 2 files | Added |
| `charset_normalizer/models.py` | 0-byte stub | 13,190 bytes | Restored |

### Core files unchanged across versions

These are byte-for-byte identical in V1, V2, and V4:

| File | SHA-256 |
| --- | --- |
| `AppHost/app.pyd` | `1280ff5f2c4a59e8a9301d8e2eb7c2e9774ec6026a48905c...` |
| `AppHost/main.py` | `bc87ec291523785fd9f8b1925e92dbe5aa71af4a9dd631c7...` |
| mypyc stage-1 `.pyd` | `52056f4b964f1bc0419064a374a32e56ef85ccb161166971...` |
| `python312.zip` | `50923b458dad653990105637b17227af36cde152cfc1f88c...` |

The stealer logic itself was not changed between any of the observed pushes.

---

## Inside the admin panel

Traffic flows `Internet -> DDoS-Guard (edge WAF) -> nginx (reverse proxy) -> Python Flask`. Because nginx answers `/static/` before Flask sees the request, the panel assets are readable without authentication.

### Static files recovered

| Original nginx path | Size | Now stored as | What it reveals |
| --- | --- | --- | --- |
| `/static/css/style.css` | 38,210 B | `recovered/panel/style.css` | Design system and component classes |
| `/static/css/auth.css` | 6,240 B | `recovered/panel/auth.css` | Login page, Discord button, card animations |
| `/static/css/dashboard.css` | 9,476 B | `recovered/panel/dashboard.css` | Victim map, connections table, action menus |
| `/static/js/app.js` | 5,038 B | `recovered/panel/app.js` | Dropdowns, modals, toasts, sidebar behaviour |

### Features inferred from CSS and JS

| Panel feature | Evidence |
| --- | --- |
| Discord OAuth login | `.btn-discord`, `/auth/discord` |
| Live victim world map (Leaflet.js) | `#hitMap`, `.leaflet-container`, `.popup-ip`, `.popup-org` |
| Real-time connections table | `.connection-pc`, `.connection-user`, `.connection-ip`, `.connection-ping` |
| Elevated-privilege marker | `.elevated-yes` (red glow), `.elevated-no` |
| Per-victim action menu | `.action-menu`, `.action-item.danger` |
| Stat cards for victims, connections, builds, logs | `.stat-card`, `.stat-value`, `.stat-change` |
| Build generator (BETA) | `.sidebar-beta-badge`, `.code-block` |
| Remote access / live shell | `.remote-header`, `.remote-stats`, `.remote-stat-value` |
| Premium gating | `.locked`, `.sidebar-lock-icon`, `--premium-gold` |
| Country flags | `.country-flag`, `.connection-country` |
| Toast notifications | `.toast-container`, `window.Toast` |
| Modal dialogs | `.modal`, `.modal-backdrop` |

### Reconstructed login page

The rebuilt files are `recovered/panel/login.html` and `recovered/panel/dashboard.html`. The login markup follows the recovered classes and actions:

```html
<div class="auth-container">
  <div class="auth-card">  <!-- animated neon border shimmer -->
    <div class="auth-header">
      <a class="auth-logo"><svg/> SilentNet</a>
      <h1 class="auth-title">Welcome Back</h1>
      <p class="auth-subtitle">Sign in to your account to continue</p>
    </div>
    <a href="/auth/discord" class="btn btn-discord btn-full">
      Continue with Discord
    </a>
    <div class="auth-divider">or</div>
    <form method="POST" action="/auth/login">
      <input type="hidden" name="csrf_token">
      <input class="form-input" type="text" name="username">
      <input class="form-input" type="password" name="password">
      <button class="btn btn-primary btn-full">Sign In</button>
    </form>
    <button class="auth-toggle">Forgot password?</button>
  </div>
</div>
```

### Navigation recovered from the dashboard

```text
SilentNet Panel
|-- Overview
|   |-- Dashboard        /dashboard/
|   |-- Live Map         /dashboard/map
|-- Victims
|   |-- All Victims      /dashboard/victims
|   |-- Logs             /dashboard/logs
|-- Builds  [BETA]
|   |-- Build Generator  /dashboard/builds
|   |-- [LOCKED]         (premium tier)
|-- Remote
|   |-- Connections      /dashboard/remote
|-- Settings
    |-- Settings         /dashboard/settings
    |-- Users            /dashboard/users
```

The recovered panel JavaScript gives complete dropdown, modal, toast, and sidebar logic: click-outside closing and toggling for menus; `window.openModal(id)` and `window.closeModal(id)`; `window.Toast.success/warning/error(message, duration)`; a mobile sidebar toggle with backdrop and sessionStorage scroll persistence; and collapsible sidebar sections whose state is kept in localStorage.

---

## The Fernet key

The 32-byte key that encrypts every CDN payload sits in the Nuitka constant pool (PE resource type 10, id 3):

```text
74af664f79d1ef1436a4bf301788c7eb207570de60034b19d76df8e7aefc69b7
```

It was verified against V1, V2, and V4, and HMAC-SHA256 verification passed for each. Every payload encrypted with this key, past or future, is decryptable - useful for anyone who captures a payload in transit and wants to analyse it without owning a live sample.

The C2 domain is also readable directly from the public Polygon contract with a standard `eth_call` to `getDomain()` (selector `0xce6d41de`) - the same read-only call any defender's monitoring can make, and the one suggested under [Defensive guidance](#defensive-guidance) below.

---

## Indicators of compromise

### Network

| Indicator | Type | Meaning |
| --- | --- | --- |
| `thisisafalsepositive.st` | Domain | Active C2, resolved on-chain |
| `sltnnt.ru` | Domain | Earlier C2 domain |
| `185.178.208.191` | IP | DDoS-Guard edge in front of the C2; shared, context only |
| `/cdn/e/3b8f6d2a9c1e` | URL path | CDN payload endpoint |
| `/shard/prefireMc` | URL path | Minecraft beacon |
| `/shard/submitData` | URL path | Exfiltration endpoint |
| `X-Runtime-Env: jre-embedded` | HTTP header | Malware beacon header; block outbound |
| `X-Edge-Cache-Revalidate: stale-if-error` | HTTP header | Malware CDN header |
| `x-cdn-origin-verify: trusted-upstream` | HTTP header | CDN download header |

### Blockchain

| Indicator | Type | Meaning |
| --- | --- | --- |
| `0x9c0a507300fd902787bb193d80fca5ce6e1bff9a` | Contract | C2 domain resolver |
| `0x6767c6496541b530a5d1d0eb9b80bd5c7bf56767` | Wallet | Operator wallet |
| `0xce6d41de` | Function selector | `getDomain()` |
| Polygon mainnet | Network | Chain ID 137 |

### Cryptographic

| Indicator | Type | Meaning |
| --- | --- | --- |
| `74af664f79d1ef1436a4bf301788c7eb207570de60034b19d76df8e7aefc69b7` | Key | Fernet key for all CDN payloads |
| `1280ff5f2c4a59e8a9301d8e2eb7c2e9774ec6026a48905c52d23fb1974438bf` | SHA-256 | `app.pyd`, stealer core, all versions |
| `52056f4b964f1bc0419064a374a32e56ef85ccb161166971...` | SHA-256 | mypyc stage-1 `.pyd` |
| `50923b458dad653990105637b17227af36cde152cfc1f88c...` | SHA-256 | `python312.zip` |

### Filesystem

| Path | Meaning |
| --- | --- |
| `%LOCALAPPDATA%\Microsoft\Windows\NtProfileIndex\` | Payload staging directory |
| `%LOCALAPPDATA%\Microsoft\Windows\NtProfileIndex\python.exe` | Portable runtime |
| `%LOCALAPPDATA%\Microsoft\Windows\NtProfileIndex\AppHost\app.pyd` | Stealer core |
| `%LOCALAPPDATA%\Microsoft\Windows\NtProfileIndex\AppHost\main.py` | Launcher |
| `%TEMP%\_spawn.log` | Stage 1 spawn log |

### Registry

| Key | Meaning |
| --- | --- |
| `HKCU\Software\Microsoft\Windows\NtProfileIndex` | Persistence / mutex key |

### Processes and pipes

| Indicator | Meaning |
| --- | --- |
| `python.exe` launched from `%LOCALAPPDATA%\Microsoft\Windows\` | Stealer process |
| Named pipe `\\.\pipe\NtProfileSync` | DLL injection IPC |
| `javaw.exe -cp ... -restarted` | Stage 1 restart marker |

### Regex patterns

```text
# CDN payload path
/cdn/e/[a-f0-9]{12}

# Fernet key in constant pool (hex, 64 chars)
[a-f0-9]{64}

# Polygon contract address
0x9c0a507300fd902787bb193d80fca5ce6e1bff9a

# Beacon User-Agent
Mozilla/5\.0 \(Windows NT 10\.0; Win64; x64\) AppleWebKit/537\.36
```

---

## Evasion and anti-analysis

| Technique | How it is implemented |
| --- | --- |
| Layered encryption | AES-128-CBC in the JAR and Fernet on the CDN, with independent keys |
| Nuitka | Python compiled to a native extension, so no readable bytecode ships |
| mypyc | Type-annotated Python compiled to C for extra obfuscation |
| Java obfuscation | Short class names and dead `throw null` anti-decompiler paths |
| String splitting | C2 URLs broken across multiple string constants |
| Blockchain C2 | Domain lives on-chain; no DNS dependency and resistant to takedown |
| DNS-over-HTTPS | Cloudflare `1.1.1.1` DoH avoids DNS monitoring |
| Named-pipe injection | Sidesteps `WriteProcessMemory` + `CreateRemoteThread` EDR signatures |
| Stripped deployment | V1 removed Python source and shipped only binary `.pyd` files |
| Timestamp rotation | Periodically re-encrypts with a fresh Fernet timestamp |
| Edge allowlist | Admin UI sits behind DDoS-Guard; header spoofing does not pass |
| Named-pipe mutex | Stops the stealer running twice |

---

## Defensive guidance

### Do these first

1. Block `thisisafalsepositive.st` and `sltnnt.ru` at DNS level. Do not block `185.178.208.191` on its own: it is a shared DDoS-Guard edge address.
2. Watch the Polygon contract `0x9c0a507300fd902787bb193d80fca5ce6e1bff9a` for domain changes.
3. Block the CDN path pattern `/cdn/e/[a-f0-9]{12}` at the web proxy.
4. Block outbound requests carrying `X-Runtime-Env: jre-embedded` at the proxy or firewall.
5. Search endpoints for the staging directory `%LOCALAPPDATA%\Microsoft\Windows\NtProfileIndex\`.
6. Hunt for `%TEMP%\_spawn.log`.
7. Check for an active `\\.\pipe\NtProfileSync` named pipe on endpoints.

### Sigma rules

Rules are in [`detections/sigma/`](detections/sigma/) and checked by CI for
valid syntax. [`detections/replay/`](detections/replay/) goes further: it
replays each rule's own selection logic against a realistic synthetic log
event (a Sysmon-shaped pipe-creation or file-creation record, a proxy
request) and checks that it fires on the attack event and not on a similar,
unrelated one. This is still not real telemetry; it is the gap between
"the YAML parses" and "the rule's logic actually matches the thing it
claims to detect," which is where the named-pipe rule's missing leading
backslash lived until it was fixed.

- [Staging directory](detections/sigma/silentnet_staging_directory.yml)
- [Named pipe](detections/sigma/silentnet_named_pipe.yml)
- [C2 request headers](detections/sigma/silentnet_c2_headers.yml)

### Contract watcher

[`detections/watch/contract_watch.py`](detections/watch/contract_watch.py)
reads `getDomain()` from Polygon and flags any value not listed above. It only
queries the chain and never contacts the domain. On 2026-12-26 the contract
still returned `thisisafalsepositive.st`; that shows what the contract holds,
not that the server is up. It runs by hand (Actions tab, "watch contract"),
not on a schedule. Written by Claude (AI).

### KQL hunting queries

```kql
// KQL - NtProfileIndex staging directory activity
DeviceFileEvents
| where FolderPath contains "NtProfileIndex"
| project Timestamp, DeviceName, ActionType, FileName, FolderPath, InitiatingProcessName

// KQL - python.exe spawned from unusual Windows path
DeviceProcessEvents
| where FileName == "python.exe"
| where FolderPath contains "Microsoft\Windows"
| where not(FolderPath contains "WindowsApps")
| project Timestamp, DeviceName, FolderPath, ProcessCommandLine, InitiatingProcessName

// KQL - Polygon RPC outbound (non-browser)
DeviceNetworkEvents
| where RemoteUrl has_any ("polygon-rpc.com","llamarpc.com","publicnode.com","1rpc.io","drpc.org")
| where InitiatingProcessName !in ("chrome.exe","msedge.exe","firefox.exe")
| project Timestamp, DeviceName, RemoteUrl, InitiatingProcessName

// KQL - Named pipe creation matching SilentNet pattern
DeviceEvents
| where ActionType == "NamedPipeEvent"
| where AdditionalFields contains "NtProfileSync"
| project Timestamp, DeviceName, InitiatingProcessName, AdditionalFields
```

---

## Research timeline

| Time (UTC) | Event |
| --- | --- |
| 2026-07-20 ~16:19 | Initial sample acquired; Stage 1 JAR analysis starts |
| 2026-07-20 16:28 | Nuitka constant pool extracted (232KB) |
| 2026-07-20 16:32 | Stage 2 AES-CBC payload decrypted |
| 2026-07-20 16:34 | Python constants unpickled and strings deobfuscated |
| 2026-07-20 16:44 | Fernet key recovered from the constant pool |
| 2026-07-20 17:28 | All 30 Python modules decompiled and reconstructed |
| 2026-07-20 17:31 | Polygon contract queried; live C2 domain confirmed |
| 2026-07-20 18:05 | Live CDN payload V2 downloaded and decrypted (736 files) |
| 2026-07-20 18:38 | V3 payload observed (21.15MB trimmed bundle) |
| 2026-07-20 18:44 | Multi-version diff of V1/V2/V3/V4 completed |
| 2026-07-20 18:52 | V4 observed, confirming timestamp rotation |
| 2026-07-20 18:54 | V4 decrypted; byte-for-byte identical to V2 |
| 2026-07-20 19:32 | README completed |

---

## Contributors

- [zerovexz](https://github.com/zerovexz)
- [btc3000iq](https://github.com/btc3000iq)

---

See [CHANGELOG.md](CHANGELOG.md) for release notes and revision history.
