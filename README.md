# app-map

[Português](#português) · [English](#english)

## Português

Mapa de arquitetura corporativa: cadastre aplicações e suas interfaces em arquivos JSON validados e gere grafos com filtros por país, SLA, hospedagem e grupo.

Há duas formas de uso, com os mesmos arquivos `applications.json` e `interfaces.json`:

| Forma | Para quê | Onde ficam os dados |
|---|---|---|
| **Web** (`web/`) | Usar por um link, sem instalar nada | `localStorage` do navegador |
| **Python** (`src/`) | App instalado no computador e validação dos JSON por linha de comando | Arquivos em uma pasta |

### Versão web

**Acesse: https://app-map-two.vercel.app**

Funciona inteira no navegador, sem servidor nem banco de dados: o catálogo não é enviado a lugar nenhum.

- **Carregar exemplo**, **Importar JSON** (selecione os dois arquivos juntos) e **Exportar JSON** (baixa os dois).
- Cadastro, edição e exclusão de aplicações e interfaces; filtros por país, SLA, hospedagem e grupo.
- Mapa com cor por grupo, SLA ou hospedagem. Clique em um cartão ou linha para ver os detalhes. Exporta em SVG, PNG e HTML.

> Os dados valem só para aquele navegador e somem se os dados do site forem limpos. **Exporte o JSON para ter backup ou compartilhar.**

#### Publicar sua própria cópia na Vercel

1. Em [vercel.com/new](https://vercel.com/new), importe o repositório do GitHub.
2. Mantenha o **Root Directory** na raiz (`./`) e não altere as opções de build: o `vercel.json` já as define.
3. Clique em **Deploy**. Depois disso, cada push na `main` publica uma nova versão.

#### Rodar localmente

```bash
mkdir -p public && cp web/* src/app_map/static/* data/sample_*.json public/
python -m http.server 8000 -d public      # http://localhost:8000
```

### Versão Python


Baixe o instalador do seu sistema em [Releases](https://github.com/avieirajr/app-map/releases). Não é preciso ter Python.

| Sistema | Arquivo | Como instalar |
|---|---|---|
| Windows 10/11 | `...-windows-x64.exe` | Execute e siga o assistente (não exige administrador) |
| macOS (Apple Silicon) | `...-macos-arm64.dmg` | Abra e arraste o app-map para Applications |
| macOS (Intel) | `...-macos-x64.dmg` | Idem |
| Debian/Ubuntu | `...-linux-x64.deb` | `sudo apt install ./app-map-*.deb` |
| Outros Linux | `...-linux-x64.tar.gz` | Extraia e execute `app-map/app-map` |

Os instaladores não têm assinatura digital paga, então o sistema avisa na primeira abertura:

- **Windows**: *Mais informações → Executar assim mesmo*.
- **macOS**: tente abrir uma vez e depois use *Ajustes do Sistema → Privacidade e Segurança → Abrir Mesmo Assim*.

O app abre no navegador, em `http://localhost:47811`. Para sair, use **Encerrar app-map** na barra lateral; fechar só a aba o mantém em segundo plano.

#### Pelo código-fonte

Requer Python 3.11+.

```bash
git clone https://github.com/avieirajr/app-map.git
cd app-map
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
app-map
```

#### Validar os JSON

```bash
app-map validate data      # pasta com applications.json e interfaces.json
```

Termina com código 1 se houver erro, o que permite usar em CI.

### Uso da versão Python

- **Mapa**: arraste os cartões, use a roda do mouse para zoom e passe o mouse para ver os metadados e destacar as conexões. Exporta em SVG, PNG e HTML interativo.
- **Aplicações** e **Interfaces**: preencha o formulário para cadastrar. Para **editar ou excluir**, clique na linha da tabela. Uma aplicação só pode ser excluída depois das interfaces ligadas a ela.
- Os filtros da barra lateral valem para as três abas. Uma interface só aparece se as duas aplicações passarem no filtro.

> A aplicação não tem login e, por isso, só atende no próprio computador. Para compartilhar, coloque-a atrás de um proxy com autenticação.

### Dados

Na primeira execução são exibidos os exemplos fictícios de `sample_*.json`. Ao salvar, o app cria `applications.json` e `interfaces.json` na pasta de dados:

| Execução | Pasta |
|---|---|
| Windows (instalado) | `%APPDATA%\app-map` |
| macOS (instalado) | `~/Library/Application Support/app-map` |
| Linux (instalado) | `~/.local/share/app-map` |
| Código-fonte | `data/` (os dados reais ficam **fora do Git**) |

Atualizar ou desinstalar o app não apaga essa pasta. Para usar outra, defina `APP_MAP_DATA`.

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

### Desenvolvimento

```bash
pytest                          # testes do Python
node --test tests/web/*.test.js # testes da versão web (Node 22+)
pip install -e ".[build]"
python packaging/build.py       # instalador do sistema atual, em dist/installers
```

Para publicar uma versão, atualize `version` em `pyproject.toml` e envie uma tag (`git tag v0.2.0 && git push origin v0.2.0`). O GitHub Actions gera, instala e testa o app em Windows, macOS e Linux antes de publicar em Releases.

## English

Enterprise architecture map: register applications and their interfaces in validated JSON files and generate graphs filtered by country, SLA, hosting and group. The web UI is in Portuguese.

There are two ways to use it, sharing the same `applications.json` and `interfaces.json` files:

| Version | Purpose | Where data lives |
|---|---|---|
| **Web** (`web/`) | Use it from a link, nothing to install | Browser `localStorage` |
| **Python** (`src/`) | App installed on your computer and command-line JSON validation | Files in a folder |

### Web version

**Open it: https://app-map-two.vercel.app** (UI in Portuguese)

Runs entirely in the browser, with no server or database: the catalog is never sent anywhere.

- **Carregar exemplo** (load sample), **Importar JSON** (select both files together) and **Exportar JSON** (downloads both).
- Create, edit and delete applications and interfaces; filter by country, SLA, hosting and group.
- Map colored by group, SLA or hosting. Click a card or line for details. Exports to SVG, PNG and HTML.

> Data belongs to that browser only and is lost if site data is cleared. **Export the JSON to back up or share it.**

#### Deploy your own copy to Vercel

1. At [vercel.com/new](https://vercel.com/new), import the GitHub repository.
2. Keep **Root Directory** at the repository root (`./`) and leave the build options alone: `vercel.json` already sets them.
3. Click **Deploy**. After that, every push to `main` publishes a new version.

#### Run locally

```bash
mkdir -p public && cp web/* src/app_map/static/* data/sample_*.json public/
python -m http.server 8000 -d public      # http://localhost:8000
```

### Python version


Download the installer for your system from [Releases](https://github.com/avieirajr/app-map/releases). Python is not required.

| System | File | How to install |
|---|---|---|
| Windows 10/11 | `...-windows-x64.exe` | Run it and follow the wizard (no administrator rights needed) |
| macOS (Apple Silicon) | `...-macos-arm64.dmg` | Open it and drag app-map to Applications |
| macOS (Intel) | `...-macos-x64.dmg` | Same as above |
| Debian/Ubuntu | `...-linux-x64.deb` | `sudo apt install ./app-map-*.deb` |
| Other Linux | `...-linux-x64.tar.gz` | Extract it and run `app-map/app-map` |

The installers are not code-signed, so the system warns you the first time:

- **Windows**: *More info → Run anyway*.
- **macOS**: try to open it once, then use *System Settings → Privacy & Security → Open Anyway*.

The app opens in your browser at `http://localhost:47811`. To quit, use **Encerrar app-map** in the sidebar; closing only the tab leaves it running in the background.

#### From source

Requires Python 3.11+.

```bash
git clone https://github.com/avieirajr/app-map.git
cd app-map
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
app-map
```

#### Validate the JSON files

```bash
app-map validate data      # folder with applications.json and interfaces.json
```

It exits with code 1 on error, so it can be used in CI.

### Using the Python version

- **Mapa** (map): drag cards, zoom with the mouse wheel, hover to see metadata and highlight connections. Exports to SVG, PNG and interactive HTML.
- **Aplicações** (applications) and **Interfaces**: fill in the form to create a record. To **edit or delete**, click its table row. An application can only be deleted after the interfaces linked to it.
- Sidebar filters apply to all three tabs. An interface is shown only when both of its applications match.

> The app has no login, so it only listens on your own computer. To share it, put it behind an authenticating proxy.

### Data

The first run shows the fictional samples in `sample_*.json`. Saving creates `applications.json` and `interfaces.json` in the data folder:

| Running from | Folder |
|---|---|
| Windows (installed) | `%APPDATA%\app-map` |
| macOS (installed) | `~/Library/Application Support/app-map` |
| Linux (installed) | `~/.local/share/app-map` |
| Source code | `data/` (real data is **ignored by Git**) |

Updating or uninstalling the app does not delete this folder. Set `APP_MAP_DATA` to use another one.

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

### Development

```bash
pytest                          # Python tests
node --test tests/web/*.test.js # web version tests (Node 22+)
pip install -e ".[build]"
python packaging/build.py       # installer for the current system, in dist/installers
```

To publish a release, update `version` in `pyproject.toml` and push a tag (`git tag v0.2.0 && git push origin v0.2.0`). GitHub Actions builds, installs and tests the app on Windows, macOS and Linux before publishing to Releases.

## License

[MIT](LICENSE). Inclui / bundles [dagre](https://github.com/dagrejs/dagre) (MIT).
