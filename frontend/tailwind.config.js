/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      colors: {
        brand: {
          50:  '#f0f0ff',
          100: '#e0e0ff',
          200: '#c4b5fd',
          300: '#a78bfa',
          400: '#8b5cf6',
          500: '#7c3aed',
          600: '#6d28d9',
          700: '#5b21b6',
          800: '#4c1d95',
          900: '#2e1065',
        },
        surface: {
          900: '#0a0a0f',
          800: '#111118',
          750: '#16161f',
          700: '#1a1a27',
          600: '#20202e',
          500: '#272738',
          400: '#2f2f44',
          300: '#3a3a52',
        },
        accent: {
          purple: '#8b5cf6',
          cyan:   '#06b6d4',
          green:  '#10b981',
          amber:  '#f59e0b',
          pink:   '#ec4899',
          red:    '#ef4444',
          blue:   '#3b82f6',
        },
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'float': 'float 6s ease-in-out infinite',
        'glow': 'glow 2s ease-in-out infinite alternate',
        'slide-in': 'slideIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1)',
        'fade-up': 'fadeUp 0.5s ease-out',
        'shimmer': 'shimmer 2s infinite linear',
        'route-flow': 'routeFlow 1.5s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-8px)' },
        },
        glow: {
          from: { boxShadow: '0 0 10px rgba(139, 92, 246, 0.3)' },
          to: { boxShadow: '0 0 25px rgba(139, 92, 246, 0.7), 0 0 50px rgba(139, 92, 246, 0.3)' },
        },
        slideIn: {
          from: { opacity: 0, transform: 'translateY(20px) scale(0.95)' },
          to: { opacity: 1, transform: 'translateY(0) scale(1)' },
        },
        fadeUp: {
          from: { opacity: 0, transform: 'translateY(10px)' },
          to: { opacity: 1, transform: 'translateY(0)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% center' },
          '100%': { backgroundPosition: '200% center' },
        },
        routeFlow: {
          '0%, 100%': { opacity: 0.4, transform: 'scaleX(1)' },
          '50%': { opacity: 1, transform: 'scaleX(1.02)' },
        },
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-conic': 'conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))',
        'mesh-purple': `
          radial-gradient(at 40% 20%, hsla(262, 86%, 60%, 0.15) 0px, transparent 50%),
          radial-gradient(at 80% 0%, hsla(189, 100%, 56%, 0.10) 0px, transparent 50%),
          radial-gradient(at 0% 50%, hsla(265, 60%, 30%, 0.20) 0px, transparent 50%)
        `,
      },
      boxShadow: {
        'glow-purple': '0 0 20px rgba(139, 92, 246, 0.4)',
        'glow-cyan':   '0 0 20px rgba(6, 182, 212, 0.4)',
        'glow-green':  '0 0 20px rgba(16, 185, 129, 0.4)',
        'inner-glow':  'inset 0 1px 0 rgba(255,255,255,0.06)',
        'card':        '0 4px 24px rgba(0,0,0,0.4)',
        'card-hover':  '0 8px 40px rgba(0,0,0,0.5), 0 0 20px rgba(139,92,246,0.15)',
      },
    },
  },
  plugins: [],
}
