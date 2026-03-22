/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"DM Sans"', "system-ui", "sans-serif"],
      },
      colors: {
        surface: {
          DEFAULT: "#0f1419",
          card: "#161d27",
          muted: "#1e2733",
        },
        accent: {
          DEFAULT: "#2dd4bf",
          dim: "#115e59",
        },
      },
    },
  },
  plugins: [],
};
