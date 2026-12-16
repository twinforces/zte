// Append-only fact store. Hard-delete names are bugs.
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/hyperledger/fabric-chaincode-go/shim"
	pb "github.com/hyperledger/fabric-protos-go/peer"
)

var forbidden = map[string]struct{}{
	"HardDelete": {}, "hard_delete": {},
	"Purge": {}, "purge": {},
	"Erase": {}, "erase": {},
	"Delete": {}, "delete": {},
}

type ledgerCC struct{}

func (c *ledgerCC) Init(stub shim.ChaincodeStubInterface) pb.Response {
	return shim.Success(nil)
}

func (c *ledgerCC) Invoke(stub shim.ChaincodeStubInterface) pb.Response {
	fn, args := stub.GetFunctionAndParameters()
	if _, bad := forbidden[fn]; bad {
		return shim.Error("hard_delete_forbidden")
	}
	switch fn {
	case "AppendFact":
		if len(args) != 1 {
			return shim.Error("AppendFact needs one JSON fact")
		}
		var body map[string]any
		if err := json.Unmarshal([]byte(args[0]), &body); err != nil {
			return shim.Error("invalid json")
		}
		id, _ := body["id"].(string)
		if id == "" {
			return shim.Error("fact id required")
		}
		prev, err := stub.GetState(id)
		if err != nil {
			return shim.Error(err.Error())
		}
		if prev != nil {
			if string(prev) != args[0] {
				return shim.Error("fact_exists")
			}
			return shim.Success([]byte(id))
		}
		if err := stub.PutState(id, []byte(args[0])); err != nil {
			return shim.Error(err.Error())
		}
		return shim.Success([]byte(id))
	case "GetFact":
		if len(args) != 1 {
			return shim.Error("GetFact needs id")
		}
		raw, err := stub.GetState(args[0])
		if err != nil {
			return shim.Error(err.Error())
		}
		if raw == nil {
			return shim.Error("not_found")
		}
		return shim.Success(raw)
	case "ListFacts":
		iter, err := stub.GetStateByRange("", "")
		if err != nil {
			return shim.Error(err.Error())
		}
		defer iter.Close()
		out := make([]json.RawMessage, 0)
		for iter.HasNext() {
			kv, err := iter.Next()
			if err != nil {
				return shim.Error(err.Error())
			}
			out = append(out, json.RawMessage(kv.Value))
		}
		raw, err := json.Marshal(out)
		if err != nil {
			return shim.Error(err.Error())
		}
		return shim.Success(raw)
	default:
		return shim.Error(fmt.Sprintf("unknown_function %s", fn))
	}
}

func main() {
	ccid := os.Getenv("CHAINCODE_ID")
	addr := os.Getenv("CHAINCODE_SERVER_ADDRESS")
	if ccid == "" || addr == "" {
		fmt.Fprintln(os.Stderr, "CHAINCODE_ID and CHAINCODE_SERVER_ADDRESS required")
		os.Exit(1)
	}
	server := &shim.ChaincodeServer{
		CCID:    ccid,
		Address: addr,
		CC:      &ledgerCC{},
		TLSProps: shim.TLSProperties{
			Disabled: true,
		},
	}
	if err := server.Start(); err != nil {
		fmt.Fprintf(os.Stderr, "chaincode server: %v\n", err)
		os.Exit(1)
	}
}
