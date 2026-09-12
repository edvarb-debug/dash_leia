# dash_leia
Dashboard Leia

## Servidor MCP

Este repositório inclui um servidor [MCP](https://modelcontextprotocol.io) em
[`mcp-server/`](mcp-server/README.md) com ferramentas para criar, listar, atualizar e
resumir os KPIs do dashboard — pronto para testar diretamente pelo Claude Code assim
que você instalar as dependências:

```bash
cd mcp-server && npm install
```

O arquivo `.mcp.json` na raiz já registra o servidor para o Claude Code. Veja
[`mcp-server/README.md`](mcp-server/README.md) para a lista completa de ferramentas e
instruções detalhadas.
