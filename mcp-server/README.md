# dash-leia MCP server

Servidor [MCP](https://modelcontextprotocol.io) do projeto `dash_leia`. Expõe ferramentas
para criar, listar, atualizar, remover e resumir os KPIs/indicadores do dashboard,
para que possam ser testados e manipulados diretamente pelo Claude (ou qualquer outro
cliente MCP) durante o desenvolvimento.

Os dados ficam persistidos em `data/kpis.json` (um JSON simples em disco — sem
necessidade de banco de dados para começar a testar).

## Instalação

```bash
cd mcp-server
npm install
```

## Rodando isoladamente

```bash
npm start
```

O servidor fala MCP via stdio — não é uma API HTTP. Para testar sem um cliente MCP
completo, rode o teste de fumaça, que sobe o servidor, chama todas as ferramentas e
confere as respostas:

```bash
npm test
```

## Instalado no Claude Code

O arquivo `.mcp.json` na raiz do repositório já registra este servidor:

```json
{
  "mcpServers": {
    "dash-leia": {
      "command": "node",
      "args": ["mcp-server/index.js"]
    }
  }
}
```

Ao abrir este repositório no Claude Code (CLI, desktop ou web), ele detecta o
`.mcp.json` e pergunta se você quer habilitar o servidor `dash-leia` — depois disso as
ferramentas abaixo ficam disponíveis na conversa. Se preferir registrar manualmente:

```bash
claude mcp add dash-leia -- node mcp-server/index.js
```

## Ferramentas disponíveis

| Ferramenta     | Descrição                                                              |
| -------------- | ----------------------------------------------------------------------- |
| `health_check` | Confirma que o servidor está no ar e quantos KPIs existem.              |
| `kpi_create`   | Cria um KPI (`name`, `value`, `category?`, `unit?`, `date?`, `notes?`). |
| `kpi_list`     | Lista KPIs, com filtros opcionais `category`, `from`, `to`.             |
| `kpi_update`   | Atualiza campos de um KPI existente pelo `id`.                          |
| `kpi_delete`   | Remove um KPI pelo `id`.                                                |
| `kpi_summary`  | Agrega (soma, média, mín, máx) por `category` ou no geral (`none`).     |

## Próximos passos sugeridos

Esta é uma base propositalmente simples para você testar o fluxo MCP de ponta a
ponta. Extensões naturais a partir daqui:

- Trocar `data/kpis.json` por um banco de verdade (Postgres/SQLite) quando o volume
  de dados justificar.
- Adicionar ferramentas específicas do domínio (funil de aquisição, CRM, coortes de
  retenção) reaproveitando o padrão de `store.js` + `index.js`.
- Expor um `resource` MCP somente-leitura com o snapshot agregado, para clientes que
  só precisam consultar.
