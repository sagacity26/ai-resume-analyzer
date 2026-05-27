/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Warm editorial palette — avoid the cliché blue/purple SaaS look
        cream: '#F7F4ED',
        ink: '#1A1A1A',
        rust: '#C8553D',
        forest: '#2D5F3F',
        sand: '#E8E0D0',
        mute: '#6B6357',
      },
      fontFamily: {
        display: ['Fraunces', 'Georgia', 'serif'],
        sans: ['"DM Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      letterSpacing: {
        tightest: '-0.04em',
      },
    },
  },
  plugins: [],
};
