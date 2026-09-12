import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import path from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const serverPath = path.join(__dirname, "..", "index.js");

async function callTool(client, name, args = {}) {
  const result = await client.callTool({ name, arguments: args });
  if (result.isError) {
    throw new Error(`tool ${name} returned error: ${result.content[0]?.text}`);
  }
  return JSON.parse(result.content[0].text);
}

async function main() {
  const transport = new StdioClientTransport({
    command: "node",
    args: [serverPath],
  });
  const client = new Client({ name: "smoke-test-client", version: "1.0.0" });
  await client.connect(transport);

  const tools = await client.listTools();
  const toolNames = tools.tools.map((t) => t.name).sort();
  assert.deepEqual(
    toolNames,
    ["health_check", "kpi_create", "kpi_delete", "kpi_list", "kpi_summary", "kpi_update"].sort()
  );
  console.log("✔ tools/list retornou as 6 ferramentas esperadas");

  const health = await callTool(client, "health_check");
  assert.equal(health.status, "ok");
  console.log("✔ health_check ok:", health);

  const created = await callTool(client, "kpi_create", {
    name: "CAC",
    value: 120.5,
    category: "aquisição",
    unit: "R$",
  });
  assert.ok(created.id);
  console.log("✔ kpi_create ok:", created.id);

  const created2 = await callTool(client, "kpi_create", {
    name: "Taxa de conversão",
    value: 3.2,
    category: "aquisição",
    unit: "%",
  });

  const listed = await callTool(client, "kpi_list", { category: "aquisição" });
  assert.equal(listed.count, 2);
  console.log("✔ kpi_list filtrou por categoria:", listed.count);

  const updated = await callTool(client, "kpi_update", { id: created.id, value: 999 });
  assert.equal(updated.value, 999);
  console.log("✔ kpi_update ok");

  const summary = await callTool(client, "kpi_summary", { groupBy: "category" });
  assert.ok(summary.some((g) => g.group === "aquisição" && g.count === 2));
  console.log("✔ kpi_summary ok:", summary);

  const notFound = await client.callTool({ name: "kpi_update", arguments: { id: "does-not-exist" } });
  assert.equal(notFound.isError, true);
  console.log("✔ kpi_update com id inválido retorna isError");

  const del1 = await callTool(client, "kpi_delete", { id: created.id });
  assert.equal(del1.deleted, true);
  const del2 = await callTool(client, "kpi_delete", { id: created2.id });
  assert.equal(del2.deleted, true);
  console.log("✔ kpi_delete limpou os dados de teste");

  await client.close();
  console.log("\nTodos os testes de fumaça passaram.");
}

main().catch((err) => {
  console.error("Smoke test falhou:", err);
  process.exit(1);
});
