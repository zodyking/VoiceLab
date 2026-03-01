/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        /* VoiceLab / VoiceCore Electric Theme */
        brand: {
          purple: "#9E00FF",
          blue: "#0084FF",
          cyan: "#00F0FF",
          magenta: "#E020FF",
          green: "#39FF14",
        },
        surface: {
          DEFAULT: "#050505",
          elevated: "#0a0a0a",
          muted: "#0f0f0f",
        },
        border: {
          DEFAULT: "#1a1a1a",
          subtle: "#141414",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        'glow-blue': '0 0 20px rgba(0, 132, 255, 0.4)',
        'glow-cyan': '0 0 20px rgba(0, 240, 255, 0.4)',
        'glow-purple': '0 0 20px rgba(158, 0, 255, 0.4)',
        'glow-green': '0 0 20px rgba(57, 255, 20, 0.4)',
      },
      animation: {
        'pulse-glow': 'pulse-glow 2s ease-in-out infinite',
      },
      keyframes: {
        'pulse-glow': {
          '0%, 100%': { boxShadow: '0 0 20px rgba(0, 132, 255, 0.3)' },
          '50%': { boxShadow: '0 0 30px rgba(0, 240, 255, 0.5)' },
        },
      },
    },
  },
  plugins: [],
};
