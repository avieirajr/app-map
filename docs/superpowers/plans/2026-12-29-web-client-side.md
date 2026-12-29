# Plano: versão web client-side

**Spec:** `docs/superpowers/specs/2026-12-29-web-client-side-design.md`

1. **Schema em JS** — `web/catalog.js` espelha `models.py` (validação, filtro, slug, próximo id, importação); `tests/web/catalog.test.js` usa os mesmos casos de `tests/test_models.py`.
2. **Mapa** — `static/graph.html` avisa a página que o contém ao clicar e aceita `groupColor`; `web/graph.js` monta os dados como `graph.py`.
3. **Página** — `web/index.html`, `web/style.css`, `web/app.js`: `localStorage`, importar/exportar, exemplo, CRUD, filtros, detalhes.
4. **Vercel** — `vercel.json` na raiz; CSP só permite conexões ao próprio site.
5. **CLI** — `app-map validate <pasta>` em `launcher.py`.
6. **README** e verificação no navegador com a saída do build e os cabeçalhos do `vercel.json`.

**Atenção:** `localStorage` corrompido ou cheio, duas abas abertas, importar só um dos arquivos, textos com HTML, `null` em campos opcionais.
