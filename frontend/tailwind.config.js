/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  '#eef4ff',
          100: '#dbe8ff',
          200: '#b8d3ff',
          300: '#83b4ff',
          400: '#4d8df8',
          500: '#2563eb',
          600: '#1d52d4',
          700: '#1640ab',
          800: '#17368b',
          900: '#18306e',
          950: '#111f47',
        },
        surface: {
          900: '#0a0b14',
          800: '#0e1020',
          700: '#131628',
          600: '#1a1e35',
          500: '#202440',
          400: '#282d50',
          300: '#323762',
        },
        accent: {
          cyan:    '#00f2ff',
          purple:  '#b026ff',
          amber:   '#f59e0b',
          emerald: '#10b981',
          rose:    '#f43f5e',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        tech: ['Orbitron', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'glass': 'linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.02) 100%)',
      },
      animation: {
        'fade-in':    'fadeIn 0.3s ease-out',
        'slide-up':   'slideUp 0.4s ease-out',
        'slide-in':   'slideIn 0.3s ease-out',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4,0,0.6,1) infinite',
        'shimmer':    'shimmer 2s infinite linear',
        'glow':       'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        fadeIn:  { from: { opacity: 0 }, to: { opacity: 1 } },
        slideUp: { from: { opacity: 0, transform: 'translateY(16px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        slideIn: { from: { opacity: 0, transform: 'translateX(-12px)' }, to: { opacity: 1, transform: 'translateX(0)' } },
        shimmer: { '0%': { backgroundPosition: '-200% 0' }, '100%': { backgroundPosition: '200% 0' } },
        glow:    { from: { boxShadow: '0 0 5px #00f2ff55' }, to: { boxShadow: '0 0 20px #00f2ff99, 0 0 40px #00f2ff33' } },
      },
      boxShadow: {
        'glass': '0 4px 24px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.06)',
        'glow-brand': '0 0 20px rgba(37,99,235,0.4)',
        'glow-cyan':  '0 0 20px rgba(0,242,255,0.3)',
        'card': '0 2px 8px rgba(0,0,0,0.3), 0 0 1px rgba(255,255,255,0.05)',
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      },
    },
  },
  plugins: [],
};
