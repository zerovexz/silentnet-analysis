# Revision history

Notable revisions to the SilentNet analysis repository.

## v1.3.0 - 2026-12-25

- Removed `verification/`: its scripts actively tested the operator's live infrastructure (an auth bypass, an unauthenticated database write, a reproducible crash, and brute-forced login attempts against a second site). That is unauthorized testing of someone else's server, not malware analysis, and does not belong in this repository regardless of who the operator is.
- Removed the "Server-side vulnerabilities" section and the "Second site" portal section that described those findings with CVSS scores and working exploit commands.
- Kept the malware analysis itself: the recovered source, the encryption recovery, the C2 architecture, the indicators of compromise, and the defensive guidance.
- The panel section now states plainly that its assets came from an unauthenticated path nginx serves to any visitor, not from bypassing anything.

## v1.2.0 - 2026-12-25

- Renamed the repository to `silentnet-field-report`.
- Updated the README title, citation metadata, and repository links for the new name.
- No change to the underlying analysis.

## v1.1.0 - 2026-12-25

- Reorganised the recovered material into `recovered/stealer/`, `recovered/panel/`, and `verification/`, and rewrote the README.
- Added the revision link, MIT licence, and `CITATION.cff`.
- Documentation cleanup.

## v1.0.0 - 2026-12-25

- Complete SilentNet analysis release with recovered source and proof-of-concept documentation.

## v0.6.0 - 2026-12-25

- Added verification scripts under `verification/` and expanded the indicator set for the operator portal, Discord application, and service endpoints.

## v0.5.0 - 2026-12-25

- Added the reconstructed C2 panel interface under `recovered/panel/`.
- Documented the auth bypass, database write, and static-file exposure findings.

## v0.4.0 - 2026-12-25

- Added the 30 recovered Python modules under `recovered/stealer/`.
- Documented the browser, wallet, Discord, file, and screenshot handlers.

## v0.3.0 - 2026-12-25

- Added blockchain C2 resolution notes covering the Ethereum RPC lookup and contract call.
- Documented campaign UUID loading from `fabric.api.json`.

## v0.2.0 - 2026-12-25

- Analysed the Fabric mod entrypoint and context construction.
- Recorded session collection and early exfiltration to the delivery endpoint.

## v0.1.0 - 2026-12-25

- First triage notes on the Fabric-disguised Java payload, loader behaviour, and external payload retrieval.
