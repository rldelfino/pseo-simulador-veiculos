"""Bloco "Outros créditos para o seu caso": links no corpo (fora do rodapé) para os outros simuladores, em toda página com rodapé."""
import glob
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINAS = [p for p in glob.glob(os.path.join(RAIZ, "paginas_seo", "**", "*.html"), recursive=True) if "<footer" in open(p, encoding="utf-8").read()]
PRODUTOS = ["autoequity","emprestimo","homeequity"]


@pytest.mark.skipif(not PAGINAS, reason="paginas_seo/ não gerada")
def test_toda_pagina_tem_os_links_no_corpo():
    for caminho in PAGINAS:
        html = open(caminho, encoding="utf-8").read()
        assert html.count('id="t-outros"') == 1, caminho
        corpo = html[:html.index("<footer")]
        for produto in PRODUTOS:
            assert 'href="https://%s.datalabglobal.com/"' % produto in corpo, (caminho, produto)
            assert 'data-umami-event-produto="%s"' % produto in corpo, (caminho, produto)


@pytest.mark.skipif(not PAGINAS, reason="paginas_seo/ não gerada")
def test_links_do_rodape_quebram_linha_no_celular():
    for caminho in PAGINAS:
        html = open(caminho, encoding="utf-8").read()
        rodape = html[html.index("<footer"):]
        assert not re.search(r'<div class="flex items-center justify-center gap-4">', rodape), caminho
