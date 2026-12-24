# Community feedback and development backlog

Living triage record, not a delivery commitment. Public baseline: v1.0.0-rc7 Community Preview. Preserve read-only, local-first operation, deterministic analysis, privacy and exact asset identifiers. Bug fixes take precedence over feature work. No automatic upload or game modification.

## 2026-12-24 — initial launch feedback

Source: [X4 Foundations Reddit launch thread](https://www.reddit.com/r/X4Foundations/comments/1ys7hqy/introducing_galactic_intelligence_an_opensource/). Reviewed available comment text and replies on 24 December. Owner screenshot at approximately 08:43 GMT: 18K views, score 119, 22 comments (including replies). GitHub API check: 25 Windows ZIP downloads, 3 checksum downloads, 6 stars, 0 forks, 0 open issues before this documentation update. Download events do not establish unique users or successful installs. Public feedback is a small, self-selected sample; no confirmed crash or calculation error in the retrieved text, and no independent successful installation established by that text.

### Themes

- Usability: remove unnecessarily technical phrasing, including the production planner's nominal greenfield plan label. Retain distinctions between assumptions, observations and transactions.
- Compatibility: one player offered testing with a heavily modded 9.00 campaign and a mod list; another asked about Star Wars Interworlds. These are offers/requests, not completed tests.
- Localisation: French translation offered; establish a stable external string catalogue first, separate UI strings from game-derived names.
- Platform support: Linux requested; another commenter requested Linux and macOS. Source is Python/Tkinter; the released portable build targets Windows only. Linux unit-test runs are not proof of supported Linux desktop distribution.
- Maintainability: request for conventional Python project layout, separate tests, project metadata and requirements. Build requirements already exist in requirements-build.txt. Refactor separately from behavioural changes.
- Existing tools: station calculator users mentioned overlapping functionality, including preference for browser-accessible planning without a local install. Compare workflows, not claims of superiority.
- AI discussion: generally supportive in retrieved comments, including personal AI-driven news/narrative tools; not a direct request for integrated AI. Keep optional AI future scope, no runtime cloud dependence.
- General encouragement and intent to try: welcome, not evidence of compatibility or a request for new functionality.

## Prioritised backlog

IDs preserve the previously proposed GI-001–009; new IDs appended. All targets are provisional.

| ID | Group | Item | Priority | Target | Status |
| --- | --- | --- | --- | --- | --- |
| GI-001 | Reliability | Independent campaign and clean-PC testing | High | 1.0.x | Awaiting feedback |
| GI-002 | Compatibility | Detect mods and report unsupported data/assumptions | High | 1.1 | Proposed |
| GI-003 | Localisation | External UI string catalogue and language selection | Medium-high | 1.1 | Proposed |
| GI-004 | Localisation | French translation with community assistance | Medium | After GI-003 | Offer received |
| GI-005 | Compatibility | Assess Star Wars Interworlds separately | Medium | Investigation | Untested |
| GI-006 | Industry | Compare station calculator workflow and refine planner | Medium | 1.1 | Proposed |
| GI-007 | Immersion | Evidence-linked galactic news and historical events | Low | Future | Idea, not direct request |
| GI-008 | AI | Optional integrated strategic adviser with privacy/cost controls | Low | 2.0 provisional | Existing roadmap |
| GI-009 | Usability | Plain-English terminology and interface review | High | 1.1 | Requested |
| GI-010 | Engineering | Conventional Python source/test layout and project metadata | Medium-high | Before substantial expansion | Refactor proposed; Windows validation pending |
| GI-011 | Platforms | Linux source launch, save discovery and desktop testing | Medium-high | Investigation | Requested |
| GI-012 | Platforms | macOS feasibility, paths, Tk and packaging | Medium | After GI-011 assessment | Requested |
| GI-013 | Access | Evaluate browser-based production planning / local browser UI | Low | Investigation | Indirect preference |

### Acceptance notes

- GI-001/002/005: obtain voluntary redacted support results (game version, DLC/mod list, errors, affected features, verified game-side counts). No public raw saves or reference caches. Separate vanilla and modded assumptions, report unknown data rather than guessing. Assess SWI only against an identified compatible game/mod version.
- GI-009: maintain English glossary; use terms such as "Production plan from scratch" with a clear note that rates assume standard production without bonuses. Keep historical order failures distinct from current failures, and cash movement distinct from profit. Review screens, help and exports; no calculation changes.
- GI-003/004: stable keys, English fallback, placeholders preserved, UTF-8, missing-string tests, layout checks and separate review of translated advice. Do not require volunteers to edit application logic.
- GI-010: assess src/ and tests/ with pyproject.toml, retain pinned build requirements, update launchers, imports, tests, PyInstaller asset paths and provenance tooling; demonstrate parity with existing Windows release and regression suite. No runtime changes in same refactor.
- GI-011/012: identify OS-specific paths and Windows-only bundled runtime consent; preserve local history separation and explicit imports. Test on actual target OS, with source launch first; standalone builds only after packaging and licensing review. Do not promise support based on Python portability alone.
- GI-006/013: compare planner inputs, module rounding, cost assumptions and usability; evaluate offline/browser options without automatically uploading saves. No duplication for its own sake.
- GI-007/008: keep events grounded in comparable save snapshots, label inference and optional narrative, no invented facts, explicit opt-in and offline fallback. No game control.

## Suggested sequencing

1. Triage real defects and independent test feedback; keep RC7 available unchanged.
2. Plain-English interface pass and string inventory, then translation scaffolding.
3. Isolated packaging/layout refactor and platform investigation; validate against the same regression dataset before publishing.
4. Broader mod compatibility and planner refinements based on real evidence.
5. Optional immersion and AI work later, if desired.

No compatibility claims, bug fixes or release dates are implied by this backlog.
