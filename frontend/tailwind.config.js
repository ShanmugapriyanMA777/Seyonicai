/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#050a18',
          900: '#0a1226',
          800: '#101b36',
          700: '#16254a',
          600: '#1f3366',
        },
        charcoal: {
          950: '#0c0f16',
          900: '#111827',
          800: '#182132',
          700: '#243044',
        },
        accent: {
          400: '#fb923c',
          500: '#f97316',
          600: '#ea580c',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        orangeGlow: '0 0 24px rgba(249, 115, 22, 0.16)',
        panelShadow: '0 12px 32px rgba(0, 0, 0, 0.35)',
      },
    },
  },
  plugins: [],
};
