"""Mini simulador dentro das páginas (dez/2026): bancos, comparadores, parcela por valor e renda.

Até aqui só a home tinha campos. O HTML sai com a conta já feita (o mesmo motor Python que gera o site) e
src/mini.js refaz a conta no navegador com /calculo.js. Python 3.10.
"""
import json
import math
from html import escape
from urllib.parse import quote

PRAZO_MIN, PRAZO_MAX = 12, 60
ENTRADA_MAX = 0.9
ROTULO = {"novo": "Carro novo", "usado": "Carro usado", "moto": "Moto"}


def _milhar(v):
    return format(int(v + 0.5), ",").replace(",", ".")


def _brl(v):
    return "R$ " + _milhar(v)


def _reais2(v):
    return "R$ " + format(v, ",.2f").replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(v):
    return format(v, ".2f").replace(".", ",") + "%"


def entrada_minima_reais(valor, pct_min):
    return int(math.ceil(valor * pct_min - 1e-6))


def estado_inicial(dados, categoria, banco, valor=None, prazo=48, entrada_pct=None):
    """Valor, entrada mínima e prazo com que a página abre, dentro dos limites da categoria e do banco."""
    lim = dados["valores"][categoria]
    valor = min(max(valor or lim["padrao"], lim["min"]), lim["max"])
    prazo = min(max(prazo, PRAZO_MIN), min(banco["pm"], PRAZO_MAX))
    pct = max(entrada_pct or 0, dados["entradaMin"][categoria])
    return {"valor": valor, "entrada": entrada_minima_reais(valor, pct), "prazo": prazo}


def endereco(categoria, banco_k, e):
    """Link para a home com a mesma simulação (formato lido por src/home.js)."""
    q = "tipo=%s&valor=%d&entrada=%d&prazo=%d" % (categoria, e["valor"], e["entrada"], e["prazo"])
    if banco_k != "media":
        q += "&banco=" + quote(banco_k)
    return "/?" + q + "#simulador"


def banco_media(dados, categoria, mediana=False, prazo=48):
    """Taxa "sem banco escolhido": média simples (como na home) ou, na página de renda, a mediana dos bancos que oferecem o prazo."""
    lista = dados["bancos"][categoria]
    if not mediana:
        return {"k": "media", "n": "Média dos bancos", "am": sum(b["am"] for b in lista) / len(lista), "pm": PRAZO_MAX}
    v = sorted(b["am"] for b in ([b for b in lista if b["pm"] >= prazo] or lista))
    n = len(v)
    am = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
    return {"k": "media", "n": "Mediana dos bancos", "am": am, "pm": PRAZO_MAX}


def bloco(dados, parcela_price, cet_ano, categoria="novo", fixo=None, tipos=None, valor=None, prazo=48, entrada_pct=None,
          mediana=False, destaque="parcela", titulo=None, v_css="", v_js="", v_calc=""):
    """`dados`: o mesmo bloco da home (entradaMin, valores, bancos, periodo); `parcela_price` e `cet_ano`: o motor do gerador;
    `fixo`: chave do banco (página de banco); `tipos`: categorias que a pessoa pode escolher (com uma só, o campo não aparece)."""
    media = banco_media(dados, categoria, mediana, prazo)
    banco = next((b for b in dados["bancos"][categoria] if b["k"] == fixo), media)
    e = estado_inicial(dados, categoria, banco, valor, prazo, entrada_pct)
    financiado = e["valor"] - e["entrada"]
    parcela = parcela_price(financiado, e["prazo"], banco["am"])
    renda = math.ceil((parcela / 0.3) / 50) * 50
    cet = cet_ano(financiado, e["prazo"], banco["am"])
    titulo = titulo or ("Simule agora: " + banco["n"] if fixo else "Simule agora, com os seus números")
    minimo = entrada_minima_reais(e["valor"], dados["entradaMin"][categoria])
    pmin = round(dados["entradaMin"][categoria] * 100)
    lim = dados["valores"][categoria]

    if tipos and len(tipos) > 1:
        tipo = '<fieldset class="mini-campo mini-largo mini-opcoes"><legend>Tipo</legend>%s</fieldset>' % "".join(
            '<label><input type="radio" name="tipo" value="%s"%s> %s</label>' % (c, " checked" if c == categoria else "", ROTULO[c])
            for c in tipos)
    else:
        tipo = '<input type="hidden" name="tipo" value="%s">' % categoria
    if fixo:
        escolha = '<input type="hidden" name="banco" value="%s">' % escape(banco["k"], quote=True)
    else:
        itens = "".join('<option value="%s">%s (%s a.m.)</option>' % (escape(b["k"], quote=True), escape(b["n"]), _pct(b["am"]))
                        for b in [media] + dados["bancos"][categoria])
        escolha = '<label class="mini-campo mini-largo"><span>Banco</span><select name="banco">%s</select></label>' % itens

    renda_grande = destaque == "renda"
    periodo = dados.get("periodo") or "mês anterior"
    if banco["k"] != "media":
        origem = "média contratada, "
    else:
        origem = "mediana dos bancos que oferecem o prazo, " if mediana else "média simples dos bancos, "
    fonte = origem + "Banco Central, " + periodo
    partes = {
        "v_css": v_css, "v_js": v_js, "v_calc": v_calc, "destaque": destaque,
        "ref": ' data-ref="mediana"' if mediana else "", "pct": ' data-entrada-pct="%s"' % entrada_pct if entrada_pct else "", "titulo": escape(titulo), "tipo": tipo, "escolha": escolha,
        "valor": _milhar(e["valor"]), "valor_dica": "de %s a %s" % (_brl(lim["min"]), _brl(lim["max"])),
        "entrada": _milhar(e["entrada"]), "entrada_dica": "mínima: %s (%d%%)" % (_brl(minimo), pmin),
        "prazo": e["prazo"], "prazo_dica": "de 12 a %d meses" % min(banco["pm"], PRAZO_MAX),
        "kicker": "Renda mensal de referência" if renda_grande else "Parcela estimada",
        "grande": _brl(renda) + " por mês" if renda_grande else _reais2(parcela),
        "sub": "em %d meses, parcela fixa (Tabela Price)" % e["prazo"],
        "total": _brl(parcela * e["prazo"]), "cet": _pct(cet),
        "rot3": "Parcela" if renda_grande else "Renda de referência",
        "terceiro": _reais2(parcela) if renda_grande else _brl(renda),
        "link": escape(endereco(categoria, banco["k"], e), quote=True),
        "taxa": _pct(banco["am"]), "fonte": escape(fonte),
        "dados": json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }
    return (
        '<link rel="stylesheet" href="/mini.css?v=%(v_css)s">\n'
        '<section class="mini" id="simule" aria-labelledby="mini-titulo" data-mini data-destaque="%(destaque)s"%(ref)s%(pct)s>\n'
        '<h2 id="mini-titulo">%(titulo)s</h2>\n'
        '<p class="mini-lead">Sem CPF e sem cadastro: a conta é feita no seu navegador.</p>\n'
        '<div class="mini-corpo">\n'
        '<form class="mini-campos" autocomplete="off">\n'
        '%(tipo)s\n%(escolha)s\n'
        '<label class="mini-campo mini-largo"><span>Valor do veículo (R$)</span><input name="valor" inputmode="numeric" value="%(valor)s">'
        '<small data-m="valor-dica">%(valor_dica)s</small></label>\n'
        '<label class="mini-campo"><span>Entrada (R$)</span><input name="entrada" inputmode="numeric" value="%(entrada)s">'
        '<small data-m="entrada-dica">%(entrada_dica)s</small></label>\n'
        '<label class="mini-campo"><span>Prazo (meses)</span><input name="prazo" inputmode="numeric" value="%(prazo)d">'
        '<small data-m="prazo-dica">%(prazo_dica)s</small></label>\n'
        '</form>\n'
        '<div class="mini-res">\n'
        '<p class="mini-kicker" data-m="kicker">%(kicker)s</p>\n'
        '<p class="mini-grande" data-m="grande" aria-live="polite">%(grande)s</p>\n'
        '<p class="mini-sub" data-m="sub">%(sub)s</p>\n'
        '<dl>'
        '<div><dt>Total das parcelas</dt><dd data-m="total">%(total)s</dd></div>'
        '<div><dt>CET estimado ao ano</dt><dd data-m="cet">%(cet)s</dd></div>'
        '<div><dt>%(rot3)s</dt><dd data-m="terceiro">%(terceiro)s</dd></div>'
        '</dl>\n'
        '<a class="mini-link" data-m="link" href="%(link)s">Abrir a simulação completa (amortização e outros bancos) →</a>\n'
        '</div>\n'
        '</div>\n'
        '<p class="mini-nota">Taxa usada: <span data-m="taxa">%(taxa)s ao mês (%(fonte)s)</span>. Estimativa, não é oferta nem análise de crédito. '
        'O CET considera IOF, registro e seguro estimados; a renda é a parcela dividida por 30%%. '
        '<a href="/metodologia">Como calculamos</a>.</p>\n'
        '<script type="application/json" class="mini-dados">%(dados)s</script>\n'
        '</section>\n'
        '<script defer src="/calculo.js?v=%(v_calc)s"></script>\n'
        '<script defer src="/mini.js?v=%(v_js)s"></script>'
    ) % partes
