# Fabric pin

**Why 2.5.16:** Hyperledger Fabric **2.5** is the LTS line. 2.5.16 (2026-06-18) is the pinned patch. 3.1 exists; we do not float to it. Changing the pin is a 3-of-5 implementation fact later, not a silent `latest` tag.

Images (when a network is stood up — not this slice):

- `hyperledger/fabric-peer:2.5.16`
- `hyperledger/fabric-orderer:2.5.16`

The product port is `LedgerDriver` JSON. Python: `services/registration/fabric_ledger.py`. Tests mock the HTTP gateway. Jepsen still talks to the port, not the brand.

MSP/CA is the same *idea* as FIPS 201 PIV enrollment, not the writer protocol.
