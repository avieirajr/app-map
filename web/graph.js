// Monta os dados do mapa. Espelha src/app_map/graph.py; o desenho fica em src/app_map/static/graph.html.
import { SLA } from "./catalog.js";

const PALETTE = ["#2563EB", "#EA580C", "#16A34A", "#9333EA", "#A16207", "#DC2626", "#0D9488", "#57534E"];
const SLA_COLORS = { PLATINUM: "#2563EB", GOLD: "#CA8A04", SILVER: "#64748B", BRONZE: "#9A3412" };
const EMPTY = "#CBD5E1";

/** Calcule sobre o catálogo completo para a cor não mudar ao filtrar. */
export function colors(applications, field) {
  const used = new Set(applications.map(a => a[field] || ""));
  const values = field === "sla" ? SLA.filter(s => used.has(s)) : [...used].filter(Boolean).sort();
  const result = Object.fromEntries(values.map((v, i) => [v, field === "sla" ? SLA_COLORS[v] : PALETTE[i % PALETTE.length]]));
  if (used.has("")) result[""] = EMPTY;
  return result;
}

export const appDetails = app => [
  ["Grupo", app.group], ["Tipo", app.type], ["Manutenção", app.maintenance], ["SLA", app.sla],
  ["Hospedagem", app.hosted], ["Tecnologia", app.tech_stack], ["Banco", app.database],
  ["Países", app.countries.join(", ")], ["Descrição", app.description],
].filter(([, value]) => value);

const join = (...values) => values.filter(Boolean).join(" · ");

export function graphData(catalog, view, colorBy) {
  const palette = colors(catalog.applications, colorBy);
  return {
    nodes: view.applications.map(app => ({
      id: app.id, name: app.name, group: app.group, color: palette[app[colorBy] || ""],
      // Fora do modo "grupo", a moldura fica neutra e a cor vai para o cartão.
      ...(colorBy !== "group" && { groupColor: "#64748B" }),
      sla: app.sla || "",
      lines: [join(app.type, app.hosted), join(app.tech_stack, app.database), join(app.maintenance, app.countries.join(" "))],
      tooltip: [app.name, ...appDetails(app).map(([label, value]) => `${label}: ${value}`)].join("\n"),
    })),
    edges: view.interfaces.map(i => ({
      id: i.id, source: i.source_app_id, target: i.target_app_id, protocol: i.protocol,
      bidirectional: i.direction === "bidirectional",
      tooltip: [i.protocol, i.frequency, i.description].filter(Boolean).join("\n"),
    })),
  };
}

export function buildHtml(template, dagre, data) {
  // "<" escapado impede que um texto cadastrado feche a tag <script>.
  const payload = JSON.stringify(data).replaceAll("<", "\\u003c");
  // Funções, porque num texto de substituição "$&" teria significado especial.
  return template.replace("__DAGRE__", () => dagre).replace("__DATA__", () => payload);
}
