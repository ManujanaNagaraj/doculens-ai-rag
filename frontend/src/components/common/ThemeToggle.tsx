import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";

// Theme toggle persists user preference while respecting system preference on first load.
export function ThemeToggle() {
  const [isDark, setIsDark] = useState(() => document.documentElement.classList.contains("dark"));

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark);
    window.localStorage.setItem("doculens-theme", isDark ? "dark" : "light");
  }, [isDark]);

  return (
    <button
      type="button"
      className="icon-button"
      aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
      onClick={() => setIsDark((value) => !value)}
    >
      {isDark ? <Sun aria-hidden size={18} /> : <Moon aria-hidden size={18} />}
    </button>
  );
}
