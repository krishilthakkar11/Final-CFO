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
          DEFAULT: '#0d253d', // Royal Blue
          deep: '#08192a',    // Darker Royal Blue
          press: '#05111c',   
          soft: '#0d253d',
          subdued: '#e0f2fe',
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
      },
      keyframes: {
        slideDown: {
          '0%': { opacity: '0', transform: 'translateY(-8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        slideDown: 'slideDown 150ms ease-out',
      },
    },
  },
  plugins: [],
}
