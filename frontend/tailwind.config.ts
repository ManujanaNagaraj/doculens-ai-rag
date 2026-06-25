import type { Config } from "tailwindcss";

// Tailwind design tokens tuned for a clean AI workspace with light and dark themes.
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          50: "#f8fafc",
          100: "#eef2f7",
          200: "#d8dee8",
          500: "#617089",
          700: "#334155",
          900: "#0f172a",
        },
        ocean: {
          50: "#ecfeff",
          100: "#cffafe",
          500: "#0891b2",
          600: "#0e7490",
          700: "#155e75",
        },
        saffron: {
          50: "#fffbeb",
          200: "#fde68a",
          500: "#f59e0b",
        },
      },
      boxShadow: {
        panel: "0 18px 50px rgba(15, 23, 42, 0.08)",
        glow: "0 16px 40px rgba(8, 145, 178, 0.18)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "soft-pulse": {
          "0%, 100%": { opacity: "0.52" },
          "50%": { opacity: "1" },
        },
      },
      animation: {
        "fade-up": "fade-up 280ms ease-out both",
        "soft-pulse": "soft-pulse 1.2s ease-in-out infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
