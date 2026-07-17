/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#0d9488', // Teal-600 matching name color
          deep: '#0f766e',    // Teal-700
          press: '#115e59',   // Teal-800
          soft: '#0d9488',
          subdued: '#ccfbf1', // Teal-100
        },
        brand: {
          dark: '#0f172a', // Slate-900
        },
        tally: {
          rose: '#be123c', // Rich crimson rose for debits/credits
          slate: '#0f172a', // Slate-900 (almost black)
          muted: '#64748d',
        }
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      fontSize: {
        'xxs': '10px',
      },
      borderRadius: {
        'pill': '9999px',
      }
    },
  },
  plugins: [],
}
