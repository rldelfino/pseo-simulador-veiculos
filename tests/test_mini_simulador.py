"""Mini simulador das páginas internas (dez/2026): bancos, comparadores, índice, renda, taxas e guias têm campos de verdade; os números do
HTML são os do motor do gerador; o JavaScript chega às mesmas taxas, limites e parcelas."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import gerador_veiculos as g  # noqa: E402
import mini  # noqa: E402

PASTA = os.path.join(RAIZ, "paginas_seo")
precisa_node = pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")


def _paginas():
    nomes = [os.path.basename(p) for p in glob.glob(os.path.join(PASTA, "*.html"))]
    return sorted(n for n in nomes if re.match(r"(hub-|comparador-|financiamento-veiculos|renda-para-financiar-|taxas-financiamento-veiculos|aprenda-)", n))


def _ler(nome):
    with open(os.path.join(PASTA, nome), encoding="utf-8") as f:
        return f.read()


def _bloco(html):
    ini = html.index('<section class="mini"')
    return html[ini:html.index("</section>", ini)]


def _dados(bloco):
    return json.loads(re.search(r'<script type="application/json" class="mini-dados">(.*?)</script>', bloco, re.S).group(1))


def _campo(bloco, nome):
    return int(re.search(r'name="%s" inputmode="numeric" value="([\d.]+)"' % nome, bloco).group(1).replace(".", ""))


def _inteiro(texto):
    return int(texto.replace(".", ""))


def test_paginas_de_busca_tem_um_simulador():
    paginas = _paginas()
    assert len(paginas) >= 40
    for nome in paginas:
        html = _ler(nome)
        assert html.count('<section class="mini"') == 1, nome
        bloco = _bloco(html)
        for campo in ('name="tipo"', 'name="banco"', 'name="valor"', 'name="entrada"', 'name="prazo"'):
            assert campo in bloco, (nome, campo)
        assert html.count("/calculo.js?v=") == 1 and "/mini.js?v=" in html and "/mini.css?v=" in html, nome
        assert html.index("/calculo.js?v=") < html.index("/mini.js?v="), nome
        assert "style=" not in bloco and "onclick" not in bloco, nome


def test_numeros_escritos_no_html_sao_os_do_motor():
    for nome in _paginas():
        bloco = _bloco(_ler(nome))
        dados = _dados(bloco)
        tipo = (re.search(r'name="tipo" value="(\w+)" checked', bloco) or re.search(r'type="hidden" name="tipo" value="(\w+)"', bloco)).group(1)
        fixo = re.search(r'type="hidden" name="banco" value="([^"]+)"', bloco)
        valor, entrada, prazo = _campo(bloco, "valor"), _campo(bloco, "entrada"), _campo(bloco, "prazo")
        banco = next((b for b in dados["bancos"][tipo] if fixo and b["k"] == fixo.group(1)), None) \
            or mini.banco_media(dados, tipo, 'data-ref="mediana"' in bloco, prazo)
        parcela = g.calcular_pmt_price(valor - entrada, prazo, banco["am"])
        grande = re.search(r'data-m="grande"[^>]*>R\$ ([\d.]+(?:,\d\d)?)', bloco).group(1)
        if 'data-destaque="renda"' in bloco:
            assert _inteiro(grande) == int(-(-(parcela / 0.3) // 50) * 50), nome
        else:
            assert grande == format(parcela, ",.2f").replace(",", "X").replace(".", ",").replace("X", "."), nome
        assert entrada >= valor * dados["entradaMin"][tipo] - 1e-6, nome
        assert 12 <= prazo <= banco["pm"], nome


def test_renda_do_simulador_bate_com_o_texto_da_pagina():
    html = _ler("renda-para-financiar-veiculo.html")
    grande = re.search(r'data-m="grande"[^>]*>R\$ ([\d.]+) por mês', html).group(1)
    texto = re.search(r"com o limite de 30%, é de R\$ ([\d.]+)", html).group(1)
    assert grande == texto


def test_pagina_de_banco_leva_o_banco_dela_para_a_home():
    link = re.search(r'data-m="link" href="([^"]+)"', _ler("hub-santander-carro-novo.html")).group(1)
    assert re.fullmatch(r"/\?tipo=novo&amp;valor=80000&amp;entrada=\d+&amp;prazo=48&amp;banco=Santander#simulador", link), link


def test_paginas_de_banco_se_ligam_entre_si():
    """As páginas de moto só recebiam o link do comparador."""
    todas = {os.path.basename(p): _ler(os.path.basename(p)) for p in glob.glob(os.path.join(PASTA, "*.html"))}
    for nome in todas:
        if nome.startswith("hub-"):
            slug = nome[:-5]
            origens = [o for o, html in todas.items() if o != nome and re.search(r'href="/?%s"' % slug, html)]
            assert len(origens) >= 5, (nome, origens)


def test_cada_guia_recebe_link_de_outros_quatro():
    guias = [a["slug"] for a in g.ARTIGOS_APRENDA]
    blocos = {s: _ler(s + ".html").split("Leia também", 1)[1].split("</section>", 1)[0] for s in guias}
    for slug in guias:
        assert 'href="%s"' % slug not in blocos[slug], slug
        assert sum('href="%s"' % slug in b for b in blocos.values()) == 4, slug


def test_comparadores_tem_texto_proprio():
    blocos = []
    for nome in ("comparador-carro-novo.html", "comparador-carro-usado.html", "comparador-moto.html"):
        html = _ler(nome)
        ini = html.index("O que muda no financiamento de")
        blocos.append(html[ini:html.index("</section>", ini)])
    assert len(set(blocos)) == 3
    assert "laudo cautelar" in blocos[1] and "Taxa zero" in blocos[0] and "moto" in blocos[2]


@precisa_node
def test_js_chega_as_mesmas_taxas_limites_e_parcelas():
    dados = g.dados_simulador_home()
    casos = []
    for tipo in g.CATEGORIAS:
        for valor in (5_000, 18_000, 33_333, 80_000, 400_000):
            for prazo in (12, 36, 48, 60):
                for mediana in (False, True):
                    casos.append((tipo, valor, prazo, mediana))
    mini_js = os.path.join(RAIZ, "src", "mini.js").replace("\\", "/")
    calculo_js = os.path.join(PASTA, "calculo.js").replace("\\", "/")
    code = ("const fs=require('fs');eval(fs.readFileSync(%s,'utf8')+';globalThis.pmt=calcularPmtPrice;globalThis.cet=calcularCetVeiculo');"
            "const M=require(%s),d=%s;console.log(JSON.stringify(%s.map(c=>{const b=M.bancoDe(d,c[0],'media',c[3],c[2]);"
            "const e=M.ajustar(d,c[0],b,c[1],0,c[2]);return [b.am,e.valor,e.entrada,e.prazo,pmt(e.valor-e.entrada,e.prazo,b.am),cet(e.valor-e.entrada,e.prazo,b.am)]})))"
            ) % (json.dumps(calculo_js), json.dumps(mini_js), json.dumps(dados), json.dumps(casos))
    res = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True, encoding="utf-8").stdout)
    for (tipo, valor, prazo, mediana), (am, v, entrada, p, parcela, cet) in zip(casos, res):
        banco = mini.banco_media(dados, tipo, mediana, prazo)
        e = mini.estado_inicial(dados, tipo, banco, valor, prazo)
        assert am == pytest.approx(banco["am"]), (tipo, valor, prazo, mediana)
        assert (v, entrada, p) == (e["valor"], e["entrada"], e["prazo"]), (tipo, valor, prazo, mediana)
        assert parcela == pytest.approx(g.calcular_pmt_price(v - entrada, p, am))
        assert cet == pytest.approx(g.calcular_cet_veiculo(v - entrada, p, am), abs=0.01)


@precisa_node
def test_js_monta_o_mesmo_link_do_python():
    mini_js = os.path.join(RAIZ, "src", "mini.js").replace("\\", "/")
    code = "const M=require(%s);console.log(M.endereco('moto','Banco Honda',{valor:18000,entrada:1800,prazo:48}))" % json.dumps(mini_js)
    saida = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True, encoding="utf-8").stdout.strip()
    assert saida == mini.endereco("moto", "Banco Honda", {"valor": 18000, "entrada": 1800, "prazo": 48})
