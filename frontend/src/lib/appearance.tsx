import React, { createContext, useContext, useEffect, useState } from "react";

export type ThemeMode = "light" | "semi-dark" | "dark";

export type ColorPaletteId =
  | "purple"
  | "emerald"
  | "indigo"
  | "ocean"
  | "teal"
  | "rose"
  | "amber"
  | "terracotta"
  | "fuchsia"
  | "slate";

export type FontFamilyId = "plus-jakarta" | "dm-sans" | "outfit" | "bricolage";

export interface PaletteMeta {
  id: ColorPaletteId;
  name: string;
  description: string;
  swatchLight: string;
  swatchDark: string;
  swatchSoft: string;
}

export interface FontMeta {
  id: FontFamilyId;
  name: string;
  subtitle: string;
  sample: string;
  previewFont: string;
}

export const COLOR_PALETTES: PaletteMeta[] = [
  {
    id: "purple",
    name: "Roxo Ametista",
    description: "Elegante e criativo",
    swatchLight: "#7c3aed",
    swatchDark: "#a78bfa",
    swatchSoft: "#ede9fe",
  },
  {
    id: "emerald",
    name: "Verde Esmeralda",
    description: "Fresco e equilibrado",
    swatchLight: "#059669",
    swatchDark: "#34d399",
    swatchSoft: "#d1fae5",
  },
  {
    id: "indigo",
    name: "Azul Índigo",
    description: "Foco e precisão",
    swatchLight: "#4f46e5",
    swatchDark: "#818cf8",
    swatchSoft: "#e0e7ff",
  },
  {
    id: "ocean",
    name: "Azul Oceano",
    description: "Limpo e sereno",
    swatchLight: "#0284c7",
    swatchDark: "#38bdf8",
    swatchSoft: "#e0f2fe",
  },
  {
    id: "teal",
    name: "Turquesa Mineral",
    description: "Calmo e moderno",
    swatchLight: "#0d9488",
    swatchDark: "#2dd4bf",
    swatchSoft: "#ccfbf1",
  },
  {
    id: "rose",
    name: "Rosa Coral",
    description: "Editorial e vibrante",
    swatchLight: "#e11d48",
    swatchDark: "#fb7185",
    swatchSoft: "#ffe4e6",
  },
  {
    id: "amber",
    name: "Âmbar Dourado",
    description: "Quente e acolhedor",
    swatchLight: "#d97706",
    swatchDark: "#fbbf24",
    swatchSoft: "#fef3c7",
  },
  {
    id: "terracotta",
    name: "Laranja Terracota",
    description: "Energético e autoral",
    swatchLight: "#ea580c",
    swatchDark: "#fb923c",
    swatchSoft: "#ffedd5",
  },
  {
    id: "fuchsia",
    name: "Orquídea Fúcsia",
    description: "Expressivo e ousado",
    swatchLight: "#c026d3",
    swatchDark: "#e879f9",
    swatchSoft: "#fae8ff",
  },
  {
    id: "slate",
    name: "Grafite Neutro",
    description: "Minimalista e sóbrio",
    swatchLight: "#475569",
    swatchDark: "#94a3b8",
    swatchSoft: "#e2e8f0",
  },
];

export const FONT_FAMILIES: FontMeta[] = [
  {
    id: "plus-jakarta",
    name: "Plus Jakarta Sans",
    subtitle: "Geométrica suave · Padrão",
    sample: "Vagas remotas & currículos ATS",
    previewFont: '"Plus Jakarta Sans", system-ui, sans-serif',
  },
  {
    id: "dm-sans",
    name: "DM Sans",
    subtitle: "Limpa e ultra-legível",
    sample: "Vagas remotas & currículos ATS",
    previewFont: '"DM Sans", system-ui, sans-serif',
  },
  {
    id: "outfit",
    name: "Outfit",
    subtitle: "Moderna com curvas amigáveis",
    sample: "Vagas remotas & currículos ATS",
    previewFont: '"Outfit", system-ui, sans-serif',
  },
  {
    id: "bricolage",
    name: "Bricolage + Instrument",
    subtitle: "Editorial expressiva & nítida",
    sample: "Vagas remotas & currículos ATS",
    previewFont: '"Bricolage Grotesque", system-ui, sans-serif',
  },
];

const STORAGE_KEYS = {
  theme: "vagas-hub-theme-mode",
  palette: "vagas-hub-palette",
  font: "vagas-hub-font",
} as const;

const VALID_THEMES: ThemeMode[] = ["light", "semi-dark", "dark"];
const VALID_PALETTES: ColorPaletteId[] = COLOR_PALETTES.map((p) => p.id);
const VALID_FONTS: FontFamilyId[] = FONT_FAMILIES.map((f) => f.id);

function readStored<T extends string>(key: string, valid: readonly T[], fallback: T): T {
  try {
    const val = window.localStorage.getItem(key) as T | null;
    if (val && valid.includes(val)) return val;
  } catch {
    // ignore storage errors
  }
  return fallback;
}

interface AppearanceContextValue {
  theme: ThemeMode;
  setTheme: (mode: ThemeMode) => void;
  palette: ColorPaletteId;
  setPalette: (palette: ColorPaletteId) => void;
  font: FontFamilyId;
  setFont: (font: FontFamilyId) => void;
}

const AppearanceContext = createContext<AppearanceContextValue | null>(null);

export function AppearanceProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeMode>(() =>
    readStored(STORAGE_KEYS.theme, VALID_THEMES, "light")
  );
  const [palette, setPaletteState] = useState<ColorPaletteId>(() =>
    readStored(STORAGE_KEYS.palette, VALID_PALETTES, "purple")
  );
  const [font, setFontState] = useState<FontFamilyId>(() =>
    readStored(STORAGE_KEYS.font, VALID_FONTS, "plus-jakarta")
  );

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.style.colorScheme = theme === "light" ? "light" : "dark";
    try {
      window.localStorage.setItem(STORAGE_KEYS.theme, theme);
    } catch {
      // ignore
    }
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.palette = palette;
    try {
      window.localStorage.setItem(STORAGE_KEYS.palette, palette);
    } catch {
      // ignore
    }
  }, [palette]);

  useEffect(() => {
    document.documentElement.dataset.font = font;
    try {
      window.localStorage.setItem(STORAGE_KEYS.font, font);
    } catch {
      // ignore
    }
  }, [font]);

  return (
    <AppearanceContext.Provider
      value={{
        theme,
        setTheme: setThemeState,
        palette,
        setPalette: setPaletteState,
        font,
        setFont: setFontState,
      }}
    >
      {children}
    </AppearanceContext.Provider>
  );
}

export function useAppearance() {
  const ctx = useContext(AppearanceContext);
  if (!ctx) {
    throw new Error("useAppearance must be used inside AppearanceProvider");
  }
  return ctx;
}
