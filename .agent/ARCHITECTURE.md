# Agent Kit — Architecture (Rushfy)

> Kit genérico de agentes, skills e workflows trazido de outro projeto em 2026-12-08 e **curado para a
> Rushfy**. É conhecimento de apoio, não regra do projeto: em qualquer conflito, valem
> [`CLAUDE.md`](../CLAUDE.md), [`GEMINI.md`](../GEMINI.md) e [`.specs/`](../.specs/).
> Inventário com a relevância de cada peça para a Rushfy: [`AGENTS.md`](../AGENTS.md).

## Estrutura

```text
.agent/
├── ARCHITECTURE.md          # este arquivo
├── mcp_config.json          # MCPs sugeridos: context7, chrome-devtools-mcp, tavily (npx, sem segredo)
├── agents/                  # 13 personas especialistas
├── skills/                  # 24 módulos de conhecimento (alguns com scripts Python)
├── workflows/               # 12 comandos /slash
├── rules/antigravity-engine.md   # regras de roteamento do kit (Gemini/Antigravity)
├── scripts/                 # checklist.py, verify_all.py, auto_preview.py, session_manager.py
└── .shared/ui-ux-pro-max/   # base de dados e busca usada pelo workflow /ui-ux-pro-max
```

**Removido na curadoria** (não se aplica a um painel web logado, em Vite, hospedado na Discloud):
agentes `mobile-developer` e `seo-specialist`; skills `app-builder`, `copy-que-vende`,
`geo-fundamentals`, `i18n-localization`, `mobile-design`, `nextjs-react-expert`, `seo-fundamentals`;
`tools/pagespeed-mcp.mjs`. As referências a eles nos demais arquivos foram retiradas, assim como as
menções a um `penetration-tester` que nunca existiu no kit.

## Agents (13)

| Agent | Foco | Skills carregadas |
|---|---|---|
| `orchestrator` | Coordenação de várias frentes | parallel-agents, behavioral-modes, plan-writing, brainstorming, architecture |
| `project-planner` | Descoberta e plano de tarefas | plan-writing, brainstorming |
| `explorer-agent` | Mapeamento do código | architecture, plan-writing, systematic-debugging |
| `backend-specialist` | API, regra de negócio, integrações | nodejs-best-practices, api-patterns, database-design, mcp-builder |
| `database-architect` | Schema, SQL, RLS, migrations | database-design |
| `frontend-specialist` | UI React | web-design-guidelines, tailwind-patterns, frontend-design |
| `security-auditor` | Segurança e OWASP | vulnerability-scanner, api-patterns |
| `debugger` | Causa raiz | systematic-debugging |
| `test-engineer` | Testes e cobertura | testing-patterns, webapp-testing, code-review-checklist |
| `qa-automation-engineer` | E2E e pipelines de teste | webapp-testing, testing-patterns, web-design-guidelines |
| `performance-optimizer` | Bundle, renderização, Web Vitals | performance-profiling |
| `devops-engineer` | Deploy e operação | deployment-procedures, bash-linux |
| `documentation-writer` | Documentação (só quando pedida) | documentation-templates |

Todos carregam `clean-code`; vários carregam `lint-and-validate`.

## Skills (24)

| Grupo | Skills |
|---|---|
| Processo | `brainstorming`, `plan-writing`, `behavioral-modes`, `intelligent-routing`, `parallel-agents`, `architecture`, `clean-code`, `code-review-checklist` |
| Backend e dados | `api-patterns`, `nodejs-best-practices`, `database-design`, `mcp-builder` |
| Frontend | `frontend-design`, `web-design-guidelines`, `tailwind-patterns` (**descreve Tailwind v4**; a Rushfy usa v3 com `tailwind.config.ts` — não migre) |
| Qualidade | `testing-patterns`, `webapp-testing`, `lint-and-validate`, `systematic-debugging`, `performance-profiling` |
| Segurança | `vulnerability-scanner` |
| Operação | `deployment-procedures`, `bash-linux`, `documentation-templates` |

Skills com script: `api-patterns` (`api_validator.py`), `database-design` (`schema_validator.py`),
`frontend-design` (`ux_audit.py`, `accessibility_checker.py`), `lint-and-validate`
(`lint_runner.py`, `type_coverage.py`), `performance-profiling` (`lighthouse_audit.py`),
`testing-patterns` (`test_runner.py`), `vulnerability-scanner` (`security_scan.py`),
`webapp-testing` (`playwright_runner.py`).

## Workflows (12)

| Comando | O que faz |
|---|---|
| `/brainstorm` | Explora opções antes de implementar |
| `/plan` | Gera plano com o `project-planner` (sem código) |
| `/create` | Diálogo para criar algo novo |
| `/enhance` | Evolui funcionalidade existente |
| `/debug` | Investigação sistemática |
| `/test` | Gera e roda testes |
| `/orchestrate` | Várias frentes/agentes |
| `/deploy` | Checklist pré-deploy |
| `/preview` | Sobe/para o servidor de desenvolvimento |
| `/status` | Quadro de progresso |
| `/ui-ux-pro-max` | Busca de estilos/paletas na base `.shared/ui-ux-pro-max` |
| `/caveman` | Modo de resposta comprimida (opcional) |

## Scripts

```bash
python3 .agent/scripts/checklist.py .                               # checagens principais
python3 .agent/scripts/verify_all.py . --url http://127.0.0.1:5174  # tudo + Lighthouse/Playwright
```

Scripts ausentes são pulados. Na Rushfy **não há lint nem testes de frontend**, então o
`lint_runner` e o `test_runner` genéricos podem não encontrar o que procuram. **A verificação que vale
é a do projeto:** `npm run build` e `npm run test:all` ([TESTING.md](../.specs/codebase/TESTING.md)).

## Como usar com a Rushfy

| Preciso de… | Agente | Leia antes |
|---|---|---|
| Rota da API, webhook, integração | `backend-specialist` | `.specs/codebase/API.md`, `CONVENTIONS.md` |
| Migration, RLS, função SQL de dinheiro | `database-architect` | `.specs/codebase/DATABASE.md` |
| Tela do painel | `frontend-specialist` (+ skill `impeccable`) | `DESIGN.md`, `PRODUCT.md` |
| Bug | `debugger` | `.specs/codebase/CONCERNS.md` |
| Teste | `test-engineer` | `.specs/codebase/TESTING.md` |
| Segurança | `security-auditor` (+ `security-threat-model`) | `CONCERNS.md § Security` |
| Deploy | `devops-engineer` | `.specs/codebase/INTEGRATIONS.md § Discloud` |

Os agentes citam padrões que **não existem aqui** (Next.js, Server Components, Prisma, Supabase
client, Vercel, Docker). Ignore-os: a Rushfy é React 18 + Vite, Node `node:http`, SQL puro e
Discloud ([STACK.md](../.specs/codebase/STACK.md)).
