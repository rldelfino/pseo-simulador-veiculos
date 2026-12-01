/* Mini simulador das páginas internas. O HTML já vem com a conta feita (mini.py); aqui ela é refeita quando a pessoa
   muda um campo, com o mesmo motor (/calculo.js: calcularPmtPrice e calcularCetVeiculo). */
(function (raiz) {
  'use strict';
  var PRAZO_MIN = 12, PRAZO_MAX = 60, ENTRADA_MAX = 0.9;

  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }
  function lerNumero(texto) {
    var t = String(texto).replace(/[^\d.,]/g, '');
    if (t.indexOf(',') >= 0) t = t.replace(/\./g, '').replace(',', '.');
    else if (/\.\d{3}(\.|$)/.test(t)) t = t.replace(/\./g, '');
    var n = Number(t);
    return isFinite(n) ? n : 0;
  }
  function entradaMinima(valor, pctMin) { return Math.ceil(valor * pctMin - 1e-6); }
  /* Valores digitados -> valores usados na conta (dentro dos limites da categoria e do banco). */
  function ajustar(dados, cat, banco, valor, entrada, prazo) {
    var lim = dados.valores[cat], v = Math.round(clamp(valor || lim.min, lim.min, lim.max)), min = entradaMinima(v, dados.entradaMin[cat]);
    var pmax = Math.min(banco.pm, PRAZO_MAX);
    return { valor: v, entrada: Math.round(clamp(entrada, min, Math.floor(v * ENTRADA_MAX))), prazo: clamp(Math.round(prazo) || pmax, PRAZO_MIN, pmax), min: min, pmax: pmax };
  }
  /* Sem banco escolhido: média simples (como na home) ou, na página de renda, a mediana dos bancos que oferecem o prazo. */
  function bancoDe(dados, cat, chave, mediana, prazo) {
    var l = dados.bancos[cat], soma = 0;
    for (var x = 0; x < l.length; x++) { if (l[x].k === chave) return l[x]; soma += l[x].am; }
    if (!mediana) return { k: 'media', n: 'Média dos bancos', am: soma / l.length, pm: PRAZO_MAX };
    var p = clamp(Math.round(prazo) || PRAZO_MAX, PRAZO_MIN, PRAZO_MAX);
    var com = l.filter(function (b) { return b.pm >= p; });
    var v = (com.length ? com : l).map(function (b) { return b.am; }).sort(function (a, b) { return a - b; }), n = v.length;
    return { k: 'media', n: 'Mediana dos bancos', am: n % 2 ? v[(n - 1) / 2] : (v[n / 2 - 1] + v[n / 2]) / 2, pm: PRAZO_MAX };
  }
  function endereco(cat, chave, e) {
    return '/?tipo=' + cat + '&valor=' + e.valor + '&entrada=' + e.entrada + '&prazo=' + e.prazo + (chave !== 'media' ? '&banco=' + encodeURIComponent(chave) : '') + '#simulador';
  }

  var api = { lerNumero: lerNumero, ajustar: ajustar, bancoDe: bancoDe, endereco: endereco, entradaMinima: entradaMinima };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (!raiz.document) return;

  var inteiro = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 });
  var dois = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  function brl(v) { return 'R$ ' + inteiro.format(Math.round(v)); }
  function reais2(v) { return 'R$ ' + dois.format(v); }
  function pct(v) { return dois.format(v) + '%'; }

  function iniciar(caixa) {
    var dados;
    try { dados = JSON.parse(caixa.querySelector('.mini-dados').textContent); } catch (e) { return; }
    /* enquanto a pessoa não digita a entrada, ela acompanha o mínimo */
    var form = caixa.querySelector('form'), campos = form.elements, entradaMexida = false, valorMexido = false;
    var mediana = caixa.getAttribute('data-ref') === 'mediana', pctPagina = Number(caixa.getAttribute('data-entrada-pct')) || 0;
    function no(nome) { return caixa.querySelector('[data-m="' + nome + '"]'); }
    function tipo() { var m = form.querySelector('input[name="tipo"]:checked'); return m ? m.value : campos.tipo.value; }
    function banco() { return bancoDe(dados, tipo(), campos.banco.value, mediana, lerNumero(campos.prazo.value)); }

    function desenhar(corrigirCampos) {
      var cat = tipo(), b = banco(), lim = dados.valores[cat];
      var valor = lerNumero(campos.valor.value), entrada = lerNumero(campos.entrada.value), prazo = lerNumero(campos.prazo.value);
      var e = ajustar(dados, cat, b, valor, entrada, prazo), fin = e.valor - e.entrada;
      var parcela = calcularPmtPrice(fin, e.prazo, b.am), renda = Math.ceil((parcela / 0.3) / 50) * 50;
      var porRenda = caixa.getAttribute('data-destaque') === 'renda';
      no('grande').textContent = porRenda ? brl(renda) + ' por mês' : reais2(parcela);
      no('terceiro').textContent = porRenda ? reais2(parcela) : brl(renda);
      no('sub').textContent = 'em ' + e.prazo + ' meses, parcela fixa (Tabela Price)';
      no('total').textContent = brl(parcela * e.prazo);
      no('cet').textContent = pct(calcularCetVeiculo(fin, e.prazo, b.am));
      var origem = b.k !== 'media' ? 'média contratada, ' : (mediana ? 'mediana dos bancos que oferecem o prazo, ' : 'média simples dos bancos, ');
      no('taxa').textContent = pct(b.am) + ' ao mês (' + origem + 'Banco Central, ' + (dados.periodo || 'mês anterior') + ')';
      no('valor-dica').textContent = (valor && valor !== e.valor ? 'a conta usa ' + brl(e.valor) + ' · ' : '') + 'de ' + brl(lim.min) + ' a ' + brl(lim.max);
      no('entrada-dica').textContent = (entrada && Math.round(entrada) !== e.entrada ? 'a conta usa ' + brl(e.entrada) + ' · ' : '') + 'mínima: ' + brl(e.min) + ' (' + Math.round(dados.entradaMin[cat] * 100) + '%)';
      no('prazo-dica').textContent = (prazo && prazo !== e.prazo ? 'a conta usa ' + e.prazo + ' meses · ' : '') + 'de 12 a ' + e.pmax + ' meses';
      no('link').setAttribute('href', endereco(cat, b.k, e));
      if (corrigirCampos) {
        campos.valor.value = inteiro.format(e.valor);
        campos.entrada.value = inteiro.format(e.entrada);
        campos.prazo.value = String(e.prazo);
      }
    }
    function seguirEntrada() {
      var v = lerNumero(campos.valor.value), cat = tipo();
      if (!entradaMexida && v >= dados.valores[cat].min) campos.entrada.value = inteiro.format(entradaMinima(v, Math.max(pctPagina, dados.entradaMin[cat])));
    }
    function trocarTipo() {
      var cat = tipo(), s = campos.banco;
      var lim = dados.valores[cat], digitado = lerNumero(campos.valor.value);
      /* o valor que a pessoa digitou fica, se couber no novo tipo */
      if (!valorMexido || digitado < lim.min || digitado > lim.max) campos.valor.value = inteiro.format(lim.padrao);
      entradaMexida = false;
      if (s.options) {
        var atual = s.value;
        while (s.firstChild) s.removeChild(s.firstChild);
        [bancoDe(dados, cat, 'media', mediana, lerNumero(campos.prazo.value))].concat(dados.bancos[cat]).forEach(function (b) {
          var o = raiz.document.createElement('option');
          o.value = b.k; o.textContent = b.n + ' (' + pct(b.am) + ' a.m.)';
          s.appendChild(o);
        });
        s.value = atual;
        if (s.selectedIndex < 0) s.value = 'media';
      }
    }
    form.addEventListener('submit', function (ev) { ev.preventDefault(); desenhar(true); });
    form.addEventListener('input', function (ev) {
      var n = ev.target.name;
      if (n === 'tipo') trocarTipo();
      if (n === 'entrada') entradaMexida = true;
      if (n === 'valor') valorMexido = true;
      if (n === 'valor' || n === 'tipo') seguirEntrada();
      desenhar(false);
    });
    form.addEventListener('change', function () { desenhar(true); });
  }

  if (typeof calcularPmtPrice === 'function') Array.prototype.forEach.call(raiz.document.querySelectorAll('[data-mini]'), iniciar);
})(typeof window !== 'undefined' ? window : globalThis);
