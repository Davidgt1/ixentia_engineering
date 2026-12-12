export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        night: "#07111F",
        deep: "#0A1828",
        panel: "#102238",
        raised: "#15304D",
        edge: "#1C3756",
        mist: "#8EA6C1",
        electric: "#00A8FF",
        ai: "#32D5F5",
        ok: "#20D6A0",
        risk: "#FFB547",
        fault: "#FF5C70",
      },
      fontFamily: {
        sans: ["Inter Variable", "Inter", "Segoe UI", "sans-serif"],
        mono: ["Cascadia Mono", "Consolas", "monospace"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(0,168,255,0.35), 0 0 24px rgba(0,168,255,0.18)",
        panel: "0 1px 0 rgba(255,255,255,0.03) inset, 0 12px 32px rgba(0,0,0,0.25)",
      },
      keyframes: {
        pulseDot: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.35" },
        },
      },
      animation: {
        "pulse-dot": "pulseDot 1.8s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
