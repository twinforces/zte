#!/usr/bin/env bash
# One-org Fabric (see ../VERSION) on localhost. No Docker.
# MSP/TLS here is cryptogen lab dust, not election security.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
[[ -x bin/peer ]] || ./fetch.sh
./down.sh >/dev/null 2>&1 || true

export PATH="$ROOT/bin:$PATH"
export FABRIC_CFG_PATH="$ROOT"
export FABRIC_LOGGING_SPEC="${FABRIC_LOGGING_SPEC:-info}"

ORDERER_TLS="$ROOT/crypto-config/ordererOrganizations/zte.lab/orderers/orderer.zte.lab/tls"
ORDERER_MSP="$ROOT/crypto-config/ordererOrganizations/zte.lab/orderers/orderer.zte.lab/msp"
ORDERER_CA="$ROOT/crypto-config/ordererOrganizations/zte.lab/orderers/orderer.zte.lab/msp/tlscacerts/tlsca.zte.lab-cert.pem"
PEER_TLS="$ROOT/crypto-config/peerOrganizations/org1.zte.lab/peers/peer0.org1.zte.lab/tls"
PEER_MSP="$ROOT/crypto-config/peerOrganizations/org1.zte.lab/peers/peer0.org1.zte.lab/msp"
ADMIN_MSP="$ROOT/crypto-config/peerOrganizations/org1.zte.lab/users/Admin@org1.zte.lab/msp"
PEER_CA="$ROOT/crypto-config/peerOrganizations/org1.zte.lab/peers/peer0.org1.zte.lab/tls/ca.crt"
RUN="$ROOT/run"
mkdir -p "$RUN" channel-artifacts
rm -rf "$RUN/orderer" "$RUN/peer"

if [[ ! -d crypto-config/peerOrganizations ]]; then
  cryptogen generate --config="$ROOT/crypto-config.yaml" --output="$ROOT/crypto-config"
fi
# configtxgen MSPDir is org-level
if [[ ! -f channel-artifacts/zte.block ]]; then
  configtxgen -profile ZteChannel -outputBlock channel-artifacts/zte.block -channelID zte
fi

# Disable Docker VM on the extracted core.yaml for this process tree.
export FABRIC_CFG_PATH="$ROOT/config"
python3 - <<'PY'
from pathlib import Path
p = Path("config/core.yaml")
t = p.read_text()
t = t.replace("endpoint: unix:///var/run/docker.sock", "endpoint:")
p.write_text(t)
PY

wait_port() {
  local port="$1" n=0
  while ! nc -z 127.0.0.1 "$port" 2>/dev/null; do
    n=$((n + 1))
    if [[ $n -gt 60 ]]; then
      echo "timeout waiting for $port"
      exit 1
    fi
    sleep 0.5
  done
}

# New session so a parent shell exiting (CI, agent) does not SIGHUP the lab.
spawn() {
  local log="$1"
  shift
  python3 - "$log" "$@" <<'PY'
import os, subprocess, sys
log, cmd = sys.argv[1], sys.argv[2:]
with open(log, "ab", buffering=0) as fh:
    p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
print(p.pid)
PY
}

# --- orderer ---
export FABRIC_CFG_PATH="$ROOT/config"
export ORDERER_GENERAL_LISTENADDRESS=127.0.0.1
export ORDERER_GENERAL_LISTENPORT=7050
export ORDERER_GENERAL_LOCALMSPID=OrdererMSP
export ORDERER_GENERAL_LOCALMSPDIR="$ORDERER_MSP"
export ORDERER_GENERAL_BOOTSTRAPMETHOD=none
export ORDERER_GENERAL_TLS_ENABLED=true
export ORDERER_GENERAL_TLS_PRIVATEKEY="$ORDERER_TLS/server.key"
export ORDERER_GENERAL_TLS_CERTIFICATE="$ORDERER_TLS/server.crt"
export ORDERER_GENERAL_TLS_ROOTCAS="[$ORDERER_TLS/ca.crt]"
export ORDERER_GENERAL_CLUSTER_CLIENTCERTIFICATE="$ORDERER_TLS/server.crt"
export ORDERER_GENERAL_CLUSTER_CLIENTPRIVATEKEY="$ORDERER_TLS/server.key"
export ORDERER_GENERAL_CLUSTER_ROOTCAS="[$ORDERER_TLS/ca.crt]"
export ORDERER_CHANNELPARTICIPATION_ENABLED=true
export ORDERER_ADMIN_LISTENADDRESS=127.0.0.1:9443
export ORDERER_ADMIN_TLS_ENABLED=true
export ORDERER_ADMIN_TLS_CERTIFICATE="$ORDERER_TLS/server.crt"
export ORDERER_ADMIN_TLS_PRIVATEKEY="$ORDERER_TLS/server.key"
export ORDERER_ADMIN_TLS_CLIENTAUTHREQUIRED=true
export ORDERER_ADMIN_TLS_CLIENTROOTCAS="[$ORDERER_TLS/ca.crt]"
export ORDERER_FILELEDGER_LOCATION="$RUN/orderer"
export ORDERER_CONSENSUS_WALDIR="$RUN/orderer/etcdraft/wal"
export ORDERER_CONSENSUS_SNAPDIR="$RUN/orderer/etcdraft/snapshot"
mkdir -p "$RUN/orderer/etcdraft/wal" "$RUN/orderer/etcdraft/snapshot"
spawn "$RUN/orderer.log" orderer >"$RUN/orderer.pid"
wait_port 7050
wait_port 9443

JOIN_OUT="$(osnadmin channel join --channelID zte --config-block "$ROOT/channel-artifacts/zte.block" \
  -o 127.0.0.1:9443 \
  --ca-file "$ORDERER_TLS/ca.crt" \
  --client-cert "$ORDERER_TLS/server.crt" \
  --client-key "$ORDERER_TLS/server.key" 2>&1)" || true
echo "$JOIN_OUT"
if echo "$JOIN_OUT" | grep -q '"error"'; then
  echo "osnadmin channel join failed"
  tail -50 "$RUN/orderer.log" || true
  exit 1
fi

# --- peer ---
export CORE_PEER_ID=peer0.org1.zte.lab
export CORE_PEER_ADDRESS=127.0.0.1:7051
export CORE_PEER_LISTENADDRESS=127.0.0.1:7051
export CORE_PEER_CHAINCODELISTENADDRESS=127.0.0.1:7052
export CORE_PEER_CHAINCODEADDRESS=127.0.0.1:7052
export CORE_PEER_LOCALMSPID=Org1MSP
export CORE_PEER_MSPCONFIGPATH="$PEER_MSP"
export CORE_PEER_TLS_ENABLED=true
export CORE_PEER_TLS_CERT_FILE="$PEER_TLS/server.crt"
export CORE_PEER_TLS_KEY_FILE="$PEER_TLS/server.key"
export CORE_PEER_TLS_ROOTCERT_FILE="$PEER_TLS/ca.crt"
export CORE_PEER_FILESYSTEMPATH="$RUN/peer"
export CORE_PEER_GOSSIP_BOOTSTRAP=127.0.0.1:7051
export CORE_PEER_GOSSIP_EXTERNALENDPOINT=127.0.0.1:7051
export CORE_PEER_GOSSIP_USELEADERELECTION=false
export CORE_PEER_GOSSIP_ORGLEADER=true
export CORE_CHAINCODE_EXTERNALBUILDERS="[{name: ccaas_builder, path: $ROOT/builders/ccaas, propagateEnvironment: [CHAINCODE_AS_A_SERVICE_BUILDER_CONFIG]}]"
export CORE_OPERATIONS_LISTENADDRESS=127.0.0.1:9444
export CORE_LEDGER_SNAPSHOTS_ROOTDIR="$RUN/peer/snapshots"
mkdir -p "$RUN/peer/snapshots"
spawn "$RUN/peer.log" peer node start >"$RUN/peer.pid"
wait_port 7051

# CLI identity is the org admin
export CORE_PEER_MSPCONFIGPATH="$ADMIN_MSP"
export CORE_PEER_TLS_ROOTCERT_FILE="$PEER_CA"
peer channel join -b "$ROOT/channel-artifacts/zte.block"

# --- chaincode as a service ---
CCDIR="$RUN/ccpkg"
rm -rf "$CCDIR"
mkdir -p "$CCDIR"
cat >"$CCDIR/connection.json" <<EOF
{"address":"127.0.0.1:9999","dial_timeout":"10s","tls_required":false}
EOF
cat >"$CCDIR/metadata.json" <<'EOF'
{"type":"ccaas","label":"zte-ledger_1.0"}
EOF
tar -C "$CCDIR" -czf "$CCDIR/code.tar.gz" connection.json
tar -C "$CCDIR" -czf "$ROOT/channel-artifacts/zte-ledger.tgz" metadata.json code.tar.gz
peer lifecycle chaincode install "$ROOT/channel-artifacts/zte-ledger.tgz"
PKG="$(peer lifecycle chaincode queryinstalled | awk -F'[, ]' '/zte-ledger_1.0/ {print $3}' | head -1)"
if [[ -z "$PKG" ]]; then
  echo "could not parse package id"
  peer lifecycle chaincode queryinstalled
  exit 1
fi
echo "$PKG" >"$RUN/package.id"

(
  cd "$ROOT/chaincode/zte-ledger"
  go mod tidy
  go build -o "$RUN/zte-ledger"
)
export CHAINCODE_ID="$PKG"
export CHAINCODE_SERVER_ADDRESS=127.0.0.1:9999
spawn "$RUN/chaincode.log" "$RUN/zte-ledger" >"$RUN/chaincode.pid"
wait_port 9999

peer lifecycle chaincode approveformyorg \
  --channelID zte --name zte-ledger --version 1.0 --sequence 1 \
  --package-id "$PKG" --connTimeout 15s \
  -o 127.0.0.1:7050 --tls --cafile "$ORDERER_TLS/ca.crt" \
  --peerAddresses 127.0.0.1:7051 --tlsRootCertFiles "$PEER_CA"

peer lifecycle chaincode commit \
  --channelID zte --name zte-ledger --version 1.0 --sequence 1 \
  -o 127.0.0.1:7050 --tls --cafile "$ORDERER_TLS/ca.crt" \
  --peerAddresses 127.0.0.1:7051 --tlsRootCertFiles "$PEER_CA"

export ZTE_PEER_BIN="$ROOT/bin/peer"
export ZTE_CHANNEL=zte
export ZTE_CHAINCODE=zte-ledger
export ORDERER_ADDRESS=127.0.0.1:7050
export ORDERER_CA="$ORDERER_TLS/ca.crt"
export CORE_PEER_TLS_ENABLED=true
export CORE_PEER_LOCALMSPID=Org1MSP
export CORE_PEER_MSPCONFIGPATH="$ADMIN_MSP"
export CORE_PEER_ADDRESS=127.0.0.1:7051
export CORE_PEER_TLS_ROOTCERT_FILE="$PEER_CA"
export CORE_PEER_TLS_CERT_FILE="$PEER_TLS/server.crt"
export CORE_PEER_TLS_KEY_FILE="$PEER_TLS/server.key"
spawn "$RUN/gateway.log" python3 "$ROOT/gateway.py" >"$RUN/gateway.pid"
wait_port 7474

echo "native Fabric $(tr -d '[:space:]' < "$ROOT/../VERSION") lab is up"
echo "gateway http://127.0.0.1:7474  (FabricLedgerDriver)"
echo "this is not dual-control and not PIV"
