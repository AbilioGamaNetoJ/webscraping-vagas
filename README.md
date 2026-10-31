# Vagas Bot — Web Scraping e Assistente de Candidatura para Vagas de Desenvolvimento Web

Projeto com dois comandos: um bot de web scraping (`main.py`) que busca automaticamente vagas de **desenvolvimento web (Full Stack, Front-end e Back-end)** em quatro portais de emprego, filtra os resultados de acordo com um perfil técnico definido e salva tudo em um CSV sem duplicatas; e um assistente semi-automático de candidatura (`aplicar.py`) que abre cada vaga encontrada, sugere pontos do currículo e ajuda a preencher o formulário, sempre parando para você revisar e enviar manualmente.

Os filtros de busca são calibrados para o perfil **Full Stack JavaScript/TypeScript** (React, Next.js, Astro, Node.js, PostgreSQL) e para vagas de nível **Júnior** e **Pleno** — vagas Sênior e de Estágio/Trainee são descartadas.

---

## Como funciona

A cada execução, o bot roda o seguinte pipeline:

```
1. Coleta           → raspa as 4 fontes (LinkedIn, Vagas.com.br, Glassdoor, Catho)
2. Filtro de área   → mantém só vagas de dev web; descarta stacks fora do perfil
                      (Java, .NET, PHP, mobile nativo…) e áreas não relacionadas
                      (design, dados, QA, infra, gestão)
3. Nível            → classifica cada vaga: Júnior, Pleno, Sênior,
                      Estágio/Trainee ou Não especificado
4. Filtro de nível  → mantém Júnior, Pleno e Não especificado;
                      descarta Sênior+ e Estágio/Trainee
5. Filtro de local  → Remota: aceita de qualquer lugar
                      Presencial/Híbrida: só em Florianópolis
6. Deduplicação     → ignora vagas já salvas (chave: título + empresa)
7. Saída            → grava as novas vagas em vagas_dev_fullstack.csv
```

Depois da primeira execução, o bot fica agendado e repete o ciclo **a cada 1h30**.

### Fontes de dados

| Fonte | Método | Observação |
|---|---|---|
| LinkedIn | `requests` + BeautifulSoup | Usa o endpoint público de convidado (guest API); mais rápido e estável |
| Vagas.com.br | Playwright (Chromium headless) | Precisa de JavaScript renderizado |
| Glassdoor | Playwright (Chromium headless) | Precisa de JavaScript renderizado |
| Catho | Playwright (Chromium headless) | Precisa de JavaScript renderizado |

Para reduzir bloqueios, o bot usa User-Agents rotativos, delays aleatórios entre requisições e *exponential backoff* em caso de erro 429.

---

## Requisitos

- Python 3.12 (versão usada no projeto; as versões fixadas em `requirements.txt` foram testadas nela)
- Chromium do Playwright (para os três scrapers que usam navegador)

---

## Instalação

Os comandos abaixo criam o ambiente virtual e instalam tudo do zero:

```bash
cd vagas-bot

# 1. Cria e ativa o ambiente virtual
python3 -m venv venv
source venv/bin/activate

# 2. Instala as dependências Python
pip install -r requirements.txt

# 3. Instala o navegador usado pelo Playwright
playwright install chromium
```

> O ambiente virtual (`venv/`) já existe neste projeto. Se for esse o caso, basta ativá-lo com `source venv/bin/activate`.

---

## Uso

Todos os comandos devem ser executados de dentro da pasta `vagas-bot`.

### Rodar o bot

```bash
cd vagas-bot
source venv/bin/activate
python main.py
```

O bot executa uma busca imediatamente e, em seguida, fica em execução contínua repetindo a busca a cada 1h30. Para encerrar, use `Ctrl+C`.

> **Para rodar apenas uma vez:** pressione `Ctrl+C` assim que a primeira busca terminar (a mensagem `⏳ Bot agendado...` indica que a primeira execução foi concluída e o CSV já foi salvo).

### Rodar sem ativar o venv

```bash
cd vagas-bot
./venv/bin/python3 main.py
```

### Testar um scraper isolado

Útil para verificar se um portal mudou o layout e quebrou os seletores:

```bash
cd vagas-bot

# LinkedIn (rápido, não usa navegador)
./venv/bin/python3 -c "from scrapers.linkedin import scrape_linkedin; [print(v['titulo'], '|', v['empresa']) for v in scrape_linkedin(max_pages=1)]"

# Vagas.com.br / Glassdoor / Catho (abrem o Chromium headless)
./venv/bin/python3 -c "from scrapers.vagas_com_br import scrape_vagas_com_br; print(len(scrape_vagas_com_br(max_pages=1)))"
./venv/bin/python3 -c "from scrapers.glassdoor import scrape_glassdoor; print(len(scrape_glassdoor(max_pages=1)))"
./venv/bin/python3 -c "from scrapers.catho import scrape_catho; print(len(scrape_catho(max_pages=1)))"
```

### Ver os resultados

O CSV pode ser aberto em qualquer planilha. Para conferir pelo terminal:

```bash
cd vagas-bot

# Lista título, empresa, nível e modalidade das vagas salvas
./venv/bin/python3 -c "import pandas as pd; print(pd.read_csv('vagas_dev_fullstack.csv')[['titulo','empresa','nivel','modalidade']].to_string())"

# Conta quantas vagas por nível
./venv/bin/python3 -c "import pandas as pd; print(pd.read_csv('vagas_dev_fullstack.csv')['nivel'].value_counts())"
```

### Candidatar-se às vagas encontradas (assistente semi-automático)

```bash
cd vagas-bot
source venv/bin/activate
python aplicar.py
```

Esse comando é **separado** do `main.py` e não mexe em nada — só lê o `vagas_dev_fullstack.csv` já gerado. Para cada vaga pendente (que ainda não foi marcada como enviada/pulada em `candidaturas.csv`), ele:

1. Abre a vaga em uma janela de navegador visível.
2. Mostra no terminal quais pontos do seu currículo combinam com o texto da vaga.
3. Tenta clicar no botão inicial de candidatura da página (ex.: "Candidatar-se"), sem avançar além disso.
4. Se cair num formulário real (não numa tela de login/cadastro), tenta preencher automaticamente nome, e-mail e telefone, e anexa o PDF do currículo — só em campos vazios, nunca em senha.
5. Se cair numa tela de login/cadastro, avisa e espera você entrar manualmente naquela aba (a sessão fica salva para as próximas execuções).
6. Sempre para aí: quem revisa e clica em "enviar" é você. No terminal, você digita `s` (enviada), `p` (pular) ou só aperta Enter (deixar pendente para depois).

#### Geração de texto com IA (GLM-5.3 Flash)

Se a chave da Z.ai estiver configurada, o passo 2 muda: em vez de listar pontos do currículo por palavra-chave, o script gera um **texto de candidatura escrito para aquela vaga** e responde as **perguntas abertas do formulário** (textareas), oferecendo colar cada resposta no campo.

```bash
cp .env.example .env    # na raiz webscraping-vagas/
# preencha ZAI_API_KEY no .env
```

| Variável | Para quê |
|---|---|
| `ZAI_API_KEY` | Chave da Z.ai ([criar aqui](https://z.ai/manage-apikey/apikey-list)) |
| `ZAI_MODEL` | Opcional. Padrão `glm-5.3-flash`; use `glm-5.3` para o modelo maior |

**Sem a chave, nada quebra:** o script avisa e cai no modo estático (pontos do currículo por palavra-chave).

A qualidade do texto depende de dois arquivos em `vagas-bot/persona/`:

- **`persona_base.md`** — base factual já compilada do currículo, portfólio, README do GitHub e auditoria do LinkedIn. Inclui regras anti-invenção (não oferecer repo privado de cliente, não inflar números, não liderar com a docência).
- **`questionario.md`** — 28 perguntas que só você pode responder (motivação, prazo/conflito/crítica, pontos fracos, pretensão salarial, tom preferido). Enquanto estiver em branco, a IA usa só a base factual e insere marcadores `[PREENCHER: ...]` onde falta informação pessoal — **ela não inventa**. O script mostra quantas respostas existem a cada execução.

Os textos gerados são salvos em `vagas-bot/cartas/` (um arquivo por vaga, fora do Git).

**Importante — o LinkedIn é ignorado de propósito.** O LinkedIn proíbe candidaturas automatizadas nos termos de uso e o risco é banimento da conta; vagas com `fonte = LinkedIn` nunca são abertas por esse script. Você aplica manualmente nelas, como sempre fez.

Como o login em Catho/Vagas.com.br/Glassdoor fica salvo por fonte em `vagas-bot/.sessoes/` (perfil de navegador persistente do Playwright), a primeira vez que o script abrir cada portal você provavelmente vai cair num cadastro/login — faça isso uma vez manualmente e as próximas vagas daquela fonte já abrem logadas.

---

## Saída

O arquivo `vagas-bot/vagas_dev_fullstack.csv` é criado na primeira execução e recebe apenas as vagas novas nas execuções seguintes.

| Coluna | Descrição |
|---|---|
| `titulo` | Título da vaga |
| `empresa` | Nome da empresa |
| `localizacao` | Cidade/estado informados na vaga |
| `modalidade` | `Remota`, `Híbrida` ou `Presencial` |
| `data` | Data de publicação (quando a fonte informa) |
| `link` | URL da vaga |
| `fonte` | Portal de origem |
| `nivel` | `Júnior`, `Pleno` ou `Não especificado` |

O CSV é ignorado pelo Git (`.gitignore`), então os resultados ficam apenas na máquina local.

O `aplicar.py` gera outro arquivo, `vagas-bot/candidaturas.csv`, com o histórico de vagas já tratadas:

| Coluna | Descrição |
|---|---|
| `titulo`, `empresa`, `link`, `fonte` | Identificam a vaga (mesmos dados do CSV de vagas) |
| `status` | `enviada`, `pulada` ou `erro_ao_abrir` |
| `data` | Data/hora em que você registrou o status |

---

## Configuração

Praticamente todo o comportamento é ajustável por constantes e parâmetros padrão:

| O que ajustar | Onde |
|---|---|
| Termos que definem vaga relevante | `TERMOS_RELEVANTES` em `main.py` |
| Termos que descartam a vaga | `TERMOS_EXCLUIDOS` em `main.py` |
| Níveis aceitos | `NIVEIS_ACEITOS` em `main.py` |
| Termos de cada nível | `TERMOS_JUNIOR`, `TERMOS_PLENO`, `TERMOS_SENIOR`, `TERMOS_ESTAGIO` em `main.py` |
| Modalidades que exigem estar em Florianópolis | `MODALIDADES_QUE_EXIGEM_PRESENCA` em `main.py` |
| Cidade aceita para vaga presencial/híbrida | `TERMOS_FLORIANOPOLIS` em `main.py` (para aceitar a Grande Florianópolis, acrescente `"são josé"`, `"palhoça"` etc.) |
| Nome do arquivo de saída | `CSV_FILE` em `main.py` |
| Intervalo entre execuções | `schedule.every(90).minutes` no final de `main.py` |
| Palavras-chave de busca do LinkedIn | `KEYWORDS` em `scrapers/linkedin.py` |
| Palavras-chave do Vagas.com.br | `KEYWORDS` em `scrapers/vagas_com_br.py` (o site casa termos de forma frouxa, então variar ajuda) |
| Buscar também vagas home office no Vagas.com.br | `incluir_home_office` em `scrape_vagas_com_br()` |
| Termos que definem Remota/Híbrida | `TERMOS_REMOTO` e `TERMOS_HIBRIDO` em `utils/modalidade.py` (valem para todos os scrapers) |
| Cidade da busca | parâmetro `location` de cada função `scrape_*` |
| Quantidade de páginas por fonte | parâmetro `max_pages` de cada função `scrape_*` |

A busca vem configurada para **Florianópolis, SC**. No Glassdoor, a cidade também depende do parâmetro `locId` da URL (`2425124` = Florianópolis); trocar de cidade lá exige atualizar esse ID.

No `aplicar.py`:

| O que ajustar | Onde |
|---|---|
| Fontes em que o assistente pode atuar (LinkedIn fica sempre fora) | `FONTES_PERMITIDAS` |
| Nome/e-mail/telefone usados no preenchimento automático | `NOME_COMPLETO`, `EMAIL_CONTATO`, `TELEFONE_CONTATO` |
| Caminho do PDF do currículo anexado | `CURRICULO_PDF` |
| Palavras que disparam os pontos de destaque do currículo | `PONTOS_DESTAQUE` |
| Termos que identificam o botão de candidatura | `TERMOS_BOTAO_CANDIDATURA` |
| Termos que identificam tela de login/cadastro (onde o script para e não preenche nada) | `TERMOS_PAGINA_CADASTRO` |

---

## Estrutura do projeto

```
webscraping-vagas/
├── README.md
├── .gitignore                  # ignora venv/, __pycache__/ e os CSVs gerados
├── .env.example                # template das variáveis (o .env real fica fora do Git)
└── vagas-bot/
    ├── main.py                 # orquestrador: pipeline de filtros, CSV e agendamento
    ├── aplicar.py              # assistente semi-automático de candidatura (sem LinkedIn)
    ├── ia.py                   # geração de texto via API da Z.ai (GLM-5.3 Flash)
    ├── requirements.txt        # dependências Python
    ├── persona/
    │   ├── persona_base.md     # base factual compilada (currículo, GitHub, LinkedIn, portfólio)
    │   └── questionario.md     # perguntas pessoais para você responder
    ├── cartas/                 # textos gerados pela IA, um por vaga (fora do Git)
    ├── scrapers/
    │   ├── linkedin.py         # LinkedIn via guest API (requests + BeautifulSoup)
    │   ├── vagas_com_br.py     # Vagas.com.br via Playwright
    │   ├── glassdoor.py        # Glassdoor Brasil via Playwright
    │   └── catho.py            # Catho via Playwright
    ├── utils/
    │   ├── headers.py          # User-Agents rotativos e headers HTTP
    │   ├── delays.py           # delays aleatórios e exponential backoff
    │   ├── modalidade.py       # detecção Remota/Híbrida/Presencial (compartilhada)
    │   └── csv_handler.py      # helper de CSV (não usado: main.py tem o seu próprio)
    ├── .sessoes/               # perfis de navegador do aplicar.py, login salvo por fonte (fora do Git)
    └── venv/                   # ambiente virtual (fora do Git)
```

### Papel de cada parte

- **`main.py`** — ponto de entrada da busca. Concentra as regras de negócio: quais vagas são relevantes (`vaga_relevante`), qual o nível de cada vaga (`detectar_nivel`), a gravação deduplicada do CSV (`salvar_csv`) e o agendamento.
- **`ia.py`** — camada de IA. Monta o contexto (`persona_base.md` + respostas do `questionario.md`), chama a API da Z.ai (compatível com OpenAI, via `requests` — sem SDK extra) e expõe `gerar_pitch()` e `responder_pergunta()`. Perguntas não respondidas do questionário são omitidas do contexto de propósito: mandar pergunta em branco só ensinaria o modelo a preencher lacuna por conta própria.
- **`aplicar.py`** — ponto de entrada da candidatura. Lê o CSV gerado pelo `main.py`, abre cada vaga pendente num navegador visível, sugere pontos do currículo, tenta preencher o formulário quando encontra um de verdade e sempre para para você concluir manualmente. Nunca processa vagas do LinkedIn.
- **`scrapers/`** — um módulo por portal. Cada um expõe uma função `scrape_*()` que devolve uma lista de dicionários no mesmo formato, o que permite ao `main.py` tratar todas as fontes de forma idêntica. Cada scraper também detecta a modalidade (remota/híbrida/presencial) a partir do texto do anúncio.
- **`utils/`** — funções auxiliares compartilhadas de anti-bloqueio (headers e delays).

---

## Limitações conhecidas

- **Os filtros analisam apenas o título da vaga.** Uma vaga com título genérico ("Desenvolvedor Full Stack") passa pelo filtro mesmo que a descrição exija uma stack fora do perfil.
- **O scraper do Catho não extrai `localizacao`.** Todas as vagas do Catho voltam com `localizacao = N/A`. Por isso o filtro de local confia na fonte quando a localização vem vazia — a busca do Catho já é restrita a `florianopolis-sc` pela URL. Corrigir o seletor resolveria na raiz.
- **O Vagas.com.br casa palavras-chave de forma frouxa.** Buscar "programador" em Florianópolis devolve "Estagiário de Educação Física" e "Promotor de Vendas". O filtro de área descarta tudo isso corretamente, mas significa que boa parte do que é baixado dessa fonte é ruído.
- **A busca do LinkedIn ignora o parâmetro de localização.** O endpoint de convidado aceita `location` como texto livre mas não filtra por ele: numa busca por "Florianópolis, Santa Catarina, Brazil" as 30 vagas devolvidas incluíam São Paulo, Salvador, Manaus e Recife, e nenhuma da capital. Quem realmente controla a região é o parâmetro `geoId` (comprovado: trocar o `geoId` muda o conjunto de resultados por completo). Enquanto isso não for corrigido na busca, o filtro de local atua só depois da coleta — funciona, mas descarta a maior parte do que foi baixado.
- **Estado real de cada fonte** (verificado com requisições reais, não por inspeção de código):

  | Fonte | Busca | Candidatura via `aplicar.py` | Diagnóstico |
  |---|---|---|---|
  | LinkedIn | Funciona | Excluída de propósito | Ignora o filtro de cidade (ver item abaixo) |
  | Catho | Funciona | Funciona (botão "Quero me candidatar") | Não extrai `localizacao` nem modalidade |
  | Vagas.com.br | Funciona | Funciona (botão "TENHO INTERESSE NESSA VAGA") | Corrigido: o filtro de cidade é por path (`/vagas-de-<termo>-em-<cidade>`), não pela querystring `?c[]=` que estava no código. Hoje o portal tem pouquíssima vaga de dev em Florianópolis |
  | Glassdoor | **HTTP 403** | Não testável | Bloqueio anti-bot ("Somente humanos"). Não é problema de seletor — o Glassdoor barra navegador automatizado antes de servir a página. Corrigir seletor não resolve |

- **O Catho tem proteção anti-bot** e às vezes dá timeout; repetir a execução geralmente resolve.
- **Não há modo de execução única via CLI.** O `main.py` sempre entra no loop de agendamento após a primeira busca.
- **O `aplicar.py` exige login manual na primeira vez em cada portal.** Sem estar logado com um currículo cadastrado, o botão de candidatura da vaga cai numa tela de criação de conta — o script detecta isso, avisa e não preenche nada sozinho; você precisa logar manualmente uma vez por fonte (a sessão fica salva depois).
- **Vagas que redirecionam para o site da própria empresa ou para um ATS externo (Gupy, Kenoby etc.) não são tratadas de forma especial.** O script tenta clicar no botão de candidatura da página onde a vaga foi encontrada; se isso te levar para outro domínio, o preenchimento automático pode não encontrar campos reconhecíveis — nesse caso, revise e preencha manualmente.
