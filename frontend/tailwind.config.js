import forms from '@tailwindcss/forms';
import containerQueries from '@tailwindcss/container-queries';

/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        "tertiary-container": "#fbceab",
        "primary-fixed": "#dce3ed",
        "inverse-surface": "#303031",
        "surface-container-low": "#f5f3f3",
        "on-secondary-fixed-variant": "#3a475d",
        "tertiary": "#79573c",
        "inverse-primary": "#c0c7d1",
        "on-error": "#ffffff",
        "on-tertiary-fixed": "#2d1602",
        "surface-variant": "#e3e2e2",
        "surface-container-highest": "#e3e2e2",
        "secondary": "#515f75",
        "on-secondary-fixed": "#0e1c2f",
        "on-primary": "#ffffff",
        "surface": "#faf9f9",
        "on-primary-container": "#575e66",
        "on-tertiary": "#ffffff",
        "outline-variant": "#c4c6cc",
        "secondary-container": "#d5e3fe",
        "on-secondary-container": "#57657c",
        "tertiary-fixed-dim": "#eabe9c",
        "outline": "#74777c",
        "secondary-fixed": "#d5e3fe",
        "error-container": "#ffdad6",
        "on-primary-fixed": "#151c23",
        "surface-container-high": "#e9e8e8",
        "on-tertiary-fixed-variant": "#5e4027",
        "surface-container": "#efeded",
        "on-primary-fixed-variant": "#404750",
        "on-surface": "#1b1c1c",
        "primary-container": "#d0d7e1",
        "on-surface-variant": "#44474b",
        "secondary-fixed-dim": "#b9c7e1",
        "surface-container-lowest": "#ffffff",
        "surface-bright": "#faf9f9",
        "on-background": "#1b1c1c",
        "inverse-on-surface": "#f2f0f0",
        "background": "#faf9f9",
        "on-error-container": "#93000a",
        "on-tertiary-container": "#77563b",
        "error": "#ba1a1a",
        "surface-dim": "#dbdad9",
        "tertiary-fixed": "#ffdcc2",
        "surface-tint": "#585f68",
        "primary-fixed-dim": "#c0c7d1",
        "on-secondary": "#ffffff",
        "primary": "#585f68",
        // Keep previous old colors
        'medical-dark': '#0b132b',
        'medical-blue': '#1c2541',
        'teal-accent': '#00b4d8',
        'teal-glow': '#48cae4',
        'glass-bg': 'rgba(28, 37, 65, 0.7)',
        'glass-border': 'rgba(255, 255, 255, 0.1)',
      },
      borderRadius: {
        "DEFAULT": "0.25rem",
        "lg": "0.5rem",
        "xl": "0.75rem",
        "full": "9999px"
      },
      fontFamily: {
        "sans": ["Inter", "sans-serif"],
        "headline": ["Inter", "sans-serif"],
        "body": ["Inter", "sans-serif"],
        "label": ["Inter", "sans-serif"]
      }
    },
  },
  plugins: [
    forms,
    containerQueries
  ],
}
