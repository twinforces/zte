# Notification

**Why:** Voters and officials need out-of-band ACKs. A push that includes contest choices is a receipt and a coercion tool. The port is `NotificationDriver`. The default implementation is a stub that discards.

**How:** `send(channel, payload)` accepts `ZTE.PersonalViewAck` (`participation`, `provisional`) or `ZTE.OfficialAlert` (`disagreement`, `mulligan`). Null default. Memory for pytest. Observed meters are `send.NotificationDriver`. Channel, voter ids, and ballot bits are not tags. Registration sends after 3-of-5 roll mutations. Counting sends official `disagreement` / `mulligan` alerts without set ids. Push failure does not unwind. Live mobile OS wrap is later. There is no extra notification product.
