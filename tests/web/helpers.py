"""Utilitários dos testes da interface."""

import re
from html.parser import HTMLParser

from fastapi import FastAPI
from fastapi.testclient import TestClient

# Identificadores de requisito/história e termos fixos que podem conter dígitos sem serem dados.
_ALLOWED_DIGITS = re.compile(
    r"\b(?:US|RN|RF|RNF|ADR|Q|D|G|C)-?\d+(?:\s*[\u2013-]\s*[A-Z]?\d+)?\b"
    r"|\btop 100\b|\bApache 2\.0\b|\bD1\b|\bT\+1\b"
)


class _MainText(HTMLParser):
    """Extrai o texto visível dentro de <main>, ignorando <script> e <style>."""

    def __init__(self) -> None:
        super().__init__()
        self.depth_main = 0
        self.skip = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "main":
            self.depth_main += 1
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "main":
            self.depth_main -= 1
        if tag in ("script", "style"):
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if self.depth_main > 0 and self.skip == 0:
            self.parts.append(data)


def main_text(html: str) -> str:
    parser = _MainText()
    parser.feed(html)
    return " ".join(" ".join(parser.parts).split())


def digits_in_main(html: str) -> list[str]:
    """Dígitos que sobram no conteúdo principal depois de retirar IDs de requisitos/histórias."""
    text = _ALLOWED_DIGITS.sub(" ", main_text(html))
    return re.findall(r"[^\s]*\d[^\s]*", text)


def local_client(app: FastAPI) -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
