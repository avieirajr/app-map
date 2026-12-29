// Regras do catálogo no navegador. Espelha src/app_map/models.py: altere os dois juntos.

export const MAINTENANCE = ["LOCAL", "REGIONAL", "GLOBAL"];
export const SLA = ["PLATINUM", "GOLD", "SILVER", "BRONZE"];
export const DIRECTION = ["unidirectional", "bidirectional"];
export const FREQUENCY = ["real-time", "daily", "monthly"];

const string = value => {
  if (typeof value !== "string") throw new Error("deve ser um texto");
  return value.trim();
};
const text = value => {
  if (!string(value)) throw new Error("campo obrigatório");
  return string(value);
};
const slug = value => {
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(string(value))) throw new Error("use letras minúsculas, números e hífens");
  return string(value);
};
const oneOf = allowed => value => {
  if (!allowed.includes(value)) throw new Error(`valores aceitos: ${allowed.join(", ")}`);
  return value;
};
const orNull = check => value => value === null ? null : check(value);
const countries = value => {
  if (!Array.isArray(value)) throw new Error("deve ser uma lista");
  const codes = value.map(item => string(item).toUpperCase());
  const bad = codes.find(code => !/^[A-Z]{2,5}$/.test(code));
  if (bad !== undefined) throw new Error(`"${bad}" deve ter de 2 a 5 letras`);
  return [...new Set(codes)].sort();
};

// campo: [validação, valor padrão]; sem padrão, o campo é obrigatório.
const FIELDS = {
  applications: {
    id: [slug], name: [text], group: [text], type: [text],
    maintenance: [orNull(oneOf(MAINTENANCE)), null], sla: [orNull(oneOf(SLA)), null],
    hosted: [string, ""], tech_stack: [string, ""], database: [string, ""],
    countries: [countries, []], description: [string, ""],
  },
  interfaces: {
    id: [slug], source_app_id: [slug], target_app_id: [slug], protocol: [text],
    direction: [oneOf(DIRECTION), "unidirectional"], frequency: [orNull(oneOf(FREQUENCY)), null],
    description: [string, ""],
  },
};
const LABELS = { applications: "aplicação", interfaces: "interface" };

function record(kind, raw, index, errors) {
  const label = `${LABELS[kind]} ${raw?.id || `nº ${index + 1}`}`;
  if (raw === null || typeof raw !== "object" || Array.isArray(raw)) {
    errors.push(`${label}: deve ser um objeto`);
    return {};
  }
  for (const key of Object.keys(raw)) if (!Object.hasOwn(FIELDS[kind], key)) errors.push(`${label}: campo desconhecido "${key}"`);
  return Object.fromEntries(Object.entries(FIELDS[kind]).map(([key, [check, fallback]]) => {
    if (raw[key] === undefined && fallback !== undefined) return [key, structuredClone(fallback)];
    try {
      return [key, check(raw[key] ?? (fallback === undefined ? "" : raw[key]))];
    } catch (error) {
      errors.push(`${label}, ${key}: ${error.message}`);
      return [key, null];
    }
  }));
}

/** Devolve o catálogo normalizado ou lança um Error com um problema por linha. */
export function validate(raw) {
  const errors = [], result = {};
  for (const kind of Object.keys(FIELDS)) {
    if (!Array.isArray(raw?.[kind])) throw new Error(`${kind} deve ser uma lista`);
    result[kind] = raw[kind].map((item, i) => record(kind, item, i, errors));
  }
  if (!errors.length) {
    for (const [kind, items] of Object.entries(result)) {
      const seen = new Set();
      for (const { id } of items) {
        if (seen.has(id)) errors.push(`id de ${LABELS[kind]} duplicado: ${id}`);
        seen.add(id);
      }
    }
    const appIds = new Set(result.applications.map(a => a.id));
    for (const i of result.interfaces) for (const id of [i.source_app_id, i.target_app_id])
      if (!appIds.has(id)) errors.push(`interface ${i.id} aponta para aplicação inexistente: ${id}`);
  }
  if (errors.length) throw new Error(errors.join("\n"));
  return result;
}

/** Filtro vazio = sem restrição. Mantém só interfaces com as duas pontas visíveis. */
export function filter(catalog, selected) {
  const applications = catalog.applications.filter(app => Object.entries(selected).every(([field, values]) =>
    !values.length || [app[field]].flat().some(value => values.includes(value))));
  const ids = new Set(applications.map(a => a.id));
  return { applications, interfaces: catalog.interfaces.filter(i => ids.has(i.source_app_id) && ids.has(i.target_app_id)) };
}

export const slugify = name =>
  name.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

export function nextInterfaceId(interfaces) {
  const used = interfaces.map(i => Number(i.id.match(/^int-(\d+)$/)?.[1] ?? 0));
  return `int-${String(Math.max(0, ...used) + 1).padStart(3, "0")}`;
}

/** Mesmo formato que o app em Python grava, para o diff no Git mostrar só o que mudou. */
export const toJson = items => JSON.stringify(items, null, 2) + "\n";

export function fileKind(name, content) {
  if (!Array.isArray(content)) throw new Error(`${name}: o arquivo deve conter uma lista`);
  if (content.length) return content.some(item => item && Object.hasOwn(item, "source_app_id")) ? "interfaces" : "applications";
  const kind = Object.keys(FIELDS).find(k => name.toLowerCase().includes(k));
  if (!kind) throw new Error(`${name}: não dá para saber se são aplicações ou interfaces`);
  return kind;
}
