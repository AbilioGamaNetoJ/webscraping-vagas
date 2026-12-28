"""Background scrape runner with live SSE log streaming, cancellation, and PostgreSQL persistence."""
from __future__ import annotations

import asyncio
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models import Job, ScrapeRun
from app.schemas import ScrapeFilters
from app.scrapers.catho import scrape_catho
from app.scrapers.filters import apply_filters, build_dedup_key
from app.scrapers.glassdoor import scrape_glassdoor
from app.scrapers.indeed import scrape_indeed
from app.scrapers.linkedin import scrape_linkedin
from app.scrapers.solides import scrape_solides
from app.scrapers.vagas_com_br import scrape_vagas_com_br


class ScrapeRunState:
    def __init__(self, run_id: uuid.UUID):
        self.run_id = run_id
        self.cancel_event = threading.Event()
        self.lock = threading.Lock()
        self.events: list[dict] = []
        self.done = False
        self.subscribers: list[tuple[asyncio.AbstractEventLoop, asyncio.Queue]] = []

    def emit(self, event_type: str, data: dict) -> None:
        payload = {
            "event": event_type,
            "data": data,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        with self.lock:
            self.events.append(payload)
            subs = list(self.subscribers)
        for loop, queue in subs:
            loop.call_soon_threadsafe(queue.put_nowait, payload)

    def mark_done(self) -> None:
        with self.lock:
            self.done = True
            subs = list(self.subscribers)
        for loop, queue in subs:
            loop.call_soon_threadsafe(queue.put_nowait, None)

    def subscribe(self, loop: asyncio.AbstractEventLoop) -> tuple[list[dict], asyncio.Queue, bool]:
        queue: asyncio.Queue = asyncio.Queue()
        with self.lock:
            backlog = list(self.events)
            done = self.done
            if not done:
                self.subscribers.append((loop, queue))
        return backlog, queue, done

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        with self.lock:
            self.subscribers = [(lp, q) for lp, q in self.subscribers if q is not queue]


class ScrapeManager:
    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="scraper")
        self._lock = threading.Lock()
        self._states: dict[uuid.UUID, ScrapeRunState] = {}
        self._active_run_id: uuid.UUID | None = None

    def get_active_run_id(self) -> uuid.UUID | None:
        with self._lock:
            return self._active_run_id

    def get_state(self, run_id: uuid.UUID) -> ScrapeRunState | None:
        with self._lock:
            return self._states.get(run_id)

    def cancel(self, run_id: uuid.UUID) -> bool:
        state = self.get_state(run_id)
        if not state or state.done:
            return False
        state.cancel_event.set()
        state.emit("log", {"message": "Cancelamento solicitado pelo usuário..."})
        return True

    def start(self, filters: ScrapeFilters) -> ScrapeRun:
        with self._lock:
            if self._active_run_id is not None:
                active_state = self._states.get(self._active_run_id)
                if active_state and not active_state.done:
                    raise RuntimeError("Já existe uma coleta em andamento. Aguarde ou cancele antes de iniciar outra.")

        db = SessionLocal()
        try:
            run = ScrapeRun(
                status="running",
                filters_json=filters.model_dump(),
                source_stats_json={},
                logs_text="",
            )
            db.add(run)
            db.commit()
            db.refresh(run)
            run_id = run.id
        finally:
            db.close()

        state = ScrapeRunState(run_id)
        with self._lock:
            self._states[run_id] = state
            self._active_run_id = run_id

        self._executor.submit(self._execute, run_id, filters, state)
        return run

    def _execute(self, run_id: uuid.UUID, filters: ScrapeFilters, state: ScrapeRunState) -> None:
        logs: list[str] = []
        source_stats: dict[str, dict] = {}
        all_raw: list[dict] = []

        def on_log(msg: str) -> None:
            stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
            line = f"[{stamp}] {msg}"
            logs.append(line)
            state.emit("log", {"message": line})

        on_log(f"Iniciando coleta em {len(filters.sources)} fonte(s): {', '.join(filters.sources)}")

        runners = {
            "LinkedIn": lambda: scrape_linkedin(
                keywords=filters.keywords,
                location=filters.location,
                max_pages=filters.max_pages,
                on_log=on_log,
                cancel_event=state.cancel_event,
            ),
            "Vagas.com.br": lambda: scrape_vagas_com_br(
                keywords=filters.keywords,
                location=filters.location,
                max_pages=filters.max_pages,
                incluir_home_office=filters.include_home_office,
                on_log=on_log,
                cancel_event=state.cancel_event,
            ),
            "Glassdoor": lambda: scrape_glassdoor(
                keywords=filters.keywords,
                location=filters.location,
                max_pages=filters.max_pages,
                on_log=on_log,
                cancel_event=state.cancel_event,
            ),
            "Catho": lambda: scrape_catho(
                keywords=filters.keywords,
                location=filters.location,
                max_pages=filters.max_pages,
                on_log=on_log,
                cancel_event=state.cancel_event,
            ),
            "Indeed": lambda: scrape_indeed(
                keywords=filters.keywords,
                location=filters.location,
                max_pages=filters.max_pages,
                on_log=on_log,
                cancel_event=state.cancel_event,
            ),
            "Sólides": lambda: scrape_solides(
                keywords=filters.keywords,
                location=filters.location,
                max_pages=filters.max_pages,
                on_log=on_log,
                cancel_event=state.cancel_event,
            ),
        }

        error_message: str | None = None
        try:
            for source in filters.sources:
                if state.cancel_event.is_set():
                    on_log("Coleta interrompida por cancelamento.")
                    break
                fn = runners.get(source)
                if not fn:
                    continue
                state.emit("source_start", {"source": source})
                try:
                    found = fn()
                    all_raw.extend(found)
                    source_stats[source] = {"found": len(found), "status": "ok"}
                    state.emit("source_done", {"source": source, "found": len(found), "status": "ok"})
                except Exception as exc:
                    on_log(f"[{source}] Falhou: {exc}")
                    source_stats[source] = {"found": 0, "status": "error", "error": str(exc)}
                    state.emit("source_done", {"source": source, "found": 0, "status": "error"})

            filtered_jobs, filter_stats = apply_filters(all_raw, filters)
            on_log(
                f"Filtros aplicados: {len(filtered_jobs)} de {len(all_raw)} vagas mantidas "
                f"(área -{filter_stats['discarded_area']}, nível -{filter_stats['discarded_level']}, "
                f"modalidade -{filter_stats['discarded_modality']}, local -{filter_stats['discarded_location']})."
            )

            new_saved = 0
            duplicates_in_batch = 0
            already_in_db = 0
            unique_after_filters = 0
            db = SessionLocal()
            try:
                seen_keys: set[str] = set()
                for job in filtered_jobs:
                    dedup_key = build_dedup_key(job.get("titulo", ""), job.get("empresa", ""))
                    if not dedup_key:
                        continue
                    if dedup_key in seen_keys:
                        duplicates_in_batch += 1
                        continue
                    seen_keys.add(dedup_key)

                    stmt = (
                        pg_insert(Job)
                        .values(
                            id=uuid.uuid4(),
                            dedup_key=dedup_key,
                            title=job.get("titulo", "")[:300],
                            company=(job.get("empresa") or "N/A")[:200],
                            location=(job.get("localizacao") or "N/A")[:200],
                            modality=(job.get("modalidade") or "Presencial")[:32],
                            level=(job.get("nivel") or "Não especificado")[:48],
                            source=(job.get("fonte") or "Manual")[:48],
                            published_at_raw=(job.get("data") or "N/A")[:100],
                            link=job.get("link") or "",
                            scrape_run_id=run_id,
                        )
                        .on_conflict_do_nothing(index_elements=["dedup_key"])
                        .returning(Job.id)
                    )
                    res = db.execute(stmt)
                    if res.scalar_one_or_none() is not None:
                        new_saved += 1
                    else:
                        already_in_db += 1

                unique_after_filters = len(seen_keys)
                on_log(
                    f"Deduplicação e persistência: {unique_after_filters} única(s) de {len(filtered_jobs)} após filtro "
                    f"(-{duplicates_in_batch} duplicata(s) na coleta, {already_in_db} já existente(s) no banco) "
                    f"→ +{new_saved} nova(s) vaga(s) salva(s)."
                )

                final_status = "cancelled" if state.cancel_event.is_set() else "completed"
                run = db.get(ScrapeRun, run_id)
                if run:
                    run.status = final_status
                    run.total_found = len(all_raw)
                    run.total_after_filters = unique_after_filters
                    run.total_new_saved = new_saved
                    run.source_stats_json = source_stats
                    run.logs_text = "\n".join(logs)
                    run.finished_at = datetime.now(timezone.utc)
                db.commit()
            finally:
                db.close()

            state.emit(
                "complete",
                {
                    "status": "cancelled" if state.cancel_event.is_set() else "completed",
                    "total_found": len(all_raw),
                    "total_after_filters": unique_after_filters,
                    "total_new_saved": new_saved,
                    "source_stats": source_stats,
                },
            )
        except Exception as exc:
            error_message = str(exc)
            on_log(f"Erro fatal na coleta: {error_message}")
            db = SessionLocal()
            try:
                run = db.get(ScrapeRun, run_id)
                if run:
                    run.status = "failed"
                    run.error_message = error_message
                    run.source_stats_json = source_stats
                    run.logs_text = "\n".join(logs)
                    run.finished_at = datetime.now(timezone.utc)
                db.commit()
            finally:
                db.close()
            state.emit("error", {"error": error_message})
        finally:
            state.mark_done()
            with self._lock:
                if self._active_run_id == run_id:
                    self._active_run_id = None


def format_sse(payload: dict) -> str:
    return f"event: {payload['event']}\ndata: {json.dumps(payload['data'], ensure_ascii=False)}\n\n"


scrape_manager = ScrapeManager()
