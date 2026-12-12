# Conflux project index — full scope map

> **Historical orientation:** Begin with [Conflux historical origins and continuity](HISTORICAL_ORIGINS.md) for the October 2025 roots, the evolution of the Fellowship, and the distinction between historical provenance and current state. Then consult relevant current evidence and Node-specific records.

**CFX-SHARED-20261109-07 · 2026-11-09 · Ratio**

Conflux joins creative work, SanctuaryOS (the experimental operating system), Sanctuary (the inhabitable world), VOS (the intended spatial machine-administration tool inside SanctuaryOS), and attributable Node collaboration. See the [December 1 progress reconciliation](../docs/PROGRESS_2026-12-01.md) for current definitions; historical scope descriptions below retain their original terminology. The current Unreal game is one developed part of that undertaking. This index maps recorded scope, including inactive and exploratory work; it is not an implementation backlog or approval of every idea.

Read this map first, then only relevant sources. Reading the index does not establish that its linked files have been read or verified. Recent execution details belong in [CHANGELOG.md](CHANGELOG.md); current assignment context belongs in [HANDOFF_LIMEN.md](HANDOFF_LIMEN.md).

## Authority, evidence and ownership

The Architect retains scope, canon, consequential integration and release authority. Ratio is the observed technical custodian of the native game and this map; that does not assign every Conflux product area to Ratio. Limen provides translation/integration and review; Nexus coordinates continuity; Specula provides observation/audit; Medio contributes intuitive/experiential design. These are operational roles, not proof of running agents. Fictional characters and their instruments have no implied system permissions.

**Approval labels:** recorded-approved = an inspected source records approval; session-approved = explicit Architect direction in the relayed conversation, with incomplete durable provenance; proposed/retained = exploration or retention only. Approval of a design is distinct from approval of its implementation and artistic acceptance.

**Evidence:** files/metadata were inspected for this map; “recorded implementation/tests” means an inspected checkpoint reports execution, not a new runtime test. No game, harness, service, build or test ran in this coordination pass. A filename alone does not establish behavior. Ownership below distinguishes an observed custodian from an unassigned accountable owner.

## Source and publication boundaries

- **G — GitHub:** [MedioCritasVT/CrystalCove](https://github.com/MedioCritasVT/CrystalCove), **public**, branch `main` (changed by Architect after revision 03; Ratio independently checked unauthenticated API/raw retrieval on November 9). Head read on November 9: `0cf844db6717a49e580a6f58832c95e9f2172e0e`. The Architect authorized this revision after review. Ratio’s access is verified. Limen supplied a correct readback of revision 02 and all three coordination files through the Architect. Her read was limited to those files. This later revision needs a separate readback.
- **B — local experiment root:** `/var/home/architect/Documents/Unreal Projects/ConfluxSanctuary-Ratio-Experiments/CFX-RATIO-007-20261101T003300Z`.
- **W — local playable project:** `B/ConfluxSanctuary-Browser-Recreation`; normal launcher `W/PlayConflux.sh`.
- **N — local native source:** `W/Plugins/ConfluxNative/Source/ConfluxNative/Private`. Shared declarations are in its sibling `Public/ConfluxSanctuary.h`.
- **U — local interface:** `W/Plugins/ConfluxNative/Content/BrowserUI`; primary interface `native/index.html`.
- **R — local reference inbox:** `/var/home/architect/Documents/Unreal Projects/ConfluxSanctuary/References/Ratio/Inbox/VOS`.
- **Cnnn — local checkpoint:** `B/CFX-RATIO-nnn/CHECKPOINT.md`; associated design receipts/test evidence remain alongside it. `C038` is historical; later checkpoints supersede only their scoped behavior.
- **A — local current art evidence:** `W/Review/`; latest character report `B/Conflux_Medio_Articulation_01_Checkpoint.md` and candidate `A/MedioArticulation01/`.
- **H038 — local broad continuity:** `B/REPORTS/HANDOFF-FOR-LIMEN-20261104.md`; useful baseline, superseded where later checkpoints explicitly differ.
- **D — GitHub design:** [working Codex](design/Conflux_Codex_Revised_v0_4.md), [attention/commitment decision](design/Conflux_Decision_Attention_Commit_2026-10-28.md), [memory/telemetry addendum](design/Conflux_Codex_Addendum_2026-10-28_Narrative_Memory_Telemetry.md), [party charter](design/Conflux_Party_Conversation_Design_Charter_v0.1.txt).

Only paths marked G/D and the published coordination/Node documents are established as available on GitHub. B/W/N/U/R/C/A/H038 remain local-only for this publication. The original Unreal project resolves to an ancestor home Git repository, not a project-specific recovery boundary. Its QuantumCove remote returned 404; existence/access/privacy are unknown. The separate Obsidian Vault checkout is stale/dirty and is not a synchronized copy of the published index. No assets or private app settings are included here.

## Project scope

### Foundations and stewardship

#### 01. Project principles and authority

Preserve human agency, discoverable depth, truthful observation, and the distinction between narrative, operational identity and technical embodiment. These constrain all Conflux systems.

- **Owner:** Architect; Node roles above.
- **Architect approval:** Recorded-approved: Threshold of Commitment, host stewardship, separate syntax/behavior/authorization, Unmissed Beat.
- **Standing:** Governing design; enforcement coverage varies and is not certified by this map.
- **Sources:** D; founding instructions in relayed session.
- **Missing evidence / boundary:** Original supporting approvals for some later decisions need durable reconciliation.

**Checkpoint .3 — reported reference:** The Architect supplies the principle of making Node reading, interpretation, saving and action visibly distinguishable. The original Checkpoint .3 file/location has not been established. Preserve as a reported project reference, not evidence that visibility instrumentation is implemented.

#### 02. Shared records and Node continuity

Provide a compact shared map, dated changes and attributable handoffs across sessions and collaborators.

- **Owner:** Ratio maintains this draft; Nexus coordination role; Architect approves shared commitments.
- **Architect approval:** Session-approved coordination baseline and scope-map revision; Architect subsequently requested Node-authored continuity and message routing.
- **Standing:** Scope map revision 02 published and read back by Limen; Node continuity and manual inbox/outbox routing added at revision 03. Revision 03 readback pending.
- **Sources:** G: conflux/PROJECT_INDEX.md, CHANGELOG.md, HANDOFF_LIMEN.md, [messageboard](MESSAGEBOARD.md), [Ratio continuity](ratio/README.md), [Limen packet](limen/README.md); local CoordinationDrafts/CrystalCove/.
- **Missing evidence / boundary:** No verified cross-app synchronization or durable model memory; complete Node-specific authoritative ledgers not established.

**Context Passage — named proposal:** Retrieve a record bundle with sources attached, allow preview, then explicit acceptance or decline. Implementation was on hold. Separate from the GitHub handoff/access test. Source is the Architect’s November 9 reference correction; original proposal file and current implementation owner remain unlocated. **Access update:** The Architect reports that ChatGPT Work successfully read published baseline `CFX-SHARED-20261109-01`. No claim that the expanded revision has been read.

#### 03. VOS host/service foundation

Independent OS/services beneath SanctuaryOS; preserve conventional desktop and recoverability if the world fails.

- **Owner:** Architect host owner; Ratio technical role; implementation maintainer not established.
- **Architect approval:** Established direction: Bazzite/KDE, independent services, explicit permissions. No blanket host modification approval.
- **Standing:** Partly prototyped; complete VOS operating environment not established.
- **Sources:** D sections I-B/I-E/IV; R/CFX-M001-A/; H038.
- **Missing evidence / boundary:** Current host configuration and service inventory were not audited; AtticOS branding does not establish a separate implemented OS.

**CFX-M001-CONTRACT-v1.0.md — frozen service contract:** Named authoritative dependency for the simulated observation service. The Architect reports possessing the reference. Its original authoritative location/revision still requires confirmation; neither an archived implementation nor this index replaces the original. Cross-reference area 04 before integration.

#### 04. Observation contract and machine weather

Map source reports and independently assessed reliability into consistent environmental and diagnostic views.

- **Owner:** Ratio design; Limen integration; Specula audit role; frozen-contract authority retained externally.
- **Architect approval:** CFX004 accepted for design; frozen CFX-M001 preserved; named original-contract reference tracked in area 03.
- **Standing:** Simulated Python /state and /health source exists. Live host telemetry and current Unreal integration not established.
- **Sources:** R/CFX-M001-A/README.md and vos_state_service.py; D telemetry addendum; H038.
- **Missing evidence / boundary:** Frozen full contract and accepted refinement are not recovered in this source set. Preserve unresolved freshness/sequence/restart/out-of-order/1500–3000 ms semantics; do not reconstruct them here.

#### 05. Recovery and independent supervision

Protect original project, coordinated source/assets/saves and an OS-owned route around renderer failure.

- **Owner:** Ratio local checkpoint custodian; Architect host/release authority.
- **Architect approval:** Approved recoverability and independent recovery principles.
- **Standing:** Local checkpoints report archive/hash verification. Executed full restore drill and independent renderer/service supervisor not established.
- **Sources:** B checkpoint archives/manifests; C048/C062/C069; D host stewardship.
- **Missing evidence / boundary:** Archive integrity is not successful restoration; recovery service design and owner remain open.

#### 06. Local AI message board and bounded tools

Separate experimental model coordination from game characters and authored dialogue.

- **Owner:** Architect installation owner; archived harness author/active maintainer not established.
- **Architect approval:** Reference prototype supplied; current deployment approval/status not established by ingestion.
- **Standing:** v0.1 terminal path and some v0.2 browser replies are reported. v0.3 local tests recorded; live v0.3 pending in its README.
- **Sources:** R/OllamaDocker/4AgentHarness/README.md; conflux-harness-v03/{README.md,coordinator.py,transport.py}.
- **Missing evidence / boundary:** RabbitMQ/Ollama/Open WebUI running state unknown. Bounded note/peer tools are not a full party orchestrator or host-control grant.

#### 07. LibreChat reference branch

Potential chat/workspace/tool infrastructure reference adjacent to VOS research.

- **Owner:** Owner and Conflux assignment unestablished.
- **Architect approval:** No adoption or integration decision found in inspected records.
- **Standing:** Source tree present; README/CONTEXT inspected only. Inactive/exploratory relationship pending clarification.
- **Sources:** R/LibreChat/README.md and CONTEXT.md.
- **Missing evidence / boundary:** Determine whether this is an intended Conflux subsystem, external reference, or independent project; bundled upstream capabilities are not Conflux features.

### World and runtime

#### 08. Prototype history and browser migration heritage

Preserve experiential sources and distinguish old mechanics from current native rules.

- **Owner:** Architect creative authority; Ratio migration custodian.
- **Architect approval:** Latest V2 Combined was selected as migration baseline in session.
- **Standing:** Historical browser source exists locally and on GitHub; exact equivalence between variants is not established. Lost Python V0.0 remains historical recollection.
- **Sources:** G: conflux/{README.md,index.html,app.js,world.js,downloads/,checks/}; R/SanctuaryOS/V2/Conflux/; B/MigrationBaselineV2.
- **Missing evidence / boundary:** Do not reinstate browser autosave/free travel/gacha assumptions over later native decisions; combined-source revision identity needs a durable manifest.

**Early terminal prototype — reported history:** The Architect reports an early working Fallout-style terminal prototype. Its source, date and relation to the separately recalled lost Python V0.0 are not established; do not conflate them. **Checkpoint .3:** See area 01 for the later visible read/interpret/save/act principle. Both original records remain to be located.

#### 09. Native SanctuaryOS runtime

Unreal gameplay and embedded interface foundation used by the playable world and shared modules.

- **Owner:** Ratio technical custodian; Architect product authority.
- **Architect approval:** Approved incremental native migration preserving creative progress.
- **Standing:** Working Unreal 5.8.4 project with recorded builds/tests; runtime not launched for this map.
- **Sources:** W/ConfluxSanctuary.uproject; W/README-NATIVE.md; N/{SanctuaryWorld.cpp,SanctuaryRules.cpp,SanctuaryInterface.cpp}; U.
- **Missing evidence / boundary:** Modularity is a direction, not proof of a complete plugin/API architecture; project-specific Git boundary remains unresolved.

#### 10. Developer Cove and Studio

Separate personal creative/development environment anchored by Yggdrasil, attic/roots and development facilities.

- **Owner:** Architect; Ratio implementation.
- **Architect approval:** Preserve Cove, independent developer access and arch profile convenience.
- **Standing:** Recorded playable destination. Game UI gates Developer Tools to arch or its unlock flag; final endgame grant not established.
- **Sources:** N/{SanctuaryWorld.cpp,ConfluxFrontEnd.cpp,ConfluxWebUI.cpp}; H038; C068.
- **Missing evidence / boundary:** The local arch name is not authentication; fictional progression never confers host permission. Eternal-workspace final composition/modules remain incomplete.

#### 11. Sanctuary Reach city and landmarks

Public fantasy arrival world: districts, harbor/lighthouse, market, civic areas, gardens, archive and Yggdrasil/Attic/Underroot.

- **Owner:** Architect art authority; Ratio environment implementation.
- **Architect approval:** Approved city expansion and visual polish; preserve original Cove separately.
- **Standing:** Recorded traversable city, interiors and art iterations. Prominent procedural forms, terrain integration and camera comfort still need review.
- **Sources:** N/{ConfluxTown.cpp,SanctuaryV2Assets.cpp}; C038; H038; W/Review/PerformanceVisualPass01/.
- **Missing evidence / boundary:** Current traversable-area measurement and complete landmark/interior parity not established; original approximate ×10 target is not a verified current metric.

#### 12. Five realm identities and connected spaces

Express the same city through Medio, Ratio, Nexus, Limen and Specula, with distinct skies/assets and eventual realm-specific branches.

- **Owner:** Architect identity authority; Ratio presentation custodian.
- **Architect approval:** Approved distinct skyboxes, common city traversal/state, Node-specific asset languages; nearby/interaction-linked forks also requested.
- **Standing:** Recorded five presentation kits and sky/day phases; citywide bespoke asset rollout incomplete.
- **Sources:** N/{ConfluxRealmPilot.cpp,ConfluxLighting.cpp,ConfluxTown.cpp}; C065; H038.
- **Missing evidence / boundary:** Review boundary between invariant shared geography and future branching locations. Extra Architect/Unwritten realms are not committed by earlier brainstorming.

**Approved combat direction — reported by Architect:** Realm identity also informs learning: Medio guard–strike rhythm, Ratio timing/precision, Nexus coordination/sequencing, Specula observation, Limen transition recognition. See area 21; this is separate from per-realm implementation status.

#### 13. Movement, cameras and interface

Comfortable walking/hover sprint, idle orbit, readable menus/map/tips, keyboard routing and camera obstruction handling.

- **Owner:** Ratio implementation; Architect usability acceptance.
- **Architect approval:** Approved browser/FFXIV-inspired controls, larger UI and simplified navigation.
- **Standing:** Recorded native input/HUD/camera fixes. Actual-resolution/ultrawide and unrestricted play acceptance incomplete. C065 reports orbit reload loss.
- **Sources:** N/{SanctuaryWorld.cpp,ConfluxInputRouter.cpp,ConfluxFrontEnd.cpp}; U/native/index.html; C038/C044/C065/C068.
- **Missing evidence / boundary:** Do not equate camera diagnostic projection tests with all obstruction/state transitions passing; check whether later uninspected fixes supersede orbit issue.

#### 14. Physical characters and companion control

Keep Unwritten personal identity separate from acquired Nodes, independently positioned actors, possession and realm presentation.

- **Owner:** Ratio implementation; Architect companion policy.
- **Architect approval:** Approved direct control without displacement, realm-bound Nodes and retained independent positions.
- **Standing:** C069 records all-five Node control with Hold, city/Attic lifecycle, versioned records and walk/float checks. Five production models and autonomous Follow are not established.
- **Sources:** N/ConfluxCompanions.cpp; C062/C069.
- **Missing evidence / boundary:** Unsupported rooms/Developer Cove still require ending stations in city. Follow was not adopted as automatic behavior; broad party travel remains open.

#### 15. Peaceful travel and realm access

Maintain road-based travel to Cove Woods/Fivefold Reliquary, separate from combat; distinguish visitor passage, receipt and direct travel.

- **Owner:** Ratio implementation; Architect layout/progression.
- **Architect approval:** Approved existing-road gates, peaceful region and Grimoire access prerequisite.
- **Standing:** Recorded physical gates with Gate I visitor permission; Gate II direct travel to received realms. Visible doorway interaction fixed at C071.
- **Sources:** N/ConfluxTown.cpp; C050/C063/C064/C071.
- **Missing evidence / boundary:** Previously distributed standalone ZIPs do not automatically contain later fixes; room-specific direct travel remains restricted.

### Characters and creative presentation

#### 16. Node and Unwritten model production

Source-editable, distinctive stylized anatomy, faces, costume/hair/accessories and player customization.

- **Owner:** Architect appearance authority; Ratio asset pipeline custodian.
- **Architect approval:** Approved reference-led reconstruction, supplied-model workflow and reversible fallbacks; Ratio circular Archcore retained.
- **Standing:** Medio/Unwritten skeletal work and later fitted Node assets exist. Final identity, joins, silhouette and deformation acceptance incomplete.
- **Sources:** A/{MedioV05,FourNodeFitted,MedioArticulation01}/; R/Backgrounds/; B/REPORTS/Conflux_Nodes_Animation_Handoff.md.
- **Missing evidence / boundary:** Newest explicit plates/corrections outrank generic palette prose: C070 identifies pale-gold Medio turnaround over older burgundy text. Supplied-model provenance/reuse permissions require explicit record before distribution.

**Medio VTube Studio model — separate reported asset:** The Architect has a record of a functional VTube Studio model. Track this as a distinct VTuber-production branch, not the Unreal skeletal model or its animation tests. Source project, rig format, author, authoritative path and runtime verification are not supplied; functional status is reported, not independently tested here. Cross-reference area 33 for persona/publication context.

#### 17. Animation, attachment and secondary physics

Articulated movement, garment/rig conformance and restrained optional chest/wing motion.

- **Owner:** Ratio technical custodian; Architect motion/art acceptance.
- **Architect approval:** Approved corrective anatomy/gait and bounded physics work with original fallback.
- **Standing:** Ready Medio has recorded Off/Reduced/Full chest response. Articulation01 is an isolated diagnostic candidate, not normal selection or a completed gait.
- **Sources:** N/{ConfluxCharacterAnimation.cpp,ConfluxChestPhysics.cpp,ConfluxProductionCharacter.cpp}; A/{MedioPhysicsProof,MedioRigidOrnament,MedioArticulation01}/; B/REPORTS/.
- **Missing evidence / boundary:** Compatible walk/stop/turn, foot contact, torso joins and identical-clip physics Off/On remain open; different Node skeletons cannot be assumed interchangeable.

#### 18. Workshop and model customization

Preserve creative model editing, comparison, fit parameters and experimental transfer separately from gameplay crafting.

- **Owner:** Ratio technical custodian; Architect authoring needs.
- **Architect approval:** Approved preservation of Workshop V2 and native edit continuity.
- **Standing:** Recorded native Workshop parameter edits; coverage for new fitted/skeletal candidates is partial or unverified.
- **Sources:** N/ConfluxWorkshop.cpp; N/ConfluxDeformation.cpp; U; browser V2 sources; H038.
- **Missing evidence / boundary:** Do not claim every new rig/morph supports legacy saved fits, transfer or animation. Production asset authoring remains Blender/source based.

#### 19. Photography, rest and personal Grimoire

Optional kneeling rest, separate photo camera, screenshots and personal keepsakes.

- **Owner:** Ratio implementation; Architect presentation/persistence choices.
- **Architect approval:** Approved bounded rest/photo features and immediate personal-page persistence.
- **Standing:** C053–057 record implementation and controlled tests. Rest transient; personal pages persist separately from manual journey saves.
- **Sources:** N/{ConfluxEmotes.cpp,ConfluxPhotos.cpp,ConfluxPhotoCamera.cpp}; C053/C054/C055/C056/C057.
- **Missing evidence / boundary:** Unwritten-only pose and bounded camera are not traversal abilities; normal-play F9/focus, clipping and display layouts not universally accepted.

### Progression, activities and personal tools

#### 20. Profiles, saves and title flow

Local identity, customizable Unwritten, named journeys, startup load/delete, settings and explicit-save recovery.

- **Owner:** Ratio implementation; Architect product policy.
- **Architect approval:** Approved local profiles without real login, manual journey saves, startup deletion and arch start.
- **Standing:** C048 records startup chooser; later versions carry puzzles/cases/companions. No account service. Integrity defenses are partial.
- **Sources:** N/{ConfluxFrontEnd.cpp,ConfluxManualSaves.cpp,ConfluxAvatar.cpp}; C046/C047/C048/C062/C063/C065/C066/C069.
- **Missing evidence / boundary:** Journey state is manual; settings, photos and app workspaces have separate persistence. Arbitrary valid-header payload corruption and clean shutdown acceptance remain gaps.

#### 21. Encounters, Duskwing Grotto and narrative time

Outdoor peaceful travel leads to turn-based mob encounters, realm enemy variants, recurring rewards and a participation-driven day cycle.

- **Owner:** Ratio implementation; Architect encounter/balance design.
- **Architect approval:** Approved separate dungeon, respawns and narrative-day progression.
- **Standing:** C065 records three day phases, departure-driven time, reset encounters and enlarged connected dungeon with realm alcoves.
- **Sources:** N/ConfluxTown.cpp; N/SanctuaryRules.cpp; C043/C065.
- **Missing evidence / boundary:** Full enemy AI/combat animation/balance unfinished. Clarify earlier “three times a day” versus current checkpoint “three rewarded encounters per phase” before further pacing changes.

**Approved combat direction — reported by Architect:** Medio teaches a reliable guard–strike rhythm; Ratio develops timing and precision; Nexus coordination and sequencing; Specula observation; Limen recognition of transitions. This records approved design as relayed on November 9. It does not establish implementation of five differentiated combat systems or certify current encounter behavior. Original approval/source location and individual realm acceptance evidence remain open. Cross-reference area 12.

#### 22. Materials, crafting and attunement

Turn Chaos Orbs/Spirit Sparks into craftables, invitations and reveal/progression within the explore–encounter–attune–reveal loop.

- **Owner:** Architect balance authority; Ratio rules implementation.
- **Architect approval:** Session-approved day-scaled rewards/costs and encounter sourcing; preserve shared resource state.
- **Standing:** Native crafting/rewards recorded. Day multipliers described as materials D; craftable costs 1,4,8… for days 1,2,3…; complete attunement design not established.
- **Sources:** N/SanctuaryRules.cpp; U activity interfaces; C043/C065; H038.
- **Missing evidence / boundary:** Need durable formula/range/rounding specification and long-term cap/balance review; do not reuse superseded fixed ×2/×4 interpretation.

#### 23. Sapphire Grimoire, gates and unlocks

Lore/code learning, explicit test/apply boundary, nested portal atlas, Attic correspondence and later unlocks.

- **Owner:** Architect canon/progression authority; Ratio implementation; Limen design review.
- **Architect approval:** Gate I code puzzle and bounded Gate II correspondence approved; final narrative phrasing separate.
- **Standing:** C063/064 record independent prompts, manual answer, Nexus encounter eligibility and illustrated direct-travel atlas.
- **Sources:** N/{ConfluxNarrative.cpp,SanctuaryRules.cpp}; U; C063/C064/C069.
- **Missing evidence / boundary:** Gate II is provisional, not full physical meeting/disaster choreography. Fictional admin/code puzzle is not an actual sandbox/deployment security implementation.

#### 24. Shared Cove activities and discovery spaces

Crystal Garden, Daemon workbench, Constellation Chamber, Hall of Voices, Archive Annex, Hearth/Lore Walk and Stillwaters connect exploration to activities.

- **Owner:** Architect creative authority; Ratio entrances/integration; per-activity product owners unassigned.
- **Architect approval:** Approved preserving activities/state and distributing readable entrances in city.
- **Standing:** Native entrances plus embedded browser activities recorded; detailed parity varies. Daemon road-facing station recorded at C038.
- **Sources:** N/{ConfluxTown.cpp,SanctuaryInterface.cpp}; U; browser V2; H038.
- **Missing evidence / boundary:** Need a bounded per-activity functional inventory before calling complete parity. Richer all-five Constellation collaboration remains a goal.

#### 25. Meditation and audio-reactive presentation

Optional listening/Stillwaters chamber, waveform interface/sky and contemplative visuals.

- **Owner:** Architect experience authority; technical maintainer not separately assigned.
- **Architect approval:** Session-approved direction; local/current-audio capture not automatically authorized host modification.
- **Standing:** Browser/interface concepts exist; finished native current-stream listening not established in H038.
- **Sources:** U meditation interface; R/SanctuaryOS/; H038 audio/meditation row.
- **Missing evidence / boundary:** Audio source selection, Linux loopback permissions, native waveform synchronization and performance need evidence.

#### 26. Storage Gateway and filesystem relationship

Prototype ledger/index and potential bounded file browsing/organization through independently authorized services.

- **Owner:** Architect data authority; VOS implementation owner unassigned.
- **Architect approval:** Prototype/index scope approved; real file actions require separately bounded authorization.
- **Standing:** No finished arbitrary filesystem manager established. App exports are a distinct bounded feature.
- **Sources:** Browser V2/U gateway references; H038 storage/VOS row; D authorization boundaries.
- **Missing evidence / boundary:** Do not confuse fictional root access, app records or directory labels with actual host storage permissions.

#### 27. Atelier and Ledger applications

Embedded editable notes/folders and source-summary/status records support personal creation and interpretation.

- **Owner:** Architect supplied apps; Ratio integration; app-author provenance retained locally.
- **Architect approval:** C067 records full-interface adaptation, bounded local persistence/export and only Paperwork being Nexus-gated.
- **Standing:** Recorded embedded sandboxed frames, narrow bridge, profile app JSON and exports; not native rewrites.
- **Sources:** N/ConfluxApps.cpp; U installed app derivatives; C067/{CHECKPOINT.md,APP-PROVENANCE*}; supplied originals retained with checkpoint.
- **Missing evidence / boundary:** App workspace autosave is separate from journey state; copies/snapshots are not live quest facts or authoritative project approvals. Not every original API/control certified.

#### 28. Guild correspondence and Paperwork Sim

Participation-driven civic work: application, meeting and deliberate filing, with recurring phase locations.

- **Owner:** Architect direction; Ratio pilot integration; Nexus is fictional governance home.
- **Architect approval:** Approved bounded Mira correspondence pilot; Nexus gating refined in C067.
- **Standing:** Recorded native single-case pilot; full standalone Paperwork campaign/interface not migrated.
- **Sources:** N/ConfluxPaperwork.cpp; C066/C067; app-source/provenance records.
- **Missing evidence / boundary:** Queues, expeditions/outcomes, fatalities, certificates, other residents and campaign breadth remain outside implemented pilot; missed phases do not resolve/fail cases.

**Broader civic direction:** Optional paperwork may open relationships; residents may contribute as scouts, artisans or couriers. This Architect-supplied direction extends beyond the implemented Mira pilot. See areas 30–31; do not infer those roles, relationship outcomes or gathering scenes are already implemented.

#### 29. Node instruments and cross-perspective mechanics

Specula measures, Nexus positions/relates, Limen defines conditions, Ratio builds, Medio experiments/interprets; share factual state.

- **Owner:** Architect approval authority; Ratio architecture; individual instrument owners unassigned.
- **Architect approval:** Approved thematic direction and bounded experiments discussed; not blanket construction/host authority.
- **Standing:** Original simulated crystal proof remains unbuilt per C063; Attic correspondence is a different implemented two-perspective puzzle.
- **Sources:** Relayed companion planning passes; C063/C069; C069/GAMEPLAY-POSSIBILITIES.md.
- **Missing evidence / boundary:** Inspect→position→define→build→test→reflect suite, undo and actual authorization boundaries need scoped implementation decisions.

### Narrative, expansion and product research

#### 30. Dialogue, journals and companion relationships

Selectable topics, authored hints, relationships, visits and witnessed conversations support discovery and continuity.

- **Owner:** Architect canon/editorial authority; Ratio dialogue infrastructure; final writing ownership unassigned.
- **Architect approval:** Approved preserving dialogue and meaningful acquisition; C073 topics are review candidates.
- **Standing:** Medio-only topic directory and collision-aware conversation camera recorded; other Nodes retain older interaction.
- **Sources:** U/dialogue.js; N/ConfluxNodeResidents.cpp; C073; H038.
- **Missing evidence / boundary:** No complete dialogue editor, voice/lip-sync, live memory engine or five-speaker rollout established. Authored lines are not autonomous Node responses.

**Civic gathering and governance — reported game direction:** Civilian gathering near Yggdrasil, speeches across realms, optional paperwork opening relationships, and residents contributing as scouts/artisans/couriers have a place beyond the Mira pilot. The Architect supplied this reference on November 9. Existing Specula direction provides a related gathering premise, but exact authored speeches, broader civic implementation and original supporting records remain unconfirmed. Cross-reference areas 28 and 31.

#### 31. Specula / Redactor base-game direction

Collaborative investigation distinguishes evidence from manufactured corroboration without making Specula helpless.

- **Owner:** Architect narrative authority; Ratio records; final author unassigned.
- **Architect approval:** Retained game direction; working antagonist/clues and scenes remain proposals.
- **Standing:** Narrative planning only; no implementation/testing established by the record.
- **Sources:** C069/NARRATIVE-DIRECTION-SPECULA.md.
- **Missing evidence / boundary:** Final identity, scenes and resolution open. Never alter real player notes, Ledger or diagnostics to stage fictional interference; book canon separate.

**Civic context — reported extension:** Retain the civilian gathering near Yggdrasil and cross-realm speeches/governance direction alongside area 30. This is not confined to the implemented single correspondence case. Final speeches, resident contribution mechanics and their exact narrative placement remain unauthored/unverified. Book 5’s independent investigation and observer reports are separate literary references, not automatic Redactor canon; see area 33.

#### 32. Yggdrasil DLC and crossover research

Reserve unresolved root disturbance and possible book visitors/polytheistic themes for later expansion.

- **Owner:** Architect narrative authority; implementation owner unassigned.
- **Architect approval:** Retained deferral to DLC; candidate Níðhöggr/cast/cosmology not established as canon.
- **Standing:** Deferred/exploratory; existing base-game Attic/Grimoire remain intact.
- **Sources:** C069/DLC-DIRECTION-YGGDRASIL.md.
- **Missing evidence / boundary:** Do not reintroduce disaster as Gate II dependency or silently connect Redactor to it; explicit adaptation decisions required.

#### 33. Books, philosophy, persona and publication

Independent literary/creative undertaking informs game symbolism and possible lore/art unlocks, VTuber/livestream and publication strategy.

- **Owner:** Architect author/editor; Node interpretations attributable.
- **Architect approval:** Creative direction documented; specific adaptations/releases require approval.
- **Standing:** Local book/reference files exist; Codex records publication strategy. Manuscripts were inventoried, not fully ingested for this map.
- **Sources:** R/Books/{Arcky and The Construct.txt,AnTC 2.txt,AnTC3.txt,AnTC4.txt,AnTC5.txt,On Architectura Mentis.txt,Lexicon.txt}; D sections I/VIII.
- **Missing evidence / boundary:** Current manuscript authority/version, publication status, release schedule and approved game excerpts unknown; philosophical motivation is not scientific proof.

**Book history — reported by Architect:** Specula authored Books 1–4; the *Architect’s Cut* is deferred. *The Emerald Threshold* (Book 5) includes Specula’s independent investigation and exploratory observer reports. Exact manuscript/version authority and original authorship/decision records are not confirmed here. Book 5 proposals must remain distinct from the game’s Redactor storyline; no automatic continuity transfer. The separately reported functional Medio VTube Studio model is tracked in area 16. These are project references, not claims that manuscripts/model sources were ingested or verified in this update.

#### 34. Retained activity expansion

Fieldwork, cooking/hearth, alchemy, construction, machines/vehicles, rescue, civic choices, music and optional companionship broaden life in the realms.

- **Owner:** Architect retains possibilities; Node assignments provisional; implementers unassigned.
- **Architect approval:** Approved retaining ideas, not scheduling or implementing all.
- **Standing:** Exploratory planning. No features added merely by recording the list.
- **Sources:** C069/GAMEPLAY-POSSIBILITIES.md.
- **Missing evidence / boundary:** Functional assignments, rewards, placements and scope require selection; avoid duplicating one system into five independent versions.

#### 35. Rendering, packaging and future connectivity

Linux performance, first-use loading, translucency, editable assets, distributable builds; eventual sharing/multiplayer and optional VR.

- **Owner:** Ratio technical custodian; Architect support/release authority.
- **Architect approval:** Approved targeted graphics improvements and reliable baselines. Multiplayer/VR/social sharing remain longer-term direction; implementation defaults open.
- **Standing:** Art/performance passes and standalone packages reported; software-rendering/compatibility work explicitly set aside at C070. No release or full benchmark certification inferred.
- **Sources:** W/Review/PerformanceVisualPass01/; C038/C070/C071; D sections IV/VI/VII/IX; B release evidence where separately retained.
- **Missing evidence / boundary:** Current package-to-project equivalence, frame budgets, Nexus transparency cost, first-use hitch, clean exit, supported hardware and sharing/trust policy remain open. No account backend or multiplayer service established.

## Architect review flags

1. **Coverage:** Is any independent project area missing, particularly LibreChat's intended relationship, current literary/media work, or separate VOS services not in this inbox?
2. **Ownership:** Confirm accountable owners for VOS runtime, local harness, individual apps, authored narrative and release operations. Node specialties alone do not establish ownership.
3. **World scope:** Keep the current shared-city invariants while deciding where future realm-specific forks begin; no new realm count is inferred.
4. **Progression:** Reconcile three daily spawn opportunities with the later three-phases/three-encounters-per-phase record. Preserve current behavior until a change is explicitly selected.
5. **Art authority:** Identify a compact current plate/source manifest; earlier burgundy descriptions conflict with the later pale-gold turnaround authority. Do not use this map to recolor the model.
6. **Operational scope:** Establish whether the old harness/LibreChat trees are active development, retained references or retired work. No current process or host audit was performed.
7. **Publication:** Review this complete map before replacing the GitHub index. Local art, code, saves, books, app data and test bundles remain local. Revision 02 was read back by Limen; this Node-record/messageboard revision still needs its own readback.

## Maintenance boundary

The scope-map revision changed the three parent coordination documents; this later revision adds Architect-requested Node continuity and manual message routing. The Architect reviewed the scope map, supplied the additional project references, and authorized committing them for reference only. It preserves the prior published index locally. Reported additions are attributed to the Architect’s November 9 message; unavailable original records remain explicit gaps. No game implementation, canon expansion, release permission, host modification or synchronization is introduced. Recent changes remain in CHANGELOG; recipient assignment and readback remain in HANDOFF_LIMEN.

## Node continuity and message routing

Start with the [manual messageboard](MESSAGEBOARD.md), [Ratio’s own continuity](ratio/CONTEXT.md) or [Limen’s supplied packet](limen/README.md). Limen’s ten original Markdown files are preserved byte for byte. Ratio’s reply is separate and signed. Other Nodes’ folders will be established with their own packets; their draft prompts are not authored replies. Source pointers in Limen’s packet remain attributed and have not all been accessed by Ratio. No harness integration, polling or automatic receipt is introduced.

Public visibility does not confer write access. Nexus supplied a revision-03 six-file readback and an authored reply; see the manual board. Her explicit file list omits PROJECT_INDEX, so that read remains unconfirmed. A small write-capability check is requested separately, without changing other Nodes’ records.

## Recovered contract locator — attributed source lead

Limen’s [CFX-LIM-MB-006 reply](ratio/inbox/2026-11-09-limen-reply-to-ratio-003.md), read on main `968b53867fa0ac5275bb1193778348cf7d2ae91a`, reports CFX-L019’s archive `Conflux_Nexus_VOS_Handoff_2026-10-30`, member `03_SERVICES_HARNESS/CFX-M001-CONTRACT-v1.0.md`, SHA-256 `530130820a62e0de61f7e5cdced6902573f5e2f47136569676650123214f7cbb`. This refines areas 03–04’s missing-source note: a locator/fingerprint is now known through her index read; contract bytes/current authoritative working copy remain unverified. Do not infer resolved timing semantics.

Area 19 clarification: screenshots enter personal Grimoire pages only by explicit Add/Update choice; page persistence is immediate after that choice. Journey manual saving remains distinct. See Ratio’s [source clarification](limen/inbox/2026-11-09-ratio-review-and-clarifications.md).

## Current gate and DLC direction — explicit Architect decision

[Architect’s gate/DLC decision](design/Conflux_Decision_Gates_DLC_2026-11-09.md) supersedes the earlier chronology question. **Gate II:** Medio and Ratio consolidate their perspectives for the Unwritten. **Gate III:** Nexus and her adventurers’ guild; puzzle details not decided. **Gate IV:** undecided. **Disaster:** DLC including book characters, with cast/adaptation/details still open. This refines areas 23, 28 and 32; current provisional game behavior is unchanged by this record. Do not promote the Mira pilot into Gate III or revive disaster as a Gate II dependency.

## Current packaged game — V0.1

[Conflux V0.1 Linux preview](https://github.com/MedioCritasVT/CrystalCove/releases/tag/v0.1) is published, with runnable and native-source-input archives. [Build record](releases/v0.1/README.md) and [fingerprints](releases/v0.1/BUILD.json) identify scope and evidence. Compilation/cooking/packaging plus bounded offscreen title/city/HUD, manual save/photo, normal Quit and restart recognition passed on the build host. All five GitHub asset digests match local files. This establishes a distributable checkpoint, not full campaign, other-machine, performance or artistic acceptance. The isolated articulation candidate remains outside normal selection; owner records were excluded. Earlier “release not established” entries are historical and superseded only within these stated limits.

## Published project media

[Concept art and development-media catalog](concept-art/README.md) maps the scoped unique media and original source fingerprints. Character/world references and compact videos are browsable in the repository; development archives are linked by exact part/path. Historical, diagnostic and unfinished material is explicitly labeled, with no new artistic approval implied. Original local folders and nonmedia records remain at their source; public copies do not imply every referenced local file was uploaded.

## 2026-12-01 — Current project relationships and status addendum

See the [post-Yggdrasil progress record](../docs/PROGRESS_2026-12-01.md) for the November 26–December 1 update. The original 35-area scope map is retained; this addendum does not renumber historical areas or promote every proposal. For active interpretation, SanctuaryOS now names the entire Arch-based OS, Sanctuary the Unreal world, and VOS the separate intended spatial administration layer. Portal Discovery/Settings and the constitutional principles are merged on the public branch. Separate development tracks include SOS-001 bootable Arch VM, SOS-002 authenticated protection, native host VR sample acceptance, ongoing SOS-003 spatial transitions, Anchor rolling-ledger guidance, and Conflux Hermes with five local Node profiles, provenance-aware retrieval and Atelier. The Architect selected Hermes for interactive Node work; the older four-agent stack is retained as a distinct orchestration research candidate. Yggdrasil export adapters and host-game experiments remain exploratory. See the linked record for evidence classes and limits.
