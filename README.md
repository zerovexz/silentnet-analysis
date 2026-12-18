# SilentNet — Starter Notes

Original analysis notes on **SilentNet**, a Java-based RAT / infostealer sold as a
malware-as-a-service (MaaS) product, commonly masquerading as a Minecraft Fabric mod
or "hack client".

These notes were written from public reporting and sample-level reasoning. They are an
original summary, not a copy of any existing write-up. Sources are listed at the bottom
and credited in place.

## Family snapshot

| Field | Value |
|---|---|
| Type | RAT / infostealer (MaaS) |
| Platform | Java loader → Python payload |
| Disguise | Minecraft Fabric mod / hack client (e.g. "Library") |
| C2 | Polygon smart contract (EtherHiding) + web-service dead drops |
| Persistence | Windows Registry Run key |
| Anti-analysis | VM / environment checks, staged execution |

## Execution chain (summary)

1. A trojanized Fabric mod (JAR) is delivered through mod packs or fake "hack client"
   downloads.
2. The Java loader reads the Minecraft session token.
3. The loader spawns a separate Java process and hands off to a Python payload that
   carries the main malicious logic.
4. The C2 domain is resolved by an `eth_call` to a Polygon contract
   (function selector `0xce6d41de`), which returns the current C2 domain as a string.
5. Telegram / Steam endpoints are used as dead-drop resolvers for secondary
   infrastructure.
6. Persistence is established via a Registry Run key; session tokens and credential
   material are exfiltrated.

## Repo map

- `notes/known-facts.md` — detailed behavior: stages, C2, persistence, anti-analysis, exfil
- `notes/indicators.md` — indicators and detection surface
- `rules/silentnet_starter.yar` — starter YARA rule (tune against your own samples)

## Sources

- https://jarscanner.github.io/silentnet.html
- https://intelligence.any.run/reports/2026-06-11-threat-brief-mltbackdoor-silentnet-afp
- https://malwation.com/blog/inside-silentnet-analysis-of-a-java-based-infostealer-with-blockchain-based-c2
- https://razecrs.com/writeups/silentnet
- https://frameprivacy.com/blog/silentnet-minecraft-stealer-blockchain-c2-2026
- https://www.spectrum.security/threats/archive
- https://github.com/destiny-creates/silentnet (referenced, not copied)

> Archived starter notes from the initial commit; later commits replace this file with the full write-up.
