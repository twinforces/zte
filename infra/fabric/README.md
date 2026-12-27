# Fabric pin

**Why 2.5.17:** Hyperledger Fabric **2.5** is the LTS line. 2.5.17 (2026-12-17) is the pinned patch (Go 1.27.5, gRPC 1.86). 3.1 exists; we do not float to it. Changing the pin is a 3-of-5 implementation fact later, not a silent `latest` tag.

**Crypto Fairy.** Fabric gives append-only facts signed by enrolled MSP identities — who/what/where behind the scenes ([The Crypto Fairy](https://zero-trust-elections.grok.me)). That is dual-control ink. It is not the public offer: paper is ground truth, 3-of-5 is the roll, writers are FIPS 201 PIV, observers watch the door. One orderer and one peer on a laptop is one operator.

## Native lab (no Docker)

[native/](native/) downloads the pinned Hyperledger Fabric **2.5.17** tarball for this machine (`darwin-arm64`, `darwin-amd64`, `linux-amd64`, or `linux-arm64`), runs `orderer` + `peer` + chaincode-as-a-service, and serves the JSON gateway `FabricLedgerDriver` already talks to (`http://127.0.0.1:7474`).

```
./infra/fabric/native/fetch.sh
./infra/fabric/native/up.sh
```

Images exist (`hyperledger/fabric-peer:2.5.17`) but this lab does not use them.

The product port is `LedgerDriver` JSON. Python: `services/registration/fabric_ledger.py`. Tests mock the HTTP gateway. Jepsen still talks to the port, not the brand.

MSP/CA is the same *idea* as FIPS 201 PIV enrollment, not the writer protocol.
