# ia.py - Geração de texto de candidatura com a API da Z.ai (GLM-5.3 Flash)
#
# Usa a persona compilada em persona/persona_base.md + as respostas de
# persona/questionario.md como contexto, para que o texto gerado soe como o
# Abílio e não como um modelo genérico.
#
# A API da Z.ai é compatível com OpenAI, então basta um POST com requests —
# sem precisar do SDK da OpenAI.
import os
import re

import requests
from dotenv import load_dotenv

# .env fica na raiz do repositório (webscraping-vagas/.env), um nível acima daqui
_RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
load_dotenv(os.path.join(_RAIZ_REPO, ".env"))

API_URL = "https://api.z.ai/api/paas/v4/chat/completions"
MODELO = os.getenv("ZAI_MODEL", "glm-5.3-flash")
API_KEY = os.getenv("ZAI_API_KEY", "").strip()

TIMEOUT = 60
MAX_TOKENS = 700
TEMPERATURA = 0.6

_DIR_PERSONA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "persona")
ARQUIVO_BASE = os.path.join(_DIR_PERSONA, "persona_base.md")
ARQUIVO_QUESTIONARIO = os.path.join(_DIR_PERSONA, "questionario.md")

# Marcador que o modelo deve usar quando falta informação, em vez de inventar
MARCADOR_LACUNA = "[PREENCHER:"

REGRAS = f"""Você escreve textos de candidatura a vagas de emprego na primeira pessoa, como se fosse o Abílio Gama.

REGRAS OBRIGATÓRIAS:
1. Use SOMENTE fatos presentes no contexto fornecido. Nunca invente experiência, empresa, número, certificação, tempo de uso de tecnologia ou resultado.
2. Se a resposta depender de algo que não está no contexto (pretensão salarial, motivação pessoal, disponibilidade, opinião), escreva o marcador {MARCADOR_LACUNA} descrição do que falta] no lugar. NUNCA preencha com suposição.
3. Não ofereça link de repositório de projeto de cliente — esses repositórios são privados. Só projetos técnicos têm repositório público.
4. Não lidere o texto com a experiência de docência. Ela é experiência anterior e entra só como diferencial de comunicação, se fizer sentido.
5. Tom: direto, primeira pessoa, frases curtas, sempre ancorado em entrega concreta (projeto + tecnologia + resultado). Sem adjetivo vazio, sem "sou apaixonado por", sem emoji, sem linguagem aspiracional do tipo "quero/desejo/sonho".
6. Escreva em português do Brasil, salvo se a vaga estiver claramente em inglês.
7. Não repita o currículo inteiro. Destaque só o que conversa com a vaga em questão.
8. Sem saudação genérica de carta formal, a menos que o contexto peça tom formal."""


def ia_disponivel():
    """A integração só funciona se a chave estiver configurada no .env."""
    return bool(API_KEY)


def _ler(caminho):
    if not os.path.exists(caminho):
        return ""
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def respostas_do_questionario():
    """Extrai só os pares pergunta/resposta já respondidos do questionario.md.

    Perguntas em branco são omitidas do contexto: mandar pergunta sem resposta
    só ensinaria o modelo a preencher lacuna por conta própria."""
    texto = _ler(ARQUIVO_QUESTIONARIO)
    if not texto:
        return [], 0

    # Cada pergunta começa com "**N.N —" e vai até a próxima pergunta (ou o fim).
    # A resposta é o que vem depois da linha "R:", parando em separador/título.
    inicios = [m.start() for m in re.finditer(r"^\*\*\d+\.\d+ —", texto, re.MULTILINE)]

    respondidas = []
    total = len(inicios)

    for i, inicio in enumerate(inicios):
        fim = inicios[i + 1] if i + 1 < len(inicios) else len(texto)
        bloco = texto[inicio:fim]

        partes = re.split(r"^R:", bloco, maxsplit=1, flags=re.MULTILINE)
        if len(partes) < 2:
            continue

        pergunta = re.sub(r"[*\n]+", " ", partes[0]).strip()

        linhas_resposta = []
        for linha in partes[1].splitlines():
            if linha.strip() in ("---", "") and linhas_resposta:
                break
            if linha.strip().startswith(("#", "**", "---")):
                break
            linhas_resposta.append(linha.strip())

        resposta = " ".join(l for l in linhas_resposta if l).strip()

        # "pular" é a forma combinada de dizer que a pergunta não se aplica
        if resposta and resposta.lower() != "pular":
            respondidas.append((pergunta, resposta))

    return respondidas, total


def contexto_persona():
    """Monta o contexto completo: base factual + respostas pessoais já dadas."""
    partes = ["# CONTEXTO — QUEM É O CANDIDATO\n", _ler(ARQUIVO_BASE)]

    respondidas, total = respostas_do_questionario()
    if respondidas:
        partes.append("\n\n# RESPOSTAS PESSOAIS DO CANDIDATO (use o jeito dele de responder)\n")
        for pergunta, resposta in respondidas:
            partes.append(f"\nP: {pergunta}\nR: {resposta}\n")
    else:
        partes.append(
            "\n\n# ATENÇÃO\n"
            "O questionário pessoal ainda não foi respondido. Não há informação sobre "
            "motivação, pretensão salarial, disponibilidade nem preferências. "
            f"Para qualquer coisa que dependa disso, use o marcador {MARCADOR_LACUNA} ...].\n"
        )

    return "".join(partes), len(respondidas), total


def _chamar_api(prompt_usuario, contexto):
    """POST para a API da Z.ai. Devolve o texto gerado ou levanta exceção."""
    resposta = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODELO,
            "temperature": TEMPERATURA,
            "max_tokens": MAX_TOKENS,
            "messages": [
                {"role": "system", "content": f"{REGRAS}\n\n{contexto}"},
                {"role": "user", "content": prompt_usuario},
            ],
        },
        timeout=TIMEOUT,
    )
    resposta.raise_for_status()
    dados = resposta.json()
    return dados["choices"][0]["message"]["content"].strip()


def gerar_pitch(titulo_vaga, empresa, descricao_vaga, limite_caracteres=1200):
    """Gera o texto de apresentação para uma vaga específica."""
    prompt = (
        f"Vaga: {titulo_vaga}\n"
        f"Empresa: {empresa}\n\n"
        f"Descrição publicada pela empresa:\n---\n{descricao_vaga[:6000]}\n---\n\n"
        f"Escreva uma mensagem de candidatura para essa vaga, com no máximo "
        f"{limite_caracteres} caracteres. Conecte os requisitos da vaga aos projetos e "
        f"tecnologias que o candidato realmente tem no contexto. Se a vaga pedir algo que "
        f"ele não tem, não minta nem esconda: não mencione, ou seja honesto sobre o nível."
    )
    return _chamar_api(prompt, contexto_persona()[0])


def responder_pergunta(pergunta, titulo_vaga, descricao_vaga, limite_caracteres=800):
    """Responde uma pergunta aberta de formulário de candidatura."""
    prompt = (
        f"Vaga: {titulo_vaga}\n\n"
        f"Contexto da vaga:\n---\n{descricao_vaga[:4000]}\n---\n\n"
        f"O formulário de candidatura faz esta pergunta:\n\"{pergunta}\"\n\n"
        f"Responda como o candidato responderia, em no máximo {limite_caracteres} "
        f"caracteres. Se a resposta depender de informação pessoal que não está no "
        f"contexto, use o marcador de lacuna em vez de inventar."
    )
    return _chamar_api(prompt, contexto_persona()[0])


def tem_lacuna(texto):
    """Indica se o texto gerado tem marcador de informação faltante."""
    return MARCADOR_LACUNA in texto
