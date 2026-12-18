# SilentNet — Starter Notes

> IOCs below are drawn from public reporting. Sample hashes should be filled in from
> your own collection (the rows are left as placeholders so you can add real values
> rather than invented ones).

## Behavioral / structural indicators

| Type | Value | Notes |
|---|---|---|
| C2 resolution | `eth_call`, selector `0xce6d41de` | Polygon contract returns current C2 domain (EtherHiding) |
| Chain | Polygon mainnet | Contract-held C2 pointer, no registrar/DNS to seize |
| Dead drops | Telegram, Steam endpoints | Secondary infrastructure resolvers |
| Persistence | Windows Registry Run key | Module reported as `app_util_registry.py` |
| Process chain | Fabric mod JAR → separate Java process → Python payload | Java→Python hand-off is the key anomaly |
| Disguise | Minecraft Fabric mod / "hack client" (e.g. "Library") | Lowered suspicion delivery |
| Anti-analysis | VM / environment checks | Before payload proceeds |

## Sample indicators (fill from your collection)

| Type | Value | Source |
|---|---|---|
| SHA256 | _<add from local sample>_ | local |
| SHA256 | _<add from local sample>_ | local |
| JAR name | _<observed mod name>_ | local |

## Detection ideas

- **Host:** alert when a process named like a Minecraft/Fabric mod spawns `python`/`pythonw`.
- **Host:** monitor Run-key writes by JVM-hosted processes.
- **Network:** flag `eth_call` traffic to known Polygon RPC endpoints from non-browser processes.
- **Network:** flag Telegram/Steam API lookups used as C2 dead drops by mod processes.
- **YARA:** see `rules/silentnet_starter.yar` (starter rule, tune before production).

> Archived starter notes from the initial commit; later commits replace this file with the full write-up.
