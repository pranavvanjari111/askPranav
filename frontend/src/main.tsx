import { createRoot } from "react-dom/client";
import App from "./App";
import { loadSiteData } from "./data/siteData";
import "./index.css";

// Content is fetched from the API first so the first paint already has the live data.
loadSiteData().finally(() => {
  createRoot(document.getElementById("root")!).render(<App />);
});
