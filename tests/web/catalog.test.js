// node --test tests/web/*.test.js — mesmos casos de tests/test_models.py
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileKind, filter, nextInterfaceId, slugify, toJson, validate } from "../../web/catalog.js";
import { buildHtml, graphData } from "../../web/graph.js";

const read = path => readFileSync(new URL(`../../${path}`, import.meta.url), "utf-8");
const app = (id = "a", extra = {}) => ({ id, name: id, group: "G", type: "Service", ...extra });
const itf = (source = "a", target = "b", extra = {}) =>
  ({ id: "int-001", source_app_id: source, target_app_id: target, protocol: "REST", ...extra });
const catalog = (applications, interfaces = []) => validate({ applications, interfaces });
const ids = items => items.map(item => item.id);

test("exemplos passam e são exportados sem alteração", () => {
  const raw = Object.fromEntries(["applications", "interfaces"].map(n => [n, read(`data/sample_${n}.json`)]));
  const parsed = validate({ applications: JSON.parse(raw.applications), interfaces: JSON.parse(raw.interfaces) });
  assert.ok(parsed.applications.length && parsed.interfaces.length);
  assert.deepEqual(JSON.parse(toJson(parsed.applications)), JSON.parse(raw.applications));
  assert.deepEqual(JSON.parse(toJson(parsed.interfaces)), JSON.parse(raw.interfaces));
});

test("interface para aplicação inexistente é recusada", () => {
  assert.throws(() => catalog([app()], [itf("a", "ghost")]), /inexistente: ghost/);
});

test("ids duplicados são recusados", () => {
  assert.throws(() => catalog([app(), app()]), /duplicado: a/);
  assert.throws(() => catalog([app("a"), app("b")], [itf(), itf()]), /duplicado: int-001/);
});

test("campos inválidos são recusados", () => {
  const bad = [{ id: "Not A Slug" }, { name: " " }, { sla: "DIAMOND" }, { countries: ["B1"] }, { unknown: 1 },
    { hosted: null }, { countries: "BR" }, { name: 7 }];
  for (const extra of bad) assert.throws(() => catalog([app("a", extra)]), undefined, JSON.stringify(extra));
  for (const raw of [null, {}, "x", { applications: [null], interfaces: [] }]) assert.throws(() => validate(raw));
  assert.throws(() => catalog([app("a"), app("b")], [itf("a", "b", { direction: null })]));
});

test("padrões, espaços e países são normalizados", () => {
  const [a] = catalog([app("a", { name: " A ", countries: ["mx", " BR", "br"] })]).applications;
  assert.deepEqual(a, { id: "a", name: "A", group: "G", type: "Service", maintenance: null, sla: null, hosted: "",
    tech_stack: "", database: "", countries: ["BR", "MX"], description: "" });
});

test("filtro combina critérios e remove interfaces soltas", () => {
  const full = catalog([app("a", { countries: ["BR"], sla: "GOLD" }), app("b", { countries: ["BR", "AR"] }), app("c", { group: "H" })],
    [itf("a", "b"), itf("b", "c", { id: "int-002" })]);
  const view = filter(full, { countries: ["BR"] });
  assert.deepEqual([ids(view.applications), ids(view.interfaces)], [["a", "b"], ["int-001"]]);
  assert.deepEqual(ids(filter(full, { countries: ["BR"], sla: [null] }).applications), ["b"]);
  assert.deepEqual(ids(filter(full, { group: ["H"] }).applications), ["c"]);
  assert.deepEqual(filter(full, {}), full);
});

test("ids gerados", () => {
  assert.equal(slugify("  Gestão de Pedidos (v2) "), "gestao-de-pedidos-v2");
  assert.equal(nextInterfaceId([itf("a", "b", { id: "int-009" }), itf("a", "b", { id: "custom" })]), "int-010");
});

test("arquivo importado é reconhecido pelo conteúdo e, se vazio, pelo nome", () => {
  assert.equal(fileKind("x.json", [app()]), "applications");
  assert.equal(fileKind("applications.json", [itf()]), "interfaces");
  assert.equal(fileKind("interfaces (1).json", []), "interfaces");
  assert.throws(() => fileKind("x.json", []));
  assert.throws(() => fileKind("applications.json", {}));
});

test("texto cadastrado não fecha a tag script do mapa", () => {
  const hostile = '</script><script>alert(1)</script> $& __DAGRE__';
  const full = catalog([app("a", { name: hostile }), app("b")], [itf()]);
  const html = buildHtml(read("src/app_map/static/graph.html"), "/*dagre $&*/", graphData(full, full, "group"));
  assert.ok(!html.includes("<script>alert(1)"));
  assert.ok(html.includes("/*dagre $&*/"));
  assert.equal(JSON.parse(html.match(/^const \{ nodes, edges \} = (.*);$/m)[1]).nodes[0].name, hostile);
});

test("cor não depende do filtro", () => {
  const full = catalog([app("a"), app("b", { group: "H" })]);
  const only = filter(full, { group: ["H"] });
  assert.equal(graphData(full, only, "group").nodes[0].color, graphData(full, full, "group").nodes[1].color);
});
