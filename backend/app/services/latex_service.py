"""LaTeX escaping, Jinja2 template rendering, and compilation via local Docker sidecar."""
from __future__ import annotations

import base64
from pathlib import Path

import httpx
from jinja2 import Environment, FileSystemLoader

from app.config import PDFS_DIR, settings
from app.schemas import LetterStructuredOutput, ResumeContent

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"


class LatexCompileError(RuntimeError):
    def __init__(self, message: str, log: str = ""):
        super().__init__(message)
        self.log = log


_LATEX_REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "\u00a0": " ",
    "\u2013": "--",
    "\u2014": "---",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": "``",
    "\u201d": "''",
    "\u2022": "-",
    "\u00b7": r" \textperiodcentered{} ",
}


def escape_latex(value: str | None) -> str:
    """Safely escape arbitrary UTF-8 text for pdflatex without breaking Portuguese accents."""
    if not value:
        return ""
    out: list[str] = []
    for ch in str(value):
        if ch in _LATEX_REPLACEMENTS:
            out.append(_LATEX_REPLACEMENTS[ch])
        elif ord(ch) < 32 and ch not in ("\n", "\t"):
            continue
        else:
            out.append(ch)
    return "".join(out)


def escape_latex_url(url: str | None) -> str:
    """Escape characters that break \\href{url}{label}."""
    if not url:
        return ""
    cleaned = str(url).strip()
    return cleaned.replace("\\", "").replace("%", r"\%").replace("#", r"\#").replace(" ", "%20")


def _build_jinja_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        line_statement_prefix="%%",
        line_comment_prefix="%#",
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
    )
    env.filters["tex"] = escape_latex
    env.filters["texurl"] = escape_latex_url
    return env


_JINJA_ENV = _build_jinja_env()


def render_resume_latex(content: ResumeContent) -> str:
    is_en = content.language == "en"
    labels = {
        "summary": "SUMMARY" if is_en else "RESUMO",
        "experience": "PROFESSIONAL EXPERIENCE" if is_en else "EXPERIÊNCIA PROFISSIONAL",
        "production_projects": "PRODUCTION PROJECTS" if is_en else "PROJETOS EM PRODUÇÃO",
        "technical_projects": "TECHNICAL PROJECTS" if is_en else "PROJETOS TÉCNICOS",
        "education": "EDUCATION" if is_en else "FORMAÇÃO",
        "skills": "TECHNICAL SKILLS" if is_en else "HABILIDADES TÉCNICAS",
        "languages": "LANGUAGES" if is_en else "IDIOMAS",
        "portfolio": "Portfolio" if is_en else "Portfólio",
    }
    tpl = _JINJA_ENV.get_template("resume_ats.tex.j2")
    return tpl.render(r=content, labels=labels, is_en=is_en)


def render_letter_latex(
    letter: LetterStructuredOutput,
    header_name: str,
    header_contact: str,
    job_title: str,
    company: str,
    letter_type: str,
) -> str:
    tpl = _JINJA_ENV.get_template("letter_ats.tex.j2")
    doc_label = (
        ("Recommendation Letter" if letter.language == "en" else "Carta de Recomendação")
        if letter_type == "recommendation_letter"
        else ("Cover Letter" if letter.language == "en" else "Carta de Apresentação")
    )
    return tpl.render(
        letter=letter,
        header_name=header_name,
        header_contact=header_contact,
        job_title=job_title,
        company=company,
        doc_label=doc_label,
    )


async def check_latex_health() -> tuple[bool, str]:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.latex_compiler_url}/health")
            if resp.status_code == 200:
                data = resp.json()
                return True, f"{data.get('engine', 'pdflatex')} pronto ({data.get('version', 'ok')})"
            return False, f"HTTP {resp.status_code}"
    except Exception as exc:
        return False, f"Inacessível em {settings.latex_compiler_url} ({exc})"


async def compile_tex_to_pdf(tex_source: str, output_filename: str, passes: int = 2) -> dict:
    """Compile LaTeX source via sidecar and persist PDF under data/pdfs/."""
    PDFS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        async with httpx.AsyncClient(timeout=settings.latex_timeout_seconds) as client:
            resp = await client.post(
                f"{settings.latex_compiler_url}/compile",
                json={"tex": tex_source, "passes": passes},
            )
    except Exception as exc:
        raise LatexCompileError(
            f"Não foi possível conectar ao serviço LaTeX ({settings.latex_compiler_url}): {exc}"
        ) from exc

    data = resp.json()
    if resp.status_code != 200 or not data.get("ok"):
        raise LatexCompileError(
            data.get("error", "Erro ao compilar LaTeX."),
            log=data.get("log", ""),
        )

    pdf_bytes = base64.b64decode(data["pdf_base64"])
    pdf_path = PDFS_DIR / output_filename
    pdf_path.write_bytes(pdf_bytes)

    extracted_chars = int(data.get("extracted_chars", 0))
    return {
        "pdf_path": str(pdf_path),
        "page_count": int(data.get("page_count", 1)),
        "ats_text_valid": extracted_chars >= 150,
        "extracted_chars": extracted_chars,
        "extracted_text": data.get("extracted_text", ""),
    }
