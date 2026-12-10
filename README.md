# FollowDeck

## Current status (2026-12-10)

- **Shipped:** iOS 1.1 and iOS 1.0 are both READY_FOR_SALE on the App Store (App ID 6838357401, en-US, individual account, mainland China excluded). iOS 1.0 shipped 2026-11-23, 1.1 shipped 2026-11-25.
- **visionOS:** build #5 (min OS 26.0) is VALID, unexpired, APP_STORE_ELIGIBLE, in the internal TestFlight group. No visionOS App Store version draft has been created yet — that is the next release-side step.
- **AI layer:** App Intents + AppEntity entity pickers with a non-empty `suggestedEntities` snapshot, an on-device Foundation Models bridge behind the `AIService` protocol with the L1 rule engine as fallback, Spotlight indexing, and a WidgetKit glance. Control Center control and Live Activity are not built yet.
- **Build path:** Windows authors code and `project.yml`; XcodeGen + xcodebuild + signing run on the cloud macOS runner. No `test/build/release` command is ever run locally.
- The paragraph below is the M2-era status record, kept for history; it predates the shipped builds and the AI layer.

> A deal-stage follow-up copilot for independent service providers: track where each client sits in the
> proposal → quote → contract → delivery → invoice → payment flow, and never drop a commitment or a late payment again.

**Status:** M2 local-first build: clients, follow-ups, deals and interactions with add / edit / complete / cascade delete, local reminders, rule-based next-step suggestions, client search by name / email / phone / tag, App Intents entity pickers, a revenue-risk view, Spotlight indexing for clients and deals, a local-only JSON export share sheet plus CSV tables for clients and follow-ups, a backup import validation layer that decodes an exported snapshot, checks client/deal/follow-up/interaction references and drops orphaned or duplicate records, with a store-level whole-library replace, a bridge restore that rebuilds reminders, the Spotlight index and the widget snapshot, and a file-picker restore flow that asks for confirmation before applying a chosen JSON backup, a home-screen WidgetKit glance showing overdue / today / upcoming follow-ups, URL-scheme deep links that route to the matching tab, a Today-board overview summary (clients / open deals / overdue / today / upcoming) with relative due-day labels on follow-ups (overdue N days / due today / tomorrow / in N days), plus a snooze menu that defers a follow-up to tomorrow, in 3 days or in a week, validated client and deal forms (email, phone and amount checks) with a per-deal next action, optional due date and owner note shown on the deal row, a settings/about screen with version info, a local-data summary and a local mailto feedback entry, a pipeline header summarizing open deals and open value grouped by currency, plus a per-client open-deal count and primary-currency total on the client detail, default roster / follow-up / deal ordering (clients by name; pending first by due date, completed last; deals most recently updated first), and last-contact tracking that advances a client's contact time when an interaction is logged or a follow-up is completed. A 1024 placeholder icon is included; the final brand icon is pending. A portable AI layer selector picks the L1 rule engine / planned on-device model from OS and device availability, falling back to L1 on older or unsupported systems. A StoreKit 2 subscription service layer, free-tier entitlement gate (20-client free limit, Pro unlimited) and a Restore Purchases entry are wired; the paywall purchase sheet and price/period display are reserved for the Pro batch. Compiles and 94 unit-tests green on the cloud macOS runner. No signed / uploaded build yet.

## Fixed product constraints (locked)

- **Platform:** Apple ecosystem only (iPhone / iPad, Mac if needed). No Android, no web at launch.
- **Device / OS fit:** Target current and recently released Apple devices and OS versions; adapt to new
  screen sizes, form factors and platform features, while keeping backward compatibility with supported
  older devices and OS releases. Do not build against only legacy hardware or an old SDK.
- **Language:** English only — UI, store metadata, marketing and support copy.
- **Regions:** All overseas App Store regions are allowed; **mainland China is excluded**.
- **AI:** Prefer native platform AI integration (Apple Intelligence / Siri AI / App Intents); third-party or
  in-house API key integration is the fallback. Keys are never hard-coded in the client or committed to this repo.
- **Account:** Individual Apple Developer account; membership is active.
- **Backup:** Every important document and decision is archived in the private docs repo's backup ledger;
  secrets are stored in a keychain / password manager and kept out of all tracked files.

## Differentiation (why this is not another personal CRM)

Existing personal CRMs (Hippo, Dextr, CatchUp, Tiny CRM Pro, …) already cover relationship reminders, voice
logging, widgets and Shortcuts. FollowDeck narrows the wedge to:

1. **Deal pipeline by stage** — Lead → Proposal → Quote → Contract → Delivering → Invoiced → Paid / At Risk / Closed.
2. **Revenue-risk view** — stalled proposals, parked quotes, overdue invoices surfaced proactively.
3. **Stage-driven next-step suggestions** — what to do and when, based on stage and time spent.
4. **Knowledge-service context** — tuned to consultants, freelance creatives and independent advisors, not tradespeople or sales teams.

## Build path (no local Mac)

Windows cannot install Xcode or run an iOS simulator. The pipeline writes Swift / SwiftUI and the XcodeGen
project spec here; a cloud macOS runner generates the `.xcodeproj` and compiles for the simulator:

1. Author code and `project.yml` on Windows.
2. Push to GitHub.
3. GitHub Actions `macos-build` job: install XcodeGen → `xcodegen generate` → build for the newest iPhone simulator.
4. Signing, archive/export and TestFlight upload are coded in the `dry_run` / `release` lane but stay
   gated on secrets: they run only once the App Store Connect API key and distribution certificate /
   profile are provisioned as GitHub secrets (never committed). The simulator `compile` build runs on
   every push and never touches signing.

Milestones, blocking dependencies, the engineering guide and store copy live in the separate private docs repo (see Repository layout below).

## Repository layout

```
.
├── project.yml             # XcodeGen spec; the .xcodeproj is generated on the CI runner, not committed
├── .github/workflows/ci.yml# Validate (Linux) + macOS simulator build; signing lane disabled pending secrets
└── FollowDeck/
    ├── Sources/FollowDeck/
    │   ├── App/            # @main entry point
    │   ├── Models/         # Codable data model
    │   ├── Persistence/    # SwiftData container + store mapping
    │   ├── Features/       # Pipeline / TodayBoard / Clients / FollowUps / Settings
    │   ├── Services/       # Store, reminders, Spotlight, AI, risk/export/widget/deep-link/stats, subscription
    │   ├── Intents/        # App Intents + entity queries
    │   └── Info.plist
    ├── Shared/             # Cross-target widget snapshot
    ├── Widgets/FollowDeckWidget/  # WidgetKit extension target
    └── Tests/FollowDeckTests/
```

Strategy, research, pricing, compliance drafts, the backup ledger and `docs/` (ROADMAP, engineering guide,
store copy, privacy draft) live in the separate private docs repo; this public repo holds source, spec, CI
and this README only.

## Red lines

- Never commit passwords, OTPs, API keys, private keys, provisioning secrets, card/bank details or ID numbers.
- AI-generated suggestions must be labelled as such; amounts, stages and commitments come from user-entered data.
- Templates and copy must be original or commercially licensed; no copied competitor content.

## License / ownership

Internal working repository for the owner. Third-party open-source licenses are recorded in the private
docs repo's asset-authorization ledger before any dependency is added.
