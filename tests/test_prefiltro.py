"""Pré-filtro de interesse: ninguém vai ao parceiro sem dizer quando pretende contratar (14/12/2026)."""
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parents[1] / "paginas_seo"
LINK = re.compile(r'<a\b[^>]*href="https://(?:proposta\.api\.br|ftudo\.com|[a-z.]*financiatudo)')


def test_capa_pergunta_antes_de_mostrar_o_parceiro():
    home = (RAIZ / "index.html").read_text(encoding="utf-8")
    assert "Quando você pretende contratar?" in home
    assert '<span id="q-seguir" hidden><a class="btn" id="a-parceiro"' in home


def test_toda_pagina_com_botao_do_parceiro_carrega_o_prefiltro_antes_da_medicao():
    vistas = 0
    for arquivo in RAIZ.rglob("*.html"):
        html = arquivo.read_text(encoding="utf-8")
        if not LINK.search(html):
            continue
        vistas += 1
        assert "/prefiltro.js?v=" in html, arquivo.name
        if "/medicao.js" in html:
            assert html.index("/prefiltro.js") < html.index("/medicao.js"), arquivo.name
    assert vistas > 20
    assert (RAIZ / "prefiltro.js").read_bytes() == (RAIZ.parent / "src" / "prefiltro.js").read_bytes()
