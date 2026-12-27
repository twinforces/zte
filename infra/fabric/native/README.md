# Native Fabric 2.5.17 lab

One orderer, one peer, chaincode as a process, HTTP gateway. **No Docker.**

This is so `FabricLedgerDriver` can talk to a real `peer`. Cryptogen MSP is a test CA (the lab’s fairy dust). Dual-control on one laptop is theater. Jobs, paper, and sunlight stay the offer: [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me).

```
./fetch.sh   # pin sha256 of darwin/linux arm64/amd64 tarball
./up.sh      # orderer :7050, peer :7051, chaincode :9999, gateway :7474
./down.sh
```

`uname` picks the Hyperledger 2.5.17 tarball. Digests are pinned in `fetch.sh`. Windows is not this lab.

Gateway contract is the existing driver: `POST /invoke` and `POST /query` with `fabric_version` matching `infra/fabric/VERSION`. Chaincode `AppendFact` / `GetFact` / `ListFacts`. Names like `HardDelete` return `hard_delete_forbidden`. Re-run `./up.sh` after chaincode changes. After a pin bump, delete `channel-artifacts/zte.block` so genesis is regenerated.

Registration uvicorn defaults to this gateway (`ZTE_LEDGER=fabric`). DuckDB is rebuilt from `ListFacts` at boot. Laptop Jepsen: `pytest tests/harness/test_jepsen_ledger.py` (DuckDB fake + partition nemesis). Live gateway: `pytest tests/harness/test_fabric_live.py` (skips when `:7474` is down).
