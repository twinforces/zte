import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import Official from "./Official.jsx";
import "./index.css";

import { officialDesk } from "./officialPath.js";
import { installStaticDemo } from "./staticDemo.js";

installStaticDemo();

const official = officialDesk(window.location.pathname) !== null;

createRoot(document.getElementById("root")).render(
  <React.StrictMode>{official ? <Official /> : <App />}</React.StrictMode>,
);
