import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0a0e1a',
        surface: '#111827',
        surface2: '#1a2236',
        border: '#1e2d45',
        green: '#00ff9d',
        red: '#ff4d6d',
        orange: '#ff9f1c',
        yellow: '#f8e45c',
        blue: '#5bc0eb',
        purple: '#c77dff',
      },
      fontFamily: {
        mono: ["'JetBrains Mono'", "'Fira Code'", 'monospace'],
      },
    },
  },
  plugins: [],
};

export default config;
