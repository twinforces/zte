# Web ACK / public board

**Why:** Ordinary voters get participation ACK only. The public board is counts and name frequencies. A widget that printed Lovelace next to “you voted” would be a receipt.

**How:** React + Tailwind View on CQRS `GET /queries/{name}`. ViewModel allow-list. Vite proxies `/queries` to the registration service. `/official/checklists` is the five-phase list plus overlay picker. OfficialShell shows `SignedHashValidation` hex on every desk.
