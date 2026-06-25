import { useEffect, useState } from "react";
import { DashboardPage } from "./pages/DashboardPage";
import { LandingPage } from "./pages/LandingPage";

type View = "landing" | "dashboard";

// App owns the top-level route-like state without introducing a router dependency.
export default function App() {
  const [view, setView] = useState<View>("landing");

  useEffect(() => {
    const storedTheme = window.localStorage.getItem("doculens-theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;

    if (storedTheme === "dark" || (!storedTheme && prefersDark)) {
      document.documentElement.classList.add("dark");
    }
  }, []);

  if (view === "dashboard") {
    return <DashboardPage onBackToLanding={() => setView("landing")} />;
  }

  return <LandingPage onOpenDashboard={() => setView("dashboard")} />;
}
