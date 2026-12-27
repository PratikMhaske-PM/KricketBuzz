/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        blaze: {
          DEFAULT: "#FF5722",
          hover: "#F97316",
          soft: "#FFF3EE",
        },
        ink: {
          DEFAULT: "#0A0A0A",
          soft: "#111111",
          muted: "#52525B",
        },
        volt: {
          DEFAULT: "#FF5722",
          bright: "#F97316",
        },
        navy: {
          950: "#FAFAFA",
          900: "#FFFFFF",
          850: "#F4F4F5",
          800: "#E5E7EB",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "-apple-system", "BlinkMacSystemFont", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      keyframes: {
        slideInBall: {
          "0%": { opacity: "0", transform: "translateY(-8px) scale(0.98)" },
          "100%": { opacity: "1", transform: "translateY(0) scale(1)" },
        },
        wicketShake: {
          "0%, 100%": { transform: "translateX(0)" },
          "20%": { transform: "translateX(-6px)" },
          "40%": { transform: "translateX(6px)" },
          "60%": { transform: "translateX(-4px)" },
          "80%": { transform: "translateX(4px)" },
        },
        popIn: {
          "0%": { opacity: "0", transform: "scale(0.92)" },
          "60%": { transform: "scale(1.03)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
      },
      animation: {
        "slide-in": "slideInBall 0.32s cubic-bezier(0.16, 1, 0.3, 1) forwards",
        shake: "wicketShake 0.45s ease-in-out",
        "pop-in": "popIn 0.3s cubic-bezier(0.16, 1, 0.3, 1)",
      },
    },
  },
  plugins: [],
};
