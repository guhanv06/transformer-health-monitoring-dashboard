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
          bg: "#f5f7fa",
          surface: "#ffffff",
          card: "#ffffff",
          border: "#e2e8f0",
          accent: "#2563eb",
        },
      },
    },
  },
  plugins: [],
};
