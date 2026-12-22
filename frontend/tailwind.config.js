/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      colors: {
        scada: {
          bg: "#080d17",
          surface: "#0f1726",
          card: "#131d31",
          border: "#1e2d47",
          accent: "#38bdf8",
        },
      },
    },
  },
  plugins: [],
};
