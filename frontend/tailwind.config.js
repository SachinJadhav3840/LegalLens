/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'primary-navy': '#0B1F3A',
        'primary-blue': '#1565C0',
        'teal': '#00A6A6',
        'background': '#F8FAFC',
        'success': '#16A34A',
        'warning': '#F59E0B',
        'danger': '#DC2626',
      },
    },
  },
  plugins: [],
};