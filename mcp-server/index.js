import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { listKpis, createKpi, updateKpi, deleteKpi, summarizeKpis } from "./store.js";

const server = new McpServer({
  name: "dash-leia",
  version: "1.0.0",
});

function json(data) {
  return { content: [{ type: "text", text: JSON.stringify(data, null, 2) }] };
}

function errorResult(message) {
  return { isError: true, content: [{ type: "text", text: message }] };
}

server.registerTool(
  "health_check",
  {
    title: "Health check",
    description: "Verifica se o servidor dash-leia está no ar e quantos KPIs estão armazenados.",
    inputSchema: {},
  },
  async () =>
    json({
      status: "ok",
      server: "dash-leia",
      time: new Date().toISOString(),
      kpiCount: listKpis().length,
    })
);

server.registerTool(
  "kpi_create",
  {
    title: "Criar KPI",
    description: "Cria um novo indicador (KPI) no dashboard.",
    inputSchema: {
      name: z.string().min(1).describe("Nome do indicador, ex: 'CAC', 'Taxa de conversão'"),
      value: z.number().describe("Valor numérico do indicador"),
      category: z.string().optional().describe("Categoria, ex: 'aquisição', 'retenção', 'CRM'"),
      unit: z.string().optional().describe("Unidade, ex: 'R$', '%', 'un'"),
      date: z.string().optional().describe("Data no formato YYYY-MM-DD (padrão: hoje)"),
      notes: z.string().optional().describe("Observações"),
    },
  },
  async (args) => json(createKpi(args))
);

server.registerTool(
  "kpi_list",
  {
    title: "Listar KPIs",
    description: "Lista os KPIs armazenados, com filtros opcionais de categoria e período.",
    inputSchema: {
      category: z.string().optional(),
      from: z.string().optional().describe("Data inicial YYYY-MM-DD (inclusive)"),
      to: z.string().optional().describe("Data final YYYY-MM-DD (inclusive)"),
    },
  },
  async (args) => {
    const kpis = listKpis(args);
    return json({ count: kpis.length, kpis });
  }
);

server.registerTool(
  "kpi_update",
  {
    title: "Atualizar KPI",
    description: "Atualiza campos de um KPI existente pelo id.",
    inputSchema: {
      id: z.string(),
      name: z.string().optional(),
      value: z.number().optional(),
      category: z.string().optional(),
      unit: z.string().optional(),
      date: z.string().optional(),
      notes: z.string().optional(),
    },
  },
  async ({ id, ...fields }) => {
    const updated = updateKpi(id, fields);
    if (!updated) return errorResult(`KPI com id "${id}" não encontrado.`);
    return json(updated);
  }
);

server.registerTool(
  "kpi_delete",
  {
    title: "Excluir KPI",
    description: "Remove um KPI pelo id.",
    inputSchema: { id: z.string() },
  },
  async ({ id }) => {
    const deleted = deleteKpi(id);
    if (!deleted) return errorResult(`KPI com id "${id}" não encontrado.`);
    return json({ deleted: true, id });
  }
);

server.registerTool(
  "kpi_summary",
  {
    title: "Resumo dos KPIs",
    description: "Agrega os KPIs (soma, média, mín, máx) por categoria ou no geral.",
    inputSchema: {
      groupBy: z.enum(["category", "none"]).optional().default("category"),
    },
  },
  async ({ groupBy }) => json(summarizeKpis(groupBy))
);

const transport = new StdioServerTransport();
await server.connect(transport);
