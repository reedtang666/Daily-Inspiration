/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        serif: ['"Songti SC"', '"Noto Serif SC"', '"STSong"', 'Georgia', 'serif'],
      },
    },
  },
  plugins: [],
}
