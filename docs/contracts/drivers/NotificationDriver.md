# NotificationDriver

## Why

Voters and officials need out-of-band ACKs. Every mobile OS already has a notification system. This driver is a **thin wrap** around that (and the equivalent web/push channel). A notification that includes contest choices is a receipt and a coercion tool.

## Contract

- Send `ZTE.PersonalViewAck` kinds only for voters (`participation`, `provisional`).
- Officials may receive EEL-derived alerts (disagreement, mulligan).

**Forbidden:** ordinary ballot images or mark interpretations in any payload.
