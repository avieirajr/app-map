# Versão web client-side do app-map

**Intenção:** qualquer arquiteto usa o app-map por um link, sem instalar nada; os dados ficam só no navegador; a Vercel publica direto do GitHub.

## Abordagens
- **HTML/CSS/JS puro reaproveitando `static/graph.html` (escolhida):** o mapa já roda no navegador; um único mapa para manter.
- **Vite + React + Cytoscape/React Flow:** exigiria refazer o mapa e manter dois.

## Desenho
- `web/`: página, regras do schema em JS (espelho de `models.py`) e testes com `node --test`.
- Dados: mesmos `applications.json` e `interfaces.json`; o catálogo inteiro é validado antes de gravar no `localStorage`.
- Importar aceita um ou os dois arquivos; exportar baixa os dois. Importar e carregar exemplo confirmam antes de substituir dados.
- CRUD de aplicações e interfaces; aplicação com interfaces ligadas não pode ser excluída.
- Filtros por país, SLA, hospedagem e grupo.
- Mapa: cor por grupo, SLA ou hospedagem; detalhes fixos ao clicar; exporta SVG e PNG.
- `vercel.json` na raiz monta a saída com `web/`, o mapa e os exemplos.
- Python: Streamlit e instaladores ficam como estão; novo `app-map validate <pasta>`.

## Fora do escopo
Login, sincronização, edição simultânea e campo "legado" (não existe no schema).

## Limites
O `localStorage` vale por navegador e some ao limpar os dados do site; exportar é o backup.
