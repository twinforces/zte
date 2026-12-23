import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const webRoot = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [react()],
  optimizeDeps: { include: ["grumpy-react", "grumpy-react/ui"] },
  server: {
    fs: { allow: [webRoot, path.resolve(webRoot, "../../../grumpy-react")] },
    proxy: {
      "/queries": {
        target: "http://127.0.0.1:8000",
        router: (req) =>
          /ListCaptures|MailEnvelopeQueue|BallotReviewQueue|UncountableSheets|AbsenteeReconciliation|PrecinctClose/.test(
            String(req.url || ""),
          )
            ? "http://127.0.0.1:8001"
            : /CounterDisagreement|CounterAgreement|OccupancyWires/.test(
                  String(req.url || ""),
                )
              ? "http://127.0.0.1:8002"
              : "http://127.0.0.1:8000",
      },
      "/commands": {
        target: "http://127.0.0.1:8000",
        router: (req) =>
          /RecordMail|RecordSignatureReview|ChallengeMailEnvelope|RecordCure|AcceptMailEnvelope|RecordUncountableSheet|RecordBallotInterpretation|RecordVoterContact/.test(
            String(req.url || ""),
          )
            ? "http://127.0.0.1:8001"
            : "http://127.0.0.1:8000",
      },
      "/objects": "http://127.0.0.1:8001",
      "/health": "http://127.0.0.1:8000",
      "/docs": "http://127.0.0.1:8000",
      "/redoc": "http://127.0.0.1:8000",
      "/openapi.json": "http://127.0.0.1:8000",
      "/preview": "http://127.0.0.1:8000",
      "/export": "http://127.0.0.1:8000",
    },
  },
});
