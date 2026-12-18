import i18n from "i18next";
import { initReactI18next } from "react-i18next";

// bundles are lazy-fetched from GET /i18n/{lang}; seed with a minimal fallback
i18n.use(initReactI18next).init({
  lng: "ar", fallbackLng: "en", resources: {}, interpolation: { escapeValue: false },
});

// fetch a language bundle from the backend and register it
export async function loadBundle(lang: string) {
  const res = await fetch(`${import.meta.env.VITE_API_URL}/i18n/${lang}`);
  const data = await res.json();
  i18n.addResourceBundle(lang, "translation", data.strings, true, true);
  document.documentElement.dir = data.dir;   // RTL for ar
  document.documentElement.lang = lang;
}

i18n.on("languageChanged", (lng) => { loadBundle(lng); });
loadBundle("ar");
export default i18n;