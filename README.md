# Vagas Hub — Web Scraping, Currículos ATS em LaTeX e Cartas com IA

Aplicação web **100% local** para buscar vagas de desenvolvimento em múltiplos portais, filtrar e gerenciar candidaturas em banco **PostgreSQL**, manter sua **base de conhecimento** (currículos, persona, questionário e anexos PDF/DOCX/MD/TXT) e gerar **currículos personalizados otimizados para ATS em LaTeX (`.tex` → `.pdf`)** e **cartas de apresentação/recomendação** com loop de revisão por feedback.

---

## Arquitetura

- **Docker Compose (`docker-compose.yml`):**
  - `postgres` (`postgres:16-alpine` em `127.0.0.1:5432`) com volume persistente `pgdata`
  - `latex-compiler` (TeX Live + `pdflatex -no-shell-escape` + `glyphtounicode` + `poppler-utils` em `127.0.0.1:8085`)
- **Backend (`backend/`):** Python 3.12 + FastAPI + SQLAlchemy 2.0 + Alembic + Playwright (`127.0.0.1:8010`)
- **Frontend (`frontend/`):** React 19 + TypeScript + Vite + Tailwind CSS v4 + TanStack Query + Sonner (`http://localhost:5173`)
- **IA (Assinaturas Locais + Fallback):**
  - `claude` CLI (sua assinatura do **Claude Code**, sem custo extra por token)
  - `codex` CLI (sua assinatura da **OpenAI**, sem custo extra por token)
  - Fallbacks opcionais via API key no `.env` (`ZAI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`)

---

## Como rodar localmente

```bash
# 1. Configure variáveis opcionais (se quiser alterar portas ou fallbacks de API)
cp .env.example .env

# 2. Suba tudo (Postgres + LaTeX no Docker, migrations, Backend e Frontend)
./scripts/dev.sh
```

Acesse **`http://localhost:5173`** no navegador.

---

## Funcionalidades principais

1. **Web Scraping com Filtros Pré-Coleta & Tempo Real (SSE):**
   - Escolha quais portais rodar (`LinkedIn`, `Sólides`, `Vagas.com.br`, `Catho`, `Indeed`, `Glassdoor`), palavras-chave, cidade, páginas, níveis, modalidades e termos incluídos/excluídos.
   - Salve e reutilize **presets de filtros** e acompanhe o progresso ao vivo no console com opção de cancelamento.
   - Sem geração de Excel/CSV: todas as vagas deduplicadas vão direto para o **PostgreSQL** e aparecem na tabela filtrável por colunas.
2. **Base de Conhecimento Editável + Seleção Inteligente por Vaga:**
   - Pré-carregada com sua persona, currículos PT/EN, questionário (perguntas sem resposta são omitidas automaticamente do prompt) e regras anti-invenção/ATS.
   - Anexe arquivos `.pdf`, `.docx`, `.md` ou `.txt` (extração automática de texto), ative/desative cada documento no contexto da IA e visualize o prompt consolidado.
   - **Seleção automática por vaga (`/api/knowledge/recommend/{job_id}`):** detecta automaticamente o perfil (**Dev** vs. **Docência/Professor**) e o idioma (**PT-BR** vs. **EN**) da vaga para priorizar o currículo base correspondente (e incluir o currículo de professor apenas em vagas de docência), com opção de sobrescrever manualmente quais documentos enviar diretamente no estúdio da vaga.
3. **Estúdio de Currículo ATS em LaTeX (`.tex` → `.pdf`):**
   - Gera currículo de coluna única otimizado para parsers ATS (`glyphtounicode`, `cmap`, UTF-8 PT-BR/EN, links clicáveis), versionado (`v1`, `v2`...) por vaga e exportado com o nome padronizado **`abiliogama_curriculo.pdf`** / **`abiliogama_curriculo.tex`**.
   - Mostra preview inline do PDF, contagem de páginas, validação de leitura ATS, palavras-chave casadas e requisitos fora da base (sem inventar).
   - **Pedir para Refazer:** descreva o que ficou errado (ex.: "enxugue para 1 página", "destaque PostgreSQL e Docker") e gere uma nova versão revisada.
   - **Editor LaTeX direto:** edite o `.tex` manualmente e recompile o PDF em ~1s sem chamar a IA, ou baixe o `.tex` para o Overleaf.
4. **Cartas de Apresentação (1ª pessoa) e Recomendação (3ª pessoa):**
   - Gere com instruções personalizadas, edite o texto diretamente, peça revisão incremental, copie ou baixe em PDF compilado em LaTeX com nomes padronizados (**`abiliogama_carta_apresentacao.pdf`** e **`abiliogama_carta_recomendacao.pdf`**).
5. **Aparência, Temas, Paletas & Micro-interações:**
   - **3 modos de exibição:** **Claro** (Sol), **Semi-escuro** (Montanha) e **Escuro** (Lua), com seletor rápido na barra lateral e estúdio completo em **Aparência & Sistema**.
   - **10 paletas de cores:** Roxo Ametista, Verde Esmeralda, Azul Índigo, Azul Oceano, Turquesa Mineral, Rosa Coral, Âmbar Dourado, Laranja Terracota, Orquídea Fúcsia e Grafite Neutro — com contraste calibrado para todos os modos.
   - **4 fontes alternáveis:** Plus Jakarta Sans, DM Sans, Outfit e Bricolage Grotesque + Instrument Sans (persistidas em `localStorage` sem flash inicial).
   - **Feedback visual contínuo:** hovers táteis em botões e filtros, skeletons animados, barras de progresso em uploads/salvamentos/gerações e confirmação animada de salvamento.

---

## Testes automatizados

```bash
# Backend (filtros, extração PDF/DOCX, providers IA, compilação real LaTeX no Docker)
cd backend && .venv/bin/pytest -v

# Frontend (TypeScript + build de produção)
cd frontend && npx tsc --noEmit && npm run build
```
