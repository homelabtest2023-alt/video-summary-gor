/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          50: "#eefbf7",
          100: "#d7f3eb",
          200: "#b0e7d7",
          300: "#7fd5be",
          400: "#4cbe9f",
          500: "#24957a",
          600: "#197964",
          700: "#156152",
          800: "#144d43",
          900: "#133f38",
        },
        accent: {
          50: "#fff8eb",
          100: "#ffedc6",
          200: "#ffdb88",
          300: "#ffc44f",
          400: "#f9a826",
          500: "#e88b12",
          600: "#c76a0d",
          700: "#a24d0f",
          800: "#853d13",
          900: "#6f3414",
        },
        ink: {
          50: "#f6f7fb",
          100: "#eceef5",
          200: "#d6dbe8",
          300: "#b0bad2",
          400: "#8494b8",
          500: "#63739c",
          600: "#4e5b80",
          700: "#404a67",
          800: "#2a3147",
          900: "#171c2b",
        },
        brand: {
          start: "#0f766e",
          middle: "#1f9d84",
          end: "#f3a712",
          light: "#f7f3e9",
          dark: "#123d38",
        },
      },
      backgroundImage: {
        "gradient-brand": "linear-gradient(120deg, #0f766e 0%, #f3a712 100%)",
        "gradient-brand-reverse":
          "linear-gradient(300deg, #f3a712 0%, #0f766e 100%)",
        "gradient-brand-horizontal":
          "linear-gradient(90deg, #0f766e 0%, #1f9d84 45%, #f3a712 100%)",
        "gradient-hero":
          "radial-gradient(circle at top left, rgba(15,118,110,0.22), transparent 36%), radial-gradient(circle at bottom right, rgba(243,167,18,0.22), transparent 34%), linear-gradient(135deg, #f7f3e9 0%, #fffdf8 42%, #eefbf7 100%)",
      },
      boxShadow: {
        soft: "0 20px 60px rgba(23, 28, 43, 0.08)",
        card: "0 18px 44px rgba(23, 28, 43, 0.08)",
      },
    },
  },
  plugins: [require("@tailwindcss/typography")],
};
