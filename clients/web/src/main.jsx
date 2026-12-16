import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import Official from "./Official.jsx";
import "./index.css";

const official = window.location.pathname.replace(/\/$/, "").endsWith("/official");

createRoot(document.getElementById("root")).render(
  <React.StrictMode>{official ? <Official /> : <App />}</React.StrictMode>,
);
