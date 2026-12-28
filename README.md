# app-map

[Português](#português) · [English](#english)

## Português

Mapa de arquitetura corporativa: cadastre aplicações e suas interfaces em arquivos JSON validados e gere grafos com filtros por país, SLA, hospedagem e grupo.

### Instalação

Requer Python 3.11+.

```bash
git clone https://github.com/avieirajr/app-map.git app-map
cd app-map
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Para exportar **SVG/PNG**, instale também o Graphviz (o programa `dot`, que não vem com o pacote Python):

| Sistema | Comando |
|---|---|
| Debian/Ubuntu | `sudo apt install graphviz` |
| macOS | `brew install graphviz` |
| Windows | `winget install graphviz` |

Sem ele, o cadastro, a visualização na tela e a exportação em HTML continuam funcionando.

### Uso

```bash
streamlit run src/app_map/app.py
```

- **Mapa**: grafo interativo ou estático, com exportação em HTML, SVG e PNG.
- **Aplicações** e **Interfaces**: cadastro, edição e exclusão.
- Os filtros da barra lateral valem para as três abas. Uma interface só aparece se as duas aplicações passarem no filtro.

> A aplicação não tem login e, por isso, só atende em `localhost` (`.streamlit/config.toml`). Para compartilhar, coloque-a atrás de um proxy com autenticação.

### Dados

Na primeira execução são exibidos os exemplos fictícios de `data/sample_*.json`. Ao salvar, o app cria `data/applications.json` e `data/interfaces.json`, que ficam **fora do Git**. Para usar outra pasta, defina `APP_MAP_DATA`.

**applications.json**

| Campo | Obrigatório | Valores |
|---|---|---|
| `id` | sim | slug único (`order-service`) |
| `name`, `group`, `type` | sim | texto livre; os grupos disponíveis vêm dos dados |
| `maintenance` | não | `LOCAL`, `REGIONAL`, `GLOBAL` |
| `sla` | não | `PLATINUM`, `GOLD`, `SILVER`, `BRONZE` |
| `hosted`, `tech_stack`, `database`, `description` | não | texto livre |
| `countries` | não | lista de códigos de 2 a 5 letras (`BR`, `LATAM`) |

**interfaces.json**

| Campo | Obrigatório | Valores |
|---|---|---|
| `id` | sim | slug único (`int-001`) |
| `source_app_id`, `target_app_id` | sim | `id` de aplicações existentes |
| `protocol` | sim | texto livre (`REST`, `SOAP`, `MQ`...) |
| `direction` | não | `unidirectional` (padrão), `bidirectional` |
| `frequency` | não | `real-time`, `daily`, `monthly` |
| `description` | não | o que trafega na interface |

### Testes

```bash
pytest
```

## English

Enterprise architecture map: register applications and their interfaces in validated JSON files and generate graphs filtered by country, SLA, hosting and group. The web UI is in Portuguese.

### Installation

Requires Python 3.11+.

```bash
git clone https://github.com/avieirajr/app-map.git app-map
cd app-map
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

To export **SVG/PNG**, also install Graphviz (the `dot` program, which is not bundled with the Python package):

| System | Command |
|---|---|
| Debian/Ubuntu | `sudo apt install graphviz` |
| macOS | `brew install graphviz` |
| Windows | `winget install graphviz` |

Without it, data entry, on-screen graphs and HTML export still work.

### Usage

```bash
streamlit run src/app_map/app.py
```

- **Mapa** (map): interactive or static graph, exportable as HTML, SVG and PNG.
- **Aplicações** (applications) and **Interfaces**: create, edit and delete.
- Sidebar filters apply to all three tabs. An interface is shown only when both of its applications match.

> The app has no login, so it only listens on `localhost` (`.streamlit/config.toml`). To share it, put it behind an authenticating proxy.

### Data

The first run shows the fictional samples in `data/sample_*.json`. Saving creates `data/applications.json` and `data/interfaces.json`, which are **ignored by Git**. Set `APP_MAP_DATA` to use another folder.

**applications.json**

| Field | Required | Values |
|---|---|---|
| `id` | yes | unique slug (`order-service`) |
| `name`, `group`, `type` | yes | free text; available groups come from the data |
| `maintenance` | no | `LOCAL`, `REGIONAL`, `GLOBAL` |
| `sla` | no | `PLATINUM`, `GOLD`, `SILVER`, `BRONZE` |
| `hosted`, `tech_stack`, `database`, `description` | no | free text |
| `countries` | no | list of 2 to 5 letter codes (`BR`, `LATAM`) |

**interfaces.json**

| Field | Required | Values |
|---|---|---|
| `id` | yes | unique slug (`int-001`) |
| `source_app_id`, `target_app_id` | yes | `id` of existing applications |
| `protocol` | yes | free text (`REST`, `SOAP`, `MQ`...) |
| `direction` | no | `unidirectional` (default), `bidirectional` |
| `frequency` | no | `real-time`, `daily`, `monthly` |
| `description` | no | what flows through the interface |

### Tests

```bash
pytest
```

## License

[MIT](LICENSE)
