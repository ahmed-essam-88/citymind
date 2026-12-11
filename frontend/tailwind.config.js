module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: { extend: { colors: { ink: "#0b1220", panel: "#111a2e", brand: { 50: "#fff7ed", 100: "#ffedd5", 300: "#fdba74", 400: "#fb923c", 500: "#f97316", 600: "#ea580c", 700: "#c2410c" } },
    fontFamily: { sans: ["Inter", "system-ui", "Segoe UI", "Tahoma", "sans-serif"], mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"] } } },
  plugins: [],
};
