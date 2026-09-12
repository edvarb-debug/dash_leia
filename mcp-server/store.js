import { randomUUID } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DATA_FILE = path.join(__dirname, "data", "kpis.json");

function load() {
  try {
    return JSON.parse(readFileSync(DATA_FILE, "utf-8"));
  } catch {
    return [];
  }
}

function save(kpis) {
  writeFileSync(DATA_FILE, JSON.stringify(kpis, null, 2) + "\n");
}

export function listKpis({ category, from, to } = {}) {
  return load().filter((kpi) => {
    if (category && kpi.category?.toLowerCase() !== category.toLowerCase()) return false;
    if (from && kpi.date < from) return false;
    if (to && kpi.date > to) return false;
    return true;
  });
}

export function createKpi({ name, value, category, unit, date, notes }) {
  const kpis = load();
  const kpi = {
    id: randomUUID(),
    name,
    value,
    category: category ?? "geral",
    unit: unit ?? "",
    date: date ?? new Date().toISOString().slice(0, 10),
    notes: notes ?? "",
    createdAt: new Date().toISOString(),
  };
  kpis.push(kpi);
  save(kpis);
  return kpi;
}

export function updateKpi(id, fields) {
  const kpis = load();
  const index = kpis.findIndex((kpi) => kpi.id === id);
  if (index === -1) return null;
  kpis[index] = { ...kpis[index], ...fields, id, updatedAt: new Date().toISOString() };
  save(kpis);
  return kpis[index];
}

export function deleteKpi(id) {
  const kpis = load();
  const index = kpis.findIndex((kpi) => kpi.id === id);
  if (index === -1) return false;
  kpis.splice(index, 1);
  save(kpis);
  return true;
}

export function summarizeKpis(groupBy = "category") {
  const kpis = load();
  const groups = new Map();
  const keyFor = (kpi) => (groupBy === "none" ? "geral" : kpi.category || "geral");

  for (const kpi of kpis) {
    const key = keyFor(kpi);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(kpi.value);
  }

  const summary = [];
  for (const [key, values] of groups) {
    const sum = values.reduce((a, b) => a + b, 0);
    summary.push({
      group: key,
      count: values.length,
      sum,
      avg: sum / values.length,
      min: Math.min(...values),
      max: Math.max(...values),
    });
  }
  return summary;
}
