# CQRS gRPC binding

**Why:** Polyglot counters and ledger adapters like generated stubs. REST+JSON remains the required public binding. Protobuf is not a private election dialect.

**How:** `docs/contracts/grpc/zte-cqrs.proto`. RPC names are `Command` and `Query`. Election documents travel as compact JSON in `json_body`. If a type cannot round-trip that JSON, the proto is wrong. The Python server forwards to the FastAPI app so meters stay `command.{Op}` / `query.{Op}`. Ids are not RPC names. Pytest never needs grpcurl. Handlers must not import a gRPC SDK.
