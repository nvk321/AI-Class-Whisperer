import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "../index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

// Debug: log to confirm client bundle executed
console.log("AI Class Whisperer frontend bundle loaded");
