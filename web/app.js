import { DIRECTION, FREQUENCY, MAINTENANCE, SLA, fileKind, filter, nextInterfaceId, slugify, toJson, validate } from "./catalog.js";
import { appDetails, buildHtml, colors, graphData } from "./graph.js";

const KEY = "app-map";
const $ = id => document.getElementById(id);
const EMPTY = { applications: [], interfaces: [] };

let catalog = EMPTY, tab = "map", selection = null, mapHtml = "";
const filters = { countries: [], sla: [], hosted: [], group: [] };

/** Cria um elemento; textos entram como texto, nunca como HTML. */
function h(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.flat().filter(child => child !== null && child !== undefined && child !== false));
  return node;
}

const unique = values => [...new Set(values)].sort((a, b) => (a ?? "").localeCompare(b ?? ""));
const appName = id => catalog.applications.find(a => a.id === id)?.name ?? id;

function notify(message, error = false) {
  $("notice").textContent = message;
  $("notice").classList.toggle("error", error);
  $("notice").hidden = !message;
}

// --- Dados ---
function load() {
  let raw = null;
  try {
    raw = localStorage.getItem(KEY);
    catalog = raw ? validate(JSON.parse(raw)) : EMPTY;
  } catch (error) {
    catalog = EMPTY;
    // Guarda uma cópia, porque o próximo salvamento substitui o conteúdo ilegível.
    try { if (raw) localStorage.setItem(`${KEY}-recuperar`, raw); } catch { /* sem espaço: o original continua lá */ }
    notify(`Não foi possível ler os dados salvos neste navegador.\n${error.message}${raw ? `\nUma cópia ficou no localStorage, em "${KEY}-recuperar".` : ""}`, true);
  }
}

/** Valida o catálogo inteiro antes de gravar; em caso de erro nada muda. */
function commit(next, message) {
  const valid = validate(next);
  try {
    localStorage.setItem(KEY, JSON.stringify(valid));
  } catch (error) {
    throw new Error(`O navegador não conseguiu salvar: ${error.message}`);
  }
  catalog = valid;
  notify(message);
  render();
}

const hasData = () => catalog.applications.length > 0;
const confirmReplace = () => !hasData() || confirm("Isto substitui os dados atuais deste navegador. Exporte antes se quiser guardá-los. Continuar?");

async function importFiles(files) {
  try {
    const found = {};
    for (const file of files) {
      let content;
      try { content = JSON.parse(await file.text()); } catch { throw new Error(`${file.name}: não é um JSON válido`); }
      const kind = fileKind(file.name, content);
      if (found[kind]) throw new Error(`Dois arquivos de ${kind} foram selecionados.`);
      found[kind] = content;
    }
    const next = { ...catalog, ...found };
    try {
      validate(next);
    } catch (error) {
      const hint = Object.keys(found).length < 2 ? "\nDica: selecione applications.json e interfaces.json juntos." : "";
      throw new Error(error.message + hint);
    }
    if (confirmReplace()) commit(next, `Importado: ${next.applications.length} aplicações e ${next.interfaces.length} interfaces.`);
  } catch (error) {
    notify(`Nada foi importado.\n${error.message}`, true);
  }
}

async function fetchText(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: erro ${response.status}`);
  return response.text();
}

async function loadSample() {
  try {
    const [applications, interfaces] = await Promise.all(
      ["sample_applications.json", "sample_interfaces.json"].map(async path => JSON.parse(await fetchText(path))));
    if (confirmReplace()) commit({ applications, interfaces }, "Exemplo carregado.");
  } catch (error) {
    notify(`Não foi possível carregar o exemplo.\n${error.message}`, true);
  }
}

function download(content, name, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  h("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

// --- Filtros ---
function renderFilters() {
  const apps = catalog.applications;
  const fields = [
    ["countries", "País", unique(apps.flatMap(a => a.countries))],
    ["sla", "SLA", [...SLA, null].filter(value => apps.some(a => a.sla === value))],
    ["hosted", "Hospedagem", unique(apps.map(a => a.hosted))],
    ["group", "Grupo", unique(apps.map(a => a.group))],
  ];
  const focused = document.activeElement?.dataset?.filter;
  $("filters").replaceChildren(...fields.map(([field, label, values]) => {
    filters[field] = filters[field].filter(value => values.includes(value));
    return h("fieldset", {}, h("legend", {}, label), values.map(value => {
      const box = h("input", { type: "checkbox", checked: filters[field].includes(value) });
      box.dataset.filter = `${field}:${value}`;
      box.onchange = () => {
        filters[field] = box.checked ? [...filters[field], value] : filters[field].filter(v => v !== value);
        render();
      };
      return h("label", {}, box, value || "(vazio)");
    }));
  }));
  // Redesenhar a lista tiraria o foco de quem usa o teclado.
  if (focused) [...$("filters").querySelectorAll("input")].find(box => box.dataset.filter === focused)?.focus();
}

// --- Mapa ---
const assets = Promise.all([fetchText("graph.html"), fetchText("dagre.min.js")]);
assets.catch(error => notify(`Não foi possível carregar o mapa.\n${error.message}`, true));

async function renderMap(view) {
  const colorBy = $("color-by").value;
  $("legend").replaceChildren(...Object.entries(colors(catalog.applications, colorBy)).map(([value, color]) => {
    const swatch = h("i");
    swatch.style.background = color;
    return h("li", {}, swatch, value || "(vazio)");
  }));
  const data = graphData(catalog, view, colorBy);
  const [template, dagre] = await assets;
  if ($("map-tab").hidden) return; // escondido, o mapa não tem tamanho para se ajustar
  const html = buildHtml(template, dagre, data);
  // Recarregar sem mudança perderia o zoom e a posição dos cartões.
  if (html !== mapHtml) $("map").srcdoc = mapHtml = html;
}

function renderDetails(view) {
  const items = selection && view[selection.kind];
  const item = items?.find(i => i.id === selection.id);
  $("details").hidden = !item;
  if (!item) return;
  const rows = selection.kind === "applications" ? appDetails(item) : [
    ["Origem", appName(item.source_app_id)], ["Destino", appName(item.target_app_id)], ["Protocolo", item.protocol],
    ["Direção", item.direction], ["Frequência", item.frequency], ["O que trafega", item.description],
  ].filter(([, value]) => value);
  const { kind } = selection;
  $("details").replaceChildren(
    h("h2", {}, item.name ?? item.id),
    h("dl", {}, rows.flatMap(([label, value]) => [h("dt", {}, label), h("dd", {}, value)])),
    h("div", { className: "actions" },
      h("button", { onclick: () => openEditor(kind, item) }, "Editar"),
      h("button", { onclick: () => { selection = null; render(); } }, "Fechar")),
  );
}

// --- Tabelas ---
const COLUMNS = {
  applications: [["Nome", a => a.name], ["Grupo", a => a.group], ["Tipo", a => a.type], ["SLA", a => a.sla],
    ["Hospedagem", a => a.hosted], ["Tecnologia", a => a.tech_stack], ["Banco", a => a.database],
    ["Manutenção", a => a.maintenance], ["Países", a => a.countries.join(", ")]],
  interfaces: [["Id", i => i.id], ["Origem", i => appName(i.source_app_id)], ["Destino", i => appName(i.target_app_id)],
    ["Protocolo", i => i.protocol], ["Direção", i => i.direction], ["Frequência", i => i.frequency], ["O que trafega", i => i.description]],
};

function renderList(kind, items) {
  const columns = COLUMNS[kind];
  $("list").replaceChildren(
    h("button", { className: "primary", onclick: () => openEditor(kind) }, kind === "applications" ? "Nova aplicação" : "Nova interface"),
    " ", h("span", { className: "hint" }, "Clique em uma linha para editar ou excluir."),
    h("table", {},
      h("thead", {}, h("tr", {}, columns.map(([label]) => h("th", { scope: "col" }, label)))),
      h("tbody", {}, items.map(item => h("tr", { onclick: () => openEditor(kind, item) },
        columns.map(([, value], i) => h("td", {}, i ? value(item) ?? "" : h("button", { type: "button" }, value(item)))))))),
  );
}

// --- Formulário ---
function input(name, label, value, suggestions, props = {}) {
  const field = h("input", { name, value: value ?? "", autocomplete: "off", ...props });
  const list = suggestions && h("datalist", { id: `list-${name}` }, unique(suggestions).filter(Boolean).map(v => h("option", { value: v })));
  if (list) field.setAttribute("list", list.id);
  return h("label", {}, label, field, list);
}

function select(name, label, options, value, required = false) {
  const entries = options.map(option => Array.isArray(option) ? option : [option, option]);
  const field = h("select", { name, required },
    h("option", { value: "" }, required ? "Escolha..." : "(vazio)"), entries.map(([v, text]) => h("option", { value: v }, text)));
  field.value = value ?? "";
  return h("label", {}, label, field);
}

const area = (label, value) => {
  const node = h("label", {}, label, h("textarea", { name: "description", rows: 3, value: value ?? "" }));
  node.className = "wide";
  return node;
};

const FORMS = {
  applications: app => {
    const apps = catalog.applications, required = { required: true };
    return [
      input("name", "Nome *", app?.name, null, required),
      input("group", "Grupo *", app?.group, apps.map(a => a.group), required),
      input("type", "Tipo *", app?.type, ["Application", "Service", "API", "Database", ...apps.map(a => a.type)], required),
      select("sla", "SLA", SLA, app?.sla),
      select("maintenance", "Manutenção", MAINTENANCE, app?.maintenance),
      input("hosted", "Hospedagem", app?.hosted, apps.map(a => a.hosted)),
      input("tech_stack", "Tecnologia", app?.tech_stack),
      input("database", "Banco de dados", app?.database),
      input("countries", "Países (separados por vírgula)", app?.countries.join(", "), null, { placeholder: "BR, MX, LATAM" }),
      area("Descrição", app?.description),
    ];
  },
  interfaces: itf => {
    const apps = catalog.applications.map(a => [a.id, a.name]).sort((a, b) => a[1].localeCompare(b[1]));
    const direction = select("direction", "Direção", DIRECTION, itf?.direction ?? DIRECTION[0], true);
    return [
      select("source_app_id", "Origem *", apps, itf?.source_app_id, true),
      select("target_app_id", "Destino *", apps, itf?.target_app_id, true),
      input("protocol", "Protocolo *", itf?.protocol,
        ["REST", "SOAP", "MQ", "Batch/File", "DB Link", ...catalog.interfaces.map(i => i.protocol)], { required: true }),
      direction,
      select("frequency", "Frequência", FREQUENCY, itf?.frequency),
      area("O que trafega", itf?.description),
    ];
  },
};

function readForm(kind, form, item) {
  const values = Object.fromEntries(new FormData(form));
  if (kind === "interfaces")
    return { ...values, id: item?.id ?? nextInterfaceId(catalog.interfaces), frequency: values.frequency || null };
  const id = item?.id ?? slugify(values.name);
  if (!id) throw new Error("O nome precisa ter ao menos uma letra ou número.");
  return { ...values, id, sla: values.sla || null, maintenance: values.maintenance || null,
    countries: values.countries.split(/[\s,;]+/).filter(Boolean) };
}

function openEditor(kind, item) {
  if (kind === "interfaces" && !hasData()) return notify("Cadastre uma aplicação primeiro.", true);
  const noun = kind === "applications" ? "aplicação" : "interface";
  const linked = kind === "applications" && item
    ? catalog.interfaces.filter(i => [i.source_app_id, i.target_app_id].includes(item.id)).map(i => i.id) : [];
  const error = h("p", { className: "wide error" });
  error.setAttribute("role", "alert");
  // Só fecha se gravou; em caso de erro, o que foi digitado continua no formulário.
  const save = (items, message) => {
    try {
      commit({ ...catalog, [kind]: items }, message);
      $("editor").close();
    } catch (problem) {
      error.textContent = problem.message;
    }
  };
  const remove = item && h("button", { type: "button", className: "danger", disabled: linked.length > 0, onclick: () => {
    if (confirm(`Excluir ${item.name ?? item.id}?`)) save(catalog[kind].filter(i => i.id !== item.id), `Excluído: ${item.name ?? item.id}.`);
  } }, "Excluir");
  const form = h("form", { onsubmit: event => {
    event.preventDefault();
    let next;
    try { next = readForm(kind, form, item); } catch (problem) { error.textContent = problem.message; return; }
    save(item ? catalog[kind].map(i => i.id === item.id ? next : i) : [...catalog[kind], next], `Salvo: ${next.name ?? next.id}.`);
  } },
    FORMS[kind](item),
    linked.length > 0 && h("p", { className: "wide hint" }, `Para excluir esta aplicação, remova antes as interfaces: ${linked.join(", ")}.`),
    error,
    h("div", { className: "wide actions" }, remove ?? h("span", {}),
      h("button", { type: "button", onclick: () => $("editor").close() }, "Cancelar"),
      h("button", { className: "primary" }, "Salvar")));
  const title = h("h2", { id: "editor-title" }, item ? `Editar ${noun}: ${item.name ?? item.id}` : `Nova ${noun}`);
  $("editor").setAttribute("aria-labelledby", "editor-title");
  $("editor").replaceChildren(title, form);
  $("editor").showModal();
}

// --- Página ---
function render() {
  renderFilters();
  const view = filter(catalog, filters);
  $("count").textContent = `${view.applications.length} aplicações · ${view.interfaces.length} interfaces`;
  document.querySelectorAll("[data-tab]").forEach(button =>
    button.dataset.tab === tab ? button.setAttribute("aria-current", "page") : button.removeAttribute("aria-current"));

  const nothing = !hasData() || (tab === "map" && !view.applications.length);
  $("empty").hidden = !nothing;
  $("map-tab").hidden = nothing || tab !== "map";
  $("list").hidden = nothing || tab === "map";
  $("filters").hidden = !hasData();
  $("export").disabled = !hasData();
  if (!hasData()) {
    $("empty").replaceChildren(
      h("h2", {}, "Nenhuma aplicação cadastrada"),
      h("p", {}, "Comece pelo exemplo, importe um catálogo existente ou cadastre a primeira aplicação."),
      h("div", { className: "actions" },
        h("button", { className: "primary", onclick: loadSample }, "Carregar exemplo"),
        h("button", { onclick: () => $("files").click() }, "Importar JSON"),
        h("button", { onclick: () => openEditor("applications") }, "Nova aplicação")));
  } else if (nothing) {
    $("empty").replaceChildren(h("p", {}, "Nenhuma aplicação corresponde aos filtros."));
  } else if (tab === "map") {
    renderMap(view).catch(() => {}); // a falha ao carregar já foi avisada em assets
    renderDetails(view);
  } else {
    renderList(tab, view[tab]);
  }
}

document.querySelectorAll("[data-tab]").forEach(button => button.onclick = () => { tab = button.dataset.tab; render(); });
$("sample").onclick = loadSample;
$("import").onclick = () => $("files").click();
$("files").onchange = async event => {
  const files = [...event.target.files];
  event.target.value = ""; // permite escolher o mesmo arquivo de novo
  if (files.length) await importFiles(files);
};
$("export").onclick = () => {
  for (const kind of ["applications", "interfaces"]) download(toJson(catalog[kind]), `${kind}.json`, "application/json");
};
$("export-html").onclick = () => download(mapHtml, "app-map.html", "text/html");
$("color-by").onchange = render;
addEventListener("message", event => {
  if (event.source !== $("map").contentWindow || event.data?.type !== "app-map-select") return;
  const { kind, id } = event.data;
  selection = kind && { kind: `${kind}s`, id };
  renderDetails(filter(catalog, filters));
});
// Outra aba salvou: recarrega para uma não sobrescrever o trabalho da outra.
addEventListener("storage", event => { if (event.key === KEY || event.key === null) { load(); render(); } });

load();
render();
