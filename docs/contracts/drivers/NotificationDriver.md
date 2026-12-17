# NotificationDriver

## Why

Voters and officials need out-of-band ACKs. Every mobile OS already has a notification system. This driver is a **thin wrap** around that (and the equivalent web/push channel). A notification that includes contest choices is a receipt and a coercion tool.

## Contract

- Send `ZTE.PersonalViewAck` kinds only for voters (`participation`, `provisional`).
- Officials may receive EEL-derived alerts (`ZTE.OfficialAlert`: `disagreement`, `mulligan`).
- `send(channel, payload)` — channel is the OS/web push address. Payload keys are `@type`, `kind`, `at`, `note` only.

**Default:** `NullNotificationDriver`. Pytest uses `MemoryNotificationDriver`. Live mobile OS wrap is later. Registration `create_app` installs the wrap. After 3-of-5 `RegisterVoter` / `SoftDeleteVoter`, it sends participation / provisional. Counting sends `disagreement` / `mulligan` official alerts (payload has no set ids), including write-in splits and occupancy tamper. Capture `CommitImagePair` / `PairScanPasses` send `disagreement` without pair ids. Audit shouts on RLA paper splits, CVR mismatch, and occupancy tamper. Push failure must not unwind the command.

Meters wrap the port as `send.NotificationDriver` (`ObservedNotificationDriver`). Send failures also `count(send.NotificationDriver.error)`. Channel, voter ids, and kinds are not tags.

**Forbidden:** ordinary ballot images or mark interpretations in any payload.
