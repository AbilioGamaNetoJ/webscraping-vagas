# Persona — Base factual (Abílio Gama)

> Este arquivo é compilado automaticamente a partir de documentos já existentes
> (currículo, portfólio, auditoria de LinkedIn, README do GitHub). Ele forma,
> junto com `questionario.md` (respostas pessoais/comportamentais), o contexto
> que será passado para a IA (GLM-5.3) gerar textos de candidatura.
>
> Fontes usadas: `CURRICULO_LINKEDIN/Criacao_Curriculo/curriculo_abilio_gama.md`,
> `CURRICULO_LINKEDIN/Analise_Github/README.md`,
> `CURRICULO_LINKEDIN/Analise_Linkedin/auditoria-linkedin-abilio-gama.md`,
> `CURRICULO_LINKEDIN/portifolio-dev-clt/src/pages/[lang]/sobre.astro`.
>
> Atualize este arquivo manualmente quando currículo/portfólio mudarem — ele
> não é regenerado sozinho.

---

## Identidade

- **Nome:** Abílio Gama Neto Junior
- **Localização:** Florianópolis, SC — aberto a remoto
- **Posicionamento oficial:** Desenvolvedor Full Stack (não usar mais "Front-end" nem liderar com "Professor")
- **Headline de referência:** "Desenvolvedor Full Stack | Node.js, React, Next.js e TypeScript | Sistemas web em produção"
- **Contato:** abiliogamadev@gmail.com · +55 48 98874-3897 · github.com/AbilioGamaNetoJ · linkedin.com/in/abilio-gama-neto-junior-467965286
- **Portfólio para vagas/equipes:** https://www.portfolio.abiliogama.dev/pt/
- **Portfólio de serviços (clientes):** https://www.abiliogama.dev/pt/
- **Formação:** Análise e Desenvolvimento de Sistemas — UniSENAI, Florianópolis (concluído jun/2025); Técnico em Desenvolvimento de Sistemas — SENAI/SC (2021–2022)
- **Empresa própria (ME):** Abílio Gama Neto Junior Dev Ltda, ativa desde jan/2026, CNAE 6201-5/01 (desenvolvimento de programas sob encomenda). Mencionar só quando fizer sentido (ex.: vagas PJ) — ver `questionario.md` sobre quando NÃO citar isso.

## Narrativa de carreira (ordem cronológica)

1. **2021–2022** — Técnico em Desenvolvimento de Sistemas, SENAI/SC (Projeto Codificando o Futuro).
2. **Abr/2024 – Jul/2026** — Professor de Programação e Robótica (Escola Expressão Viva), Ensino Fundamental II: lógica de programação em Python, robótica com LEGO MINDSTORMS EV3 e Arduino. Traduzia conceitos técnicos complexos para linguagem acessível — habilidade reaproveitada hoje com clientes não técnicos.
3. **Jun/2025** — Conclusão do curso de Análise e Desenvolvimento de Sistemas (UniSENAI).
4. **Out/2023 – atual** — Desenvolvedor Full Stack, Freelancer/Autônomo em Florianópolis. Ciclo completo por projeto: requisitos → interface → backend → banco de dados → deploy → suporte pós-entrega, com contato direto com o cliente.
5. **Jan/2026** — Formalização da atuação via ME (Abílio Gama Neto Junior Dev Ltda).

**Enquadramento importante:** a docência não é o que abre a conversa — é experiência anterior que explica a facilidade de comunicação com público não técnico. Quem abre a conversa é "Desenvolvedor Full Stack".

## Stack técnica

- **Frontend:** JavaScript, TypeScript, React 19, Next.js (15/16), Astro, HTML, CSS, Tailwind CSS, shadcn/ui, Framer Motion
- **Backend:** Node.js, Python, FastAPI, APIs REST
- **Dados:** PostgreSQL, Supabase, Neon, Drizzle ORM, Directus (CMS), SQLAlchemy
- **Testes:** Vitest, Playwright (unitários e E2E, incluindo testes de segurança)
- **Auth/Segurança:** Clerk, RBAC, RLS (Row Level Security)
- **Pagamentos:** Asaas (PIX e cartão)
- **Mobile:** React Native com Expo (conhecimento introdutório)
- **Infra/Entrega:** Git, GitHub, Vercel, Cloudflare Workers, Docker, CI/CD básico, Bun, Deno
- **Práticas aplicadas:** SEO técnico/local, GEO (otimização para sistemas de IA), dados estruturados em JSON-LD, Open Graph, PWA, i18n

## Projetos — entregas para clientes (em produção)

Repositórios privados (são projetos de clientes pagantes — ver nota em "Limites e cuidados").

- **ArtAço Sustentável** (artacosustentavel.com.br) — catálogo digital de acessórios em aço inox 316L. Next.js 15, React 19, TypeScript, Tailwind. CMS Directus numa VPS (cliente atualiza produtos sem redeploy). Carrinho persistente com Zustand, pedido finalizado via WhatsApp (sem gateway de pagamento).
- **Sabor Ilhéu** (saborilheurestaurante.com.br) — landing page de restaurante. Next.js 16, React 19, TypeScript, SSG. Cardápio por categoria, avaliações, mapa, reservas via WhatsApp. SEO local e GEO com JSON-LD.
- **Nando Studio Barbearia** (barbearianandostudio.com) — landing page com Next.js, React, TypeScript, shadcn/ui, Framer Motion. i18n pt/es. SEO local, JSON-LD, agendamento via WhatsApp.
- **Centro Estético Patrícia Back** (centroesteticopatriciaback.com.br) — site institucional, Next.js 16, React 19, TypeScript, 17 páginas estáticas de serviço, SEO por página, JSON-LD, Open Graph, agendamento via WhatsApp.

## Projetos técnicos (portfólio público, código aberto)

- **Rei do Picadão — Sistema de Delivery** ([demo](https://restaurante-rei-picadao.vercel.app) · [repo](https://github.com/AbilioGamaNetoJ/restaurante-rei-picadao)) — projeto para um restaurante real que não foi ao ar por decisão do cliente (encerrou a iniciativa), reaproveitado como prova técnica. Next.js 16, React 19, TypeScript, PostgreSQL (Neon + Drizzle). Checkout PIX/cartão via Asaas, PWA, painel administrativo, autenticação com Clerk e RBAC. **64 testes unitários (Vitest)** + testes E2E de segurança (Playwright). Corrigiu **133 apontamentos do SonarCloud** (20 vulnerabilidades, 5 bugs, 108 code smells), eliminando vulnerabilidades/bugs e mantendo nota A em segurança, confiabilidade e manutenibilidade.
- **Dashboard Administrativo** ([demo](https://dashboard-administrativo-three.vercel.app/) · [repo](https://github.com/AbilioGamaNetoJ/Dashboard-Administrativo)) — gestão de funcionários, estoque, vendas, finanças e metas. React 19, Vite, Supabase, PostgreSQL, Deno. Autenticação e RBAC, RLS, triggers de banco, testes com Vitest.
- **Biblioteca — Tracker de Leitura** ([repo](https://github.com/AbilioGamaNetoJ/sistema-biblioteca)) — PWA mobile-first para organizar leituras, metas e PDFs privados. Next.js 16, TypeScript, Supabase, PostgreSQL, Cloudflare Workers. Autenticação, RLS, storage de arquivos, busca via Google Books API.
- **Prospector de Negócios Locais** ([repo](https://github.com/AbilioGamaNetoJ/leads-webscrapping-maps)) — ferramenta de prospecção B2B por região/segmento, identifica negócios sem site. Python, FastAPI, SQLAlchemy, PostgreSQL (Neon), Clerk, PWA. Integra Google Places e Geocoding APIs.
- Outros repositórios secundários: Orquestrador de CLIs (Python, multi-agente), Chatbot SENAI (React, Node, Prisma, PostgreSQL — projeto aplicado no UniSENAI), kit de documentação/skills para agentes de IA.

## Tom de voz (extraído de textos já publicados em primeira pessoa)

Referência real de como Abílio já se descreve publicamente (portfólio, "Sobre"):

> "Atuo como desenvolvedor Full Stack freelancer. Desenvolvo e mantenho sites em produção para pequenas empresas locais, aplicando SEO local, GEO e dados estruturados para melhorar a presença desses negócios nas buscas e em sistemas de IA. Acompanho cada etapa, do levantamento de requisitos ao desenvolvimento, à validação, à publicação e ao suporte após a entrega."
>
> "Também construo sistemas web com autenticação, pagamentos, controle de acesso e dashboards. [...] antes de me dedicar integralmente ao software, ensinei programação para alunos do Ensino Fundamental II. Essa experiência reforçou minha comunicação com clientes não técnicos e meu cuidado com a documentação."

**Características do tom:** direto, sem adjetivos vazios, frases curtas, sempre ancoradas em entrega concreta (projeto nomeado + tecnologia + resultado), primeira pessoa, sem gírias, sem emojis no corpo do texto. Evita linguagem "aspiracional" (early draft do LinkedIn foi reescrito exatamente por pecar nisso: "quero", "desejo", sem prova).

## Limites e cuidados (o que a IA NUNCA deve inventar ou expor sem necessidade)

1. **Repositórios de clientes são privados.** Nunca oferecer um link de código para ArtAço Sustentável, Sabor Ilhéu, Nando Studio ou PatriciaH Back — só o link do site publicado. Quem pode ter link de repositório é só os projetos técnicos (Rei do Picadão, Dashboard Administrativo, Biblioteca, Prospector de Negócios Locais).
2. **Não inflar números.** Os únicos números com fonte confirmada são: 64 testes unitários e 133 apontamentos do SonarCloud (Rei do Picadão), 17 páginas estáticas (PatriciaH Back). Não generalizar esses números para outros projetos.
3. **Não atribuir tecnologia ao projeto errado.** Os sites de cliente listados acima são todos Next.js — **Astro não está atribuído a nenhum deles** (Astro aparece na stack geral e é o que roda nos portfólios próprios). Sabor Ilhéu é Next.js 16 com SSG, não Astro.
4. **CNPJ/razão social da ME** só deve aparecer se a vaga for PJ e pedir explicitamente dado de empresa — ver decisão em `questionario.md`.
5. **A docência é experiência anterior, não o pitch principal.** Usar como diferencial de comunicação, nunca como título/cargo de abertura.
6. Perguntas sobre motivação pessoal, pretensão salarial, disponibilidade e preferências (CLT/PJ/remoto) **não têm resposta aqui** — estão em `questionario.md`. Se a IA for gerar uma resposta que dependa disso e o questionário ainda não tiver a resposta, ela deve sinalizar a lacuna em vez de inventar.
