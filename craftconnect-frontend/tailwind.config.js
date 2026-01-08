/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        container: {
            center: true,
            padding: "2rem",
            screens: {
                "2xl": "1400px",
            },
        },
        extend: {
            colors: {
                border: "hsl(var(--border))",
                input: "hsl(var(--input))",
                ring: "hsl(var(--ring))",
                background: "hsl(var(--background))",
                foreground: "hsl(var(--foreground))",
                primary: {
                    DEFAULT: "hsl(var(--primary))",
                    foreground: "hsl(var(--primary-foreground))",
                },
                secondary: {
                    DEFAULT: "hsl(var(--secondary))",
                    foreground: "hsl(var(--secondary-foreground))",
                },
                destructive: {
                    DEFAULT: "hsl(var(--destructive))",
                    foreground: "hsl(var(--destructive-foreground))",
                },
                muted: {
                    DEFAULT: "hsl(var(--muted))",
                    foreground: "hsl(var(--muted-foreground))",
                },
                accent: {
                    DEFAULT: "hsl(var(--accent))",
                    foreground: "hsl(var(--accent-foreground))",
                },
                popover: {
                    DEFAULT: "hsl(var(--popover))",
                    foreground: "hsl(var(--popover-foreground))",
                },
                card: {
                    DEFAULT: "hsl(var(--card))",
                    foreground: "hsl(var(--card-foreground))",
                },
                // Design System Specific Tokens
                canvas: "#FDFBF7",
                terracotta: "#9A3412",
                "terracotta-dark": "#7C2D12",
                "muted-gold": "#854D0E",
                "forest-jade": "#14532D",
                turmeric: "#D97706",
                "soft-rose": "#E11D48",
                "midnight-indigo": "#0F172A",
                "deep-charcoal": "#1C1917",
                "mist-grey": "#F5F5F4",
                // Festival Colors (Vibrant)
                rani: "#E11D48", // Pink-Red
                saffron: "#D97706", // Deep Orange
                marigold: "#F59E0B", // Bright Yellow-Orange
                peacock: "#0D9488", // Teal
                jamun: "#7E22CE", // Purple
            },
            fontFamily: {
                sans: ["Outfit", "sans-serif"],
                serif: ["Playfair Display", "serif"],
            },
            borderRadius: {
                lg: "var(--radius)",
                md: "calc(var(--radius) - 2px)",
                sm: "calc(var(--radius) - 4px)",
            },
            spacing: {
                // Editorial Spacing (Studio → Catalog compression)
                'editorial-massive': '80px',  // Chapter 1-2 (Notebook)
                'editorial-generous': '48px', // Chapter 3-4 (Draft)
                'editorial-tight': '24px',    // Chapter 5 (Catalog)
            },
            keyframes: {
                "accordion-down": {
                    from: { height: "0" },
                    to: { height: "var(--radix-accordion-content-height)" },
                },
                "accordion-up": {
                    from: { height: "var(--radix-accordion-content-height)" },
                    to: { height: "0" },
                },
                "fade-up": {
                    from: { opacity: "0", transform: "translateY(10px)" },
                    to: { opacity: "1", transform: "translateY(0)" },
                },
                "ritual-fade": {
                    from: { opacity: "0" },
                    to: { opacity: "1" },
                },
                "seal-descend": {
                    from: { transform: "translateY(-100px) scale(0.8)", opacity: "0" },
                    to: { transform: "translateY(0) scale(1)", opacity: "1" },
                },
            },
            animation: {
                "accordion-down": "accordion-down 0.2s ease-out",
                "accordion-up": "accordion-up 0.2s ease-out",
                "fade-up": "fade-up 0.4s ease-out forwards",
                "ritual-fade": "ritual-fade 800ms cubic-bezier(0.4, 0.0, 0.2, 1) forwards",
                "seal-descend": "seal-descend 2000ms cubic-bezier(0.4, 0.0, 0.2, 1) forwards",
            },
            transitionDuration: {
                'ritual': '600ms',
                'ritual-slow': '800ms',
            },
        },
    },
    plugins: [require("tailwindcss-animate")],
}
