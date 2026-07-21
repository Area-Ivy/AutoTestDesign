export function parseCsvText(text) {
 if (!text) return [];
 const lines = text.split(/\r?\n/).filter((line) => line.trim());
 if (!lines.length) return [];
 return lines.map((line) => {
 const cells = [];
 let cell = "";
 let inQuotes = false;
 for (let i = 0; i < line.length; i += 1) {
 const ch = line[i];
 if (inQuotes) {
 if (ch === '"') {
 if (i + 1 < line.length && line[i + 1] === '"') {
 cell += '"';
 i += 1;
 } else {
 inQuotes = false;
 }
 } else {
 cell += ch;
 }
 } else if (ch === '"') {
 inQuotes = true;
 } else if (ch === ",") {
 cells.push(cell.trim());
 cell = "";
 } else {
 cell += ch;
 }
 }
 cells.push(cell.trim());
 return cells;
 });
}

export function parseCsvToObjects(text) {
 const rows = parseCsvText(text);
 if (rows.length < 2) return [];
 const headers = rows[0].map((h, idx) => {
 let clean = h.trim();
 if (idx === 0 && clean.charCodeAt(0) === 0xfeff) clean = clean.slice(1);
 return clean;
 });
 return rows.slice(1).map((row) => {
 const obj = {};
 headers.forEach((h, i) => {
 if (h) obj[h] = (row[i] || "").trim();
 });
 return obj;
 }).filter((obj) => Object.keys(obj).length);
}

export function buildHeaderIndex(header, mapping) {
 const result = {};
 const cleaned = header.map((col) => String(col || "").trim().toLowerCase());
 for (const [key, aliases] of Object.entries(mapping)) {
 for (let i = 0; i < cleaned.length; i += 1) {
 if (aliases.some((alias) => cleaned[i] === alias.toLowerCase())) {
 result[key] = i;
 break;
 }
 }
 if (result[key] === undefined) result[key] = -1;
 }
 return result;
}

export function getCsvCell(row, columnIndex) {
 if (columnIndex == null || columnIndex < 0) return "";
 const idx = Number(columnIndex);
 return String((row && row[idx]) ?? "").trim();
}

export function splitPipeText(value) {
 if (!value) return [];
 if (Array.isArray(value)) return value.map((v) => String(v).trim()).filter(Boolean);
 return String(value).split("|").map((part) => part.trim()).filter(Boolean);
}

export function splitDelimitedIds(value) {
 if (!value) return [];
 if (Array.isArray(value)) return value.map((v) => String(v).trim()).filter(Boolean);
 return String(value).split(/[|;]/).map((part) => part.trim()).filter(Boolean);
}

export function joinTextArray(value) {
 if (Array.isArray(value)) return value.map((item) => String(item).trim()).filter(Boolean).join(" | ");
 return String(value ?? "").trim();
}

export function stringifyField(value) {
 if (value == null || value === "") return "";
 if (typeof value === "string") return value;
 return JSON.stringify(value);
}
