import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const webRoot = path.dirname(fileURLToPath(import.meta.url));
const REG = process.env.ZTE_REG_URL || "http://127.0.0.1:8000";
const CAP = process.env.ZTE_CAP_URL || "http://127.0.0.1:8001";
const COUNT = process.env.ZTE_COUNT_URL || "http://127.0.0.1:8002";
const PAGES_BASE = process.env.ZTE_PAGES_BASE || "/";

export default defineConfig({
  base: PAGES_BASE,
  plugins: [react()],
  optimizeDeps: { include: ["grumpy-react", "grumpy-react/ui"] },
  server: {
    fs: { allow: [webRoot, path.resolve(webRoot, "../../../grumpy-react")] },
    proxy: {
      // Vite uses node-http-proxy, not http-proxy-middleware `router`.
      "^/queries/(MailEnvelopeQueue|BallotReviewQueue|UncountableSheets|ListCaptures|AbsenteeReconciliation|PrecinctClose|CardInventory|AdjudicationLog|MarginalMarkQueue|CloseContestGallery|LogicAndAccuracy)":
        CAP,
      "^/queries/(WriteInCureQueue|WriteInNameHints|WriteInMarks|WriteInDisagreement|CounterDisagreement|CounterAgreement|OccupancyWires)":
        COUNT,
      "/queries": REG,
      "^/commands/(RecordMail|RecordSignatureReview|ChallengeMailEnvelope|RecordCure|AcceptMailEnvelope|RecordUncountableSheet|RecordBallotInterpretation|RecordVoterContact)":
        CAP,
      "^/commands/(CropOccupiedWriteIns|RecordWriteInCure|RecordWriteInMarks)": COUNT,
      "/commands": REG,
      "/objects": CAP,
      "/writein-crops": COUNT,
      "/health": REG,
      "/docs": REG,
      "/redoc": REG,
      "/openapi.json": REG,
      "/preview": REG,
      "/export": REG,
    },
  },
});
