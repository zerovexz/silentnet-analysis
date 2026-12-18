# SilentNet — Starter Notes

## 1. Delivery and disguise

SilentNet is distributed as a Minecraft **Fabric mod** or as part of a bundled "hack
client". The JAR presents itself as a benign mod (reported under names such as
*Library*). The disguise matters: it lowers user suspicion and lets the payload ride
inside legitimate-looking mod packs, which is the same delivery pattern seen across the
Minecraft MaaS family (WeedHack, Jevil).

## 2. Staged execution

The family uses a **two-stage** design:

- **Stage 1 (Java loader):** boots inside the JVM, reads the Minecraft **session token**,
  and performs early environment checks. It then spawns a **separate Java process** to
  isolate the malicious logic from the host mod.
- **Stage 2 (Python payload):** the main logic runs in a staged Python component. This
  split (Java → Python) is unusual for Minecraft malware and is a useful detection
  seam: a Fabric mod that shells out to `python`/`pythonw` is anomalous.

The staged execution also serves anti-analysis: the interesting behavior is separated
from the innocuous-looking loader, so a quick static look at the JAR alone undercounts
the family.

## 3. Command and control (EtherHiding)

C2 resolution uses a **Polygon smart contract** rather than a hardcoded domain or DNS:

- The loader issues an `eth_call` against a contract on Polygon mainnet.
- Function selector `0xce6d41de` returns the **current C2 domain** as a string.
- This "EtherHiding" technique makes the C2 pointer effectively un-take-down: there is
  no registrar and no DNS record to seize, because the domain name lives inside
  contract storage and can be rotated by the operator.

Secondary infrastructure is resolved through **web-service dead drops** — references to
Telegram and Steam endpoints used to retrieve or rotate C2 information. This blends C2
lookup traffic with legitimate web-service noise.

**Detection implication:** DNS/blocklist defenses are weak here. Look for the
`eth_call` pattern and Polygon RPC endpoints in network telemetry, and for the
Java→Python process hand-off on the host.

## 4. Persistence

Persistence is established through a **Windows Registry Run key** (reported module
`app_util_registry.py`). A Run key entry survives reboot and is the simplest persistence
choice; it is also detectable via standard Run-key monitoring.

## 5. Anti-analysis

- VM / environment checks before the payload proceeds.
- Staged execution separates loader logic from malicious logic.
- C2 rotation via contract storage avoids static IOC pinning.

## 6. Exfiltration targets

- **Minecraft session tokens** (the primary prize — enables account/session abuse).
- Credential material consistent with the stealer side of the MaaS offering.

## 7. Open questions

- Exact contract address and ABI were not independently confirmed here; treat the
  selector `0xce6d41de` as the stable anchor and re-derive the address from fresh
  samples.
- Whether the Python stage persists additional data beyond session tokens needs
  sample-level confirmation.

## 8. Detection notes

See `rules/silentnet_starter.yar`. Strong host signals: a Fabric mod JAR that spawns a
Python process and writes a Run key. Strong network signals: `eth_call` to a Polygon RPC
resolving a domain, plus Telegram/Steam dead-drop lookups.

> Archived starter notes from the initial commit; later commits replace this file with the full write-up.
