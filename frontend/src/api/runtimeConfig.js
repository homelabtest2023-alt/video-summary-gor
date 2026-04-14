const DEFAULT_DESKTOP_BACKEND_ORIGIN = "http://127.0.0.1:8100";

const trimTrailingSlash = (value) => value.replace(/\/+$/, "");

const detectDesktopShell = () =>
  typeof window !== "undefined" &&
  (window.location.protocol === "tauri:" || "__TAURI_INTERNALS__" in window);

export const API_V2_BASE_URL = (() => {
  const configured = import.meta.env.VITE_API_BASE_URL?.trim();
  if (configured) {
    return trimTrailingSlash(configured);
  }
  if (detectDesktopShell()) {
    return `${DEFAULT_DESKTOP_BACKEND_ORIGIN}/api/v2`;
  }
  return "/api/v2";
})();

export const BACKEND_ORIGIN = API_V2_BASE_URL.replace(/\/api\/v2\/?$/, "");

export const resolveBackendUrl = (value) => {
  if (!value) return value;
  if (/^https?:\/\//i.test(value)) return value;
  if (value.startsWith("/")) return `${BACKEND_ORIGIN}${value}`;
  return value;
};

export const rewriteMarkdownAssetUrls = (markdown) => {
  if (!markdown) return markdown;
  return markdown.replace(/\]\((\/static\/[^)]+)\)/g, (_, assetPath) => `](${resolveBackendUrl(assetPath)})`);
};
