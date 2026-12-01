# Platform foundations — SanctuaryOS, VOS and local agents

**Source archive posted 2026-11-10.** These files are deliberately housed as **platform foundations**, separate from playable Unreal game builds and the GitHub Node mailroom.

- [**VOS — Virtual Operational Space**](vos/README.md): frozen CFX-M001 contract, synthetic observation services and provisional recovery study. These are historical VOS service/observation studies; in the current Architect-defined terminology, VOS is the intended separate spatial machine-administration tool inside SanctuaryOS, the whole experimental Arch OS. Sanctuary is the Unreal game.
- [**Four-agent harness — v0.4.2 public candidate ZIP and historical v0.3 source**](agent-harness/README.md): a downloadable Linux Podman stack, four Ollama workers, RabbitMQ, Open WebUI, SQLite board/receipts and three allowlisted model tools. Integration with live VOS/game services remains planned.
- [**Publication and validation record**](REVIEW_AND_TEST_STATUS_2026-11-10.md): source provenance, exclusions and observed test results.

- [**CachyOS dependency preflight**](cachyos-dependencies/README.md): standard-library, read-only host inventory for the public Portal, the local Portal, and a future media-services foundation. No automatic installs, service startup, or migration.

- [**Bazzite Media Mirror installer candidate**](bazzite-service-bundle/README.md): an opt-in, rootless Quadlet installer available through the **local** Portal, with Jellyfin/Kavita/Navidrome port mapping, native desktop approval, stop-first state backup instructions, and optional manual Tailscale Serve routing. Immich and SearXNG are not in this first candidate; no migration or live-host test has occurred.

## Current direction — December 1, 2026

The separate SanctuaryOS development track records a bootable Arch VM, authenticated system protection and native host VR sample validation. Conflux Hermes is now the selected interactive local Node environment, with five separate profiles, historical retrieval and a customizable terminal Atelier. The earlier public four-agent harness remains available as a historical candidate for worker orchestration; it has not been deleted or replaced feature-for-feature. See the [current progress record](../../docs/PROGRESS_2026-12-01.md) for evidence, private-source boundaries and outstanding integration work.

**Publishing source is not deploying a service.** No machine credentials, live model containers, automatic watchers, host modifications, game integration or blanket tool permissions were added. Never infer actual OS authorization from fictional roles or model claims. The Architect retains acceptance and deployment authority.

The v0.3 archive remains a development reference. The downloadable v0.4.2 candidate includes installation scripts but **is not yet a reviewed secure production installer**. Its license, dependency supply chain and target-host behavior require review before broad redistribution.
