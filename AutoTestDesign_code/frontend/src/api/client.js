export function createApiClient(apiBase = "") {
 const normalizedBase = apiBase.replace(/\/$/, "");
 return async function requestJson(path, options = {}) {
 const url = normalizedBase ? `${normalizedBase}${path}` : path;
 const response = await fetch(url, {
 headers: {
 Accept: "application/json",
 ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
 ...(options.headers || {}),
 },
 ...options,
 });
 const payload = await response.json().catch(() => ({}));
 if (!response.ok || payload.ok === false) {
 throw new Error(payload.error || payload.message || "Request failed.");
 }
 return payload;
 };
}
