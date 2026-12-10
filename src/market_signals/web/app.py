"""Aplicação web interna (FastAPI + templates Jinja2 no servidor; ADR-005).

Regras transversais:
- escuta só em loopback por padrão (RN-036); se exposta, registra aviso e mostra faixa em todas
  as telas; sem exposição, recusa clientes fora do loopback e cabeçalho Host estranho
  (proteção contra DNS rebinding);
- toda tela mostra PRELIMINAR (RN-050), aviso de risco (RN-030) e a última atualização de dados;
- a interface não calcula métricas (RN-037): só lê o que os jobs gravaram.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from market_signals import __version__
from market_signals.logging_setup import get_logger
from market_signals.universe import Universe, default_universe
from market_signals.web import formatting, texts
from market_signals.web.read_model import MarketReader
from market_signals.web.sections import SECTIONS, SECTIONS_BY_SLUG, Section

WEB_DIR = Path(__file__).resolve().parent
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
_LOOPBACK_CLIENTS = frozenset({"127.0.0.1", "::1"})
_LOOPBACK_HOST_HEADERS = frozenset({"127.0.0.1", "localhost", "[::1]"})
SECURITY_HEADERS = {
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
}


@dataclass(frozen=True)
class WebConfig:
    host: str = "127.0.0.1"
    port: int = 8000
    # Nomes aceitos no cabeçalho Host quando exposta na rede (contra DNS rebinding).
    allowed_hosts: tuple[str, ...] = ()

    def accepted_host_headers(self) -> frozenset[str]:
        extra = {h.lower() for h in self.allowed_hosts}
        if self.exposed and self.host not in {"0.0.0.0", "::"}:  # noqa: S104 - só comparação
            extra.add(self.host.lower())
        return _LOOPBACK_HOST_HEADERS | extra

    @property
    def exposed(self) -> bool:
        return self.host not in LOOPBACK_HOSTS


def _host_without_port(host_header: str) -> str:
    if host_header.startswith("["):
        return host_header.split("]", 1)[0] + "]"
    return host_header.rsplit(":", 1)[0] if host_header.count(":") == 1 else host_header


def build_templates() -> Jinja2Templates:
    templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
    env = templates.env
    env.globals.update(
        sections=SECTIONS,
        texts=texts,
        app_version=__version__,
    )
    env.filters.update(
        price=formatting.format_price,
        integer=formatting.format_integer,
        percent=formatting.format_percent,
        date_br=formatting.format_date,
        datetime_br=formatting.format_datetime,
        duration=formatting.format_duration_ms,
    )
    return templates


def create_app(
    config: WebConfig, reader: MarketReader, universe: Universe | None = None
) -> FastAPI:
    from market_signals.web import pages

    universe = universe or default_universe()
    log = get_logger("market_signals.web")
    app = FastAPI(title="Sinais — interface interna", docs_url=None, redoc_url=None)
    app.state.config = config
    app.state.reader = reader
    app.state.universe = universe
    templates = build_templates()
    app.state.templates = templates
    app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")

    if config.exposed:
        log.warning(
            "web_exposed_on_network",
            host=config.host,
            reason="interface sem autenticação acessível fora do loopback (RN-036)",
        )

    accepted_hosts = config.accepted_host_headers()

    @app.middleware("http")
    async def loopback_only(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        client = request.client.host if request.client else ""
        host = _host_without_port(request.headers.get("host", "")).lower()
        if not config.exposed and client not in _LOOPBACK_CLIENTS:
            return PlainTextResponse("Acesso permitido só a partir desta máquina.", 403)
        # Host validado também no modo exposto (achado 15 do parecer M1A).
        if host not in accepted_hosts:
            return PlainTextResponse("Endereço de acesso não reconhecido.", 400)
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        return RedirectResponse("/ativos", status_code=307)

    @app.get("/interno/componentes", response_class=HTMLResponse)
    def components_guide(request: Request) -> Response:
        return render(request, "components_guide.html", None, {})

    @app.get("/sobre", response_class=HTMLResponse)
    def about(request: Request) -> Response:
        return render(request, "about.html", None, {"sources": list(universe.sources.values())})

    implemented = pages.register(app)
    add_under_construction_routes(app, [s.slug for s in SECTIONS if s.slug not in implemented])
    return app


def render(
    request: Request, template: str, section: Section | None, context: dict[str, Any]
) -> Response:
    app = request.app
    reader: MarketReader = app.state.reader
    templates: Jinja2Templates = app.state.templates
    base = {
        "section": section,
        "network_exposed": app.state.config.exposed,
        "last_update": reader.last_data_update(),
    }
    return templates.TemplateResponse(request, template, {**base, **context})


def add_under_construction_routes(app: FastAPI, slugs: list[str]) -> None:
    """Seções ainda sem tela própria: página que informa qual história a entrega."""
    for slug in slugs:
        section = SECTIONS_BY_SLUG[slug]

        def page(request: Request, _section: Section = section) -> Response:
            return render(request, "under_construction.html", _section, {})

        app.add_api_route(section.path, page, methods=["GET"], response_class=HTMLResponse)
