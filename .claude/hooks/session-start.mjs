#!/usr/bin/env node
// SessionStart hook: injeta .specs/project/STATE.md no contexto de toda sessão do
// Claude Code, para que decisões, bloqueadores e lições não dependam de a IA lembrar
// de ler o arquivo. Node em vez de Python: o projeto já exige Node 22.9+ e o time
// também trabalha no Windows, onde `python3` nem sempre existe.
import { existsSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const raiz = process.env.CLAUDE_PROJECT_DIR || resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
const arquivo = resolve(raiz, ".specs", "project", "STATE.md");

if (existsSync(arquivo)) {
  const conteudo = readFileSync(arquivo, "utf8");
  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "SessionStart",
        additionalContext: "## Memória do projeto (.specs/project/STATE.md)\n\n" + conteudo,
      },
    })
  );
}
