# Native Fabric 2.5.16 lab

One orderer, one peer, chaincode as a process, HTTP gateway. **No Docker.**

This is so `FabricLedgerDriver` can talk to a real `peer`. Cryptogen MSP is a test CA (the lab’s fairy dust). Dual-control on one laptop is theater. Jobs, paper, and sunlight stay the offer: [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me).

```
./fetch.sh   # pin sha256 of the darwin-arm64 tarball
./up.sh      # orderer :7050, peer :7051, chaincode :9999, gateway :7474
./down.sh
```

Gateway contract is the existing driver: `POST /invoke` and `POST /query` with `fabric_version: "2.5.16"`. Chaincode `AppendFact` / `GetFact`. Names like `HardDelete` return `hard_delete_forbidden`.

Jepsen and production `LedgerDriver` acceptance still wait. Registration HTTP still defaults to DuckDB.
