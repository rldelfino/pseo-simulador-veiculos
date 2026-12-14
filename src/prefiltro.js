// Antes de ir ao parceiro, a pessoa diz quando pretende contratar: só segue quem pretende, quem está só simulando fica no site.
// Sem dado pessoal: a resposta vira só um evento anônimo no Umami. A tela de confirmação da capa (#dlg-confirma) já tem a pergunta.
(function () {
  var SELETOR = 'a[href*="proposta.api.br"], a[href*="ftudo.com"], a[href*="financiatudo"]';
  if (typeof window.HTMLDialogElement !== 'function') return; // navegador antigo: o link continua como antes
  var AVISOS = {
    agora: 'Siga só se quiser receber uma proposta: o próximo passo pede seus dados.',
    '30dias': 'Siga só se quiser receber uma proposta: o próximo passo pede seus dados.',
    simulando: 'Sem problema. Simule as parcelas à vontade e volte quando for contratar.'
  };
  var CSS = '#pf{border:1px solid rgba(255,255,255,.14);background:#0f172a;color:#f8fafc;border-radius:18px;padding:24px;max-width:480px;width:calc(100% - 32px);margin:auto;max-height:calc(100vh - 32px);overflow-y:auto;text-align:left;line-height:1.5}' +
    '#pf::backdrop{background:rgba(2,6,23,.75)}#pf [hidden]{display:none!important}#pf h2{font-size:20px;margin:0 0 8px;font-weight:700;color:#f8fafc}' +
    '#pf p{font-size:14px;color:#cbd5e1;margin:0 0 4px}#pf fieldset{border:0;margin:16px 0 10px;padding:0;min-width:0}#pf legend{font-size:14px;font-weight:700;margin-bottom:8px;padding:0}' +
    '#pf .ops{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}#pf .ops label{display:block;position:relative}' +
    '#pf .ops input{position:absolute;opacity:0}#pf .ops span{display:flex;align-items:center;justify-content:center;text-align:center;min-height:48px;padding:4px;border:1px solid rgba(255,255,255,.14);border-radius:12px;font-size:13px;font-weight:700;cursor:pointer;color:#cbd5e1}' +
    '#pf .ops input:checked+span{background:#38bdf8;border-color:#38bdf8;color:#04121f}#pf .ops input:focus-visible+span{outline:2px solid #38bdf8;outline-offset:2px}' +
    '#pf .acoes{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}#pf .acoes>*{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 18px;border-radius:12px;font-size:14px;font-weight:700;cursor:pointer;text-decoration:none;font-family:inherit}' +
    '#pf .vai{background:#38bdf8;color:#04121f;border:0}#pf .sai{background:transparent;color:#cbd5e1;border:1px solid rgba(255,255,255,.18)}';
  var dlg = null, contadas = {};

  function evento(nome) { try { if (window.umami) window.umami.track(nome, { pagina: location.pathname }); } catch (e) { /* medição nunca quebra a página */ } }
  function bloco(a) {
    if (a.closest('nav')) return 'topo';
    if (a.closest('footer')) return 'rodape';
    var s = a.closest('[id]');
    return s ? s.id : 'corpo';
  }
  function parte(id) { return dlg.querySelector('#' + id); }

  function montar() {
    var estilo = document.createElement('style');
    estilo.textContent = CSS;
    document.head.appendChild(estilo);
    dlg = document.createElement('dialog');
    dlg.id = 'pf';
    dlg.setAttribute('aria-labelledby', 'pf-titulo');
    dlg.innerHTML = '<h2 id="pf-titulo">Antes de continuar</h2>' +
      '<p>Você vai preencher um formulário de um <b>parceiro de crédito</b>, que analisa o seu pedido. Não é aprovação e você não é obrigado a contratar.</p>' +
      '<fieldset><legend>Quando você pretende contratar?</legend><div class="ops">' +
      '<label><input type="radio" name="pf-quando" value="agora" autocomplete="off"><span>Agora</span></label>' +
      '<label><input type="radio" name="pf-quando" value="30dias" autocomplete="off"><span>Em até 1 mês</span></label>' +
      '<label><input type="radio" name="pf-quando" value="simulando" autocomplete="off"><span>Só simulando</span></label>' +
      '</div></fieldset>' +
      '<p id="pf-resposta" role="status">Escolha uma opção para continuar.</p>' +
      '<div class="acoes"><a class="vai" id="pf-seguir" target="_blank" rel="noopener sponsored" data-prefiltro="ok" hidden>Continuar para o parceiro →</a>' +
      '<a class="vai" id="pf-simular" href="/#simulador" hidden>Abrir o simulador</a>' +
      '<button type="button" class="sai" id="pf-voltar">Voltar</button></div>';
    document.body.appendChild(dlg);
    dlg.addEventListener('change', function (e) {
      if (e.target.name !== 'pf-quando') return;
      var v = e.target.value;
      parte('pf-seguir').hidden = v === 'simulando';
      parte('pf-simular').hidden = v !== 'simulando';
      parte('pf-resposta').textContent = AVISOS[v];
      if (!contadas[v]) { contadas[v] = true; evento('intencao-' + v); }
    });
    parte('pf-voltar').addEventListener('click', function () { dlg.close(); });
    parte('pf-seguir').addEventListener('click', function () { setTimeout(function () { dlg.close(); }, 0); });
    dlg.addEventListener('click', function (e) { // clique fora da caixa fecha
      if (e.target !== dlg) return;
      var r = dlg.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dlg.close();
    });
  }

  function interceptar(e) {
    if (e.type === 'auxclick' && e.button !== 1) return;
    var a = e.target.closest && e.target.closest(SELETOR);
    if (!a || a.closest('#dlg-confirma') || a.getAttribute('data-prefiltro') === 'ok') return;
    e.preventDefault();
    if (!dlg) montar();
    parte('pf-seguir').href = a.href;
    parte('pf-seguir').setAttribute('data-bloco', bloco(a));
    evento('abriu-confirmacao');
    if (!dlg.open) dlg.showModal();
  }
  document.addEventListener('click', interceptar, true);
  document.addEventListener('auxclick', interceptar, true);
})();
