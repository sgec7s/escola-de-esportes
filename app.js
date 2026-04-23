// ════════════════════════════════════════════════════════
// SGE C7S — app.js
// ════════════════════════════════════════════════════════

// ── Helpers ─────────────────────────────────────────────
const G = id => document.getElementById(id);
const gMod  = () => G('g_mod')?.value || '';
const gCat  = () => G('g_cat')?.value || '';
const gNai  = () => G('g_nai')?.value || '';

let dtAtletas = null, dtTecs = null, dtJogos = null;
let selectedUnifId = null, selectedVarId = null, selectedConvAtleta = null;

function toast(msg, tipo='success') {
  const t = G('toast'); const tm = G('toastMsg');
  t.className = `toast align-items-center text-white border-0 bg-${tipo === 'success' ? 'success' : tipo === 'danger' ? 'danger' : 'secondary'}`;
  tm.textContent = msg;
  new bootstrap.Toast(t, {delay: 3000}).show();
}

async function api(url, method='GET', body=null) {
  const opts = { method, headers: {'Content-Type':'application/json'} };
  if (body) opts.body = JSON.stringify(body);
  const r = await fetch(url, opts);
  return r.json();
}

function formatData(d) {
  // DDMMAA → DD/MM/20AA
  if (!d || d.includes('/')) return d;
  if (d.length === 6) return `${d.slice(0,2)}/${d.slice(2,4)}/20${d.slice(4,6)}`;
  return d;
}
function formatHora(h) {
  if (!h || h.includes(':')) return h;
  if (h.length === 4) return `${h.slice(0,2)}:${h.slice(2,4)}`;
  return h;
}

// ── Refresh geral ────────────────────────────────────────
function refreshAll() {
  carregarAtletas();
  carregarTecnicos();
  carregarJogos();
  carregarComboConvocacao();
}

// ════════════════════════════════════════════════════════
// ATLETAS
// ════════════════════════════════════════════════════════
async function carregarAtletas() {
  const rows = await api(`/api/atletas?mod=${gMod()}&cat=${gCat()}&naipe=${gNai()}`);
  const tbody = document.querySelector('#tblAtletas tbody');
  tbody.innerHTML = '';
  rows.forEach(r => {
    tbody.innerHTML += `<tr>
      <td>${r.id}</td><td>${r.nome}</td><td>${r.mod}</td><td>${r.cat}</td><td>${r.naipe}</td>
      <td>
        <button class="btn btn-sm btn-secondary btn-act" onclick="editAtleta(${r.id},'${r.nome.replace(/'/g,"\\'")}','${r.mod}','${r.cat}','${r.naipe}')"><i class="fas fa-pen"></i></button>
        <button class="btn btn-sm btn-danger btn-act" onclick="delAtleta(${r.id},'${r.nome.replace(/'/g,"\\'")}')"><i class="fas fa-trash"></i></button>
      </td></tr>`;
  });
  if ($.fn.DataTable.isDataTable('#tblAtletas')) { $('#tblAtletas').DataTable().destroy(); }
  $('#tblAtletas').DataTable({language:{url:'//cdn.datatables.net/plug-ins/1.13.8/i18n/pt-BR.json'},pageLength:15,columnDefs:[{targets:0,visible:false}]});
}

async function addAtleta() {
  const nome = G('at_nome').value.trim();
  if (!nome) return toast('Informe o nome do atleta.','danger');
  await api('/api/atletas','POST',{nome, mod:gMod(), cat:gCat(), naipe:gNai()});
  G('at_nome').value = ''; toast('Atleta adicionado!'); carregarAtletas();
}
G('at_nome')?.addEventListener('keydown', e => { if(e.key==='Enter') addAtleta(); });

async function delAtleta(id, nome) {
  if (!confirm(`Excluir atleta "${nome}"?`)) return;
  await api(`/api/atletas/${id}`, 'DELETE');
  toast('Atleta excluído.'); carregarAtletas();
}

function editAtleta(id, nome, mod, cat, naipe) {
  showModal('Editar Atleta', `
    <div class="mb-2"><label class="form-label-sm">Nome</label><input id="m_nome" class="form-control form-control-sm" value="${nome}"></div>
    <div class="mb-2"><label class="form-label-sm">Modalidade</label><input id="m_mod" class="form-control form-control-sm" value="${mod}"></div>
    <div class="mb-2"><label class="form-label-sm">Categoria</label><input id="m_cat" class="form-control form-control-sm" value="${cat}"></div>
    <div class="mb-2"><label class="form-label-sm">Naipe</label><input id="m_nai" class="form-control form-control-sm" value="${naipe}"></div>
  `, async () => {
    await api(`/api/atletas/${id}`, 'PUT', {nome:G('m_nome').value, mod:G('m_mod').value, cat:G('m_cat').value, naipe:G('m_nai').value});
    toast('Atleta atualizado!'); carregarAtletas();
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

// ════════════════════════════════════════════════════════
// TÉCNICOS
// ════════════════════════════════════════════════════════
async function carregarTecnicos() {
  const rows = await api(`/api/tecnicos?mod=${gMod()}&cat=${gCat()}&naipe=${gNai()}`);
  const tbody = document.querySelector('#tblTecs tbody');
  tbody.innerHTML = '';
  rows.forEach(r => {
    tbody.innerHTML += `<tr>
      <td>${r.id}</td><td>${r.nome}</td><td>${r.cargo}</td><td>${r.mod}</td><td>${r.cat}</td><td>${r.naipe}</td>
      <td>
        <button class="btn btn-sm btn-secondary btn-act" onclick="editTecnico(${r.id},'${r.nome.replace(/'/g,"\\'")}','${r.cargo}','${r.mod}','${r.cat}','${r.naipe}')"><i class="fas fa-pen"></i></button>
        <button class="btn btn-sm btn-danger btn-act" onclick="delTecnico(${r.id},'${r.nome.replace(/'/g,"\\'")}')"><i class="fas fa-trash"></i></button>
      </td></tr>`;
  });
  if ($.fn.DataTable.isDataTable('#tblTecs')) { $('#tblTecs').DataTable().destroy(); }
  $('#tblTecs').DataTable({language:{url:'//cdn.datatables.net/plug-ins/1.13.8/i18n/pt-BR.json'},pageLength:15,columnDefs:[{targets:0,visible:false}]});
}

async function addTecnico() {
  const nome = G('tec_nome').value.trim();
  if (!nome) return toast('Informe o nome.','danger');
  await api('/api/tecnicos','POST',{nome, cargo:G('tec_cargo').value, mod:gMod(), cat:gCat(), naipe:gNai()});
  G('tec_nome').value=''; toast('Técnico adicionado!'); carregarTecnicos();
}

async function delTecnico(id, nome) {
  if (!confirm(`Excluir "${nome}"?`)) return;
  await api(`/api/tecnicos/${id}`,'DELETE'); toast('Excluído.'); carregarTecnicos();
}

function editTecnico(id, nome, cargo, mod, cat, naipe) {
  const cargos = ['Técnico','Auxiliar Técnico','Preparador Físico','Fisioterapeuta','Coordenador','Outros'];
  const opts = cargos.map(c=>`<option${c===cargo?' selected':''}>${c}</option>`).join('');
  showModal('Editar Técnico', `
    <div class="mb-2"><label class="form-label-sm">Nome</label><input id="m_nome" class="form-control form-control-sm" value="${nome}"></div>
    <div class="mb-2"><label class="form-label-sm">Cargo</label><select id="m_cargo" class="form-select form-select-sm">${opts}</select></div>
    <div class="mb-2"><label class="form-label-sm">Modalidade</label><input id="m_mod" class="form-control form-control-sm" value="${mod}"></div>
    <div class="mb-2"><label class="form-label-sm">Categoria</label><input id="m_cat" class="form-control form-control-sm" value="${cat}"></div>
    <div class="mb-2"><label class="form-label-sm">Naipe</label><input id="m_nai" class="form-control form-control-sm" value="${naipe}"></div>
  `, async () => {
    await api(`/api/tecnicos/${id}`,'PUT',{nome:G('m_nome').value,cargo:G('m_cargo').value,mod:G('m_mod').value,cat:G('m_cat').value,naipe:G('m_nai').value});
    toast('Atualizado!'); carregarTecnicos();
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

// ════════════════════════════════════════════════════════
// JOGOS
// ════════════════════════════════════════════════════════
async function carregarJogos() {
  const todos = G('chk_todos')?.checked || false;
  const rows = await api(`/api/jogos?mod=${gMod()}&cat=${gCat()}&todos=${todos}`);
  const tbody = document.querySelector('#tblJogos tbody');
  tbody.innerHTML = '';
  let casa=0, fora=0;
  rows.forEach(r => {
    if(r.tipo==='CASA') casa++; else fora++;
    const tipoCls = r.tipo==='CASA' ? 'success' : 'primary';
    tbody.innerHTML += `<tr>
      <td>${r.id}</td><td>${r.data}</td><td>${r.hora}</td>
      <td>${r.mod}</td><td>${r.cat}</td>
      <td><strong>C7S x ${r.adv}</strong></td>
      <td>${r.comp}</td>
      <td><span class="badge bg-${tipoCls}">${r.tipo}</span></td>
      <td class="small">${r.local}</td>
      <td>${r.retorno||'-'}</td>
      <td class="fw-bold">${r.placar||'-'}</td>
      <td>
        <button class="btn btn-sm btn-secondary btn-act" onclick="editJogo(${r.id})"><i class="fas fa-pen"></i></button>
        <button class="btn btn-sm btn-danger btn-act" onclick="delJogo(${r.id},'${r.adv}','${r.data}')"><i class="fas fa-trash"></i></button>
        <button class="btn btn-sm btn-success btn-act" onclick="abrirPlacar(${r.id},'${r.adv}','${r.data}','${r.placar||''}')"><i class="fas fa-futbol"></i></button>
      </td></tr>`;
  });
  G('cnt_casa').textContent  = `🏠 Em Casa: ${casa}`;
  G('cnt_fora').textContent  = `✈️ Fora: ${fora}`;
  G('cnt_total').textContent = `📋 Total: ${rows.length}`;
  if ($.fn.DataTable.isDataTable('#tblJogos')) { $('#tblJogos').DataTable().destroy(); }
  $('#tblJogos').DataTable({language:{url:'//cdn.datatables.net/plug-ins/1.13.8/i18n/pt-BR.json'},pageLength:15,order:[[1,'asc']],columnDefs:[{targets:0,visible:false}]});
  carregarComboConvocacao();
}

async function addJogo() {
  const d=G('jg_d').value.trim(), h=G('jg_h').value.trim();
  if(d.length<6||h.length<4) return toast('Data ou hora incompleta!','danger');
  const data = formatData(d), hora = formatHora(h);
  const ret  = G('jg_ret').value.trim(); const retorno = ret.length>=4 ? formatHora(ret) : 'A definir';
  await api('/api/jogos','POST',{data, hora, mod:gMod(), cat:gCat(), adv:G('jg_adv').value,
    comp:G('jg_comp').value, tipo:G('jg_tipo').value, local:G('jg_local').value,
    saida:G('jg_ant').value, retorno});
  ['jg_d','jg_h','jg_ret','jg_adv','jg_comp','jg_local'].forEach(id=>{ if(G(id)) G(id).value=''; });
  toast('Jogo agendado!'); carregarJogos();
}

async function editJogo(id) {
  const r = await api(`/api/jogos/${id}`);
  showModal('Editar Jogo', `
    <div class="row g-2">
      <div class="col-6"><label class="form-label-sm">Data (DD/MM/AAAA)</label><input id="m_data" class="form-control form-control-sm" value="${r.data}"></div>
      <div class="col-6"><label class="form-label-sm">Hora (HH:MM)</label><input id="m_hora" class="form-control form-control-sm" value="${r.hora}"></div>
      <div class="col-6"><label class="form-label-sm">Retorno</label><input id="m_ret" class="form-control form-control-sm" value="${r.retorno||''}"></div>
      <div class="col-6"><label class="form-label-sm">Mando</label><select id="m_tipo" class="form-select form-select-sm"><option${r.tipo==='CASA'?' selected':''}>CASA</option><option${r.tipo==='FORA'?' selected':''}>FORA</option></select></div>
      <div class="col-12"><label class="form-label-sm">Adversário</label><input id="m_adv" class="form-control form-control-sm" value="${r.adv}"></div>
      <div class="col-12"><label class="form-label-sm">Competição</label><input id="m_comp" class="form-control form-control-sm" value="${r.comp}"></div>
      <div class="col-12"><label class="form-label-sm">Local</label><input id="m_local" class="form-control form-control-sm" value="${r.local}"></div>
      <div class="col-6"><label class="form-label-sm">Modalidade</label><input id="m_mod" class="form-control form-control-sm" value="${r.mod}"></div>
      <div class="col-6"><label class="form-label-sm">Categoria</label><input id="m_cat" class="form-control form-control-sm" value="${r.cat}"></div>
    </div>
  `, async () => {
    await api(`/api/jogos/${id}`,'PUT',{data:G('m_data').value,hora:G('m_hora').value,retorno:G('m_ret').value,
      tipo:G('m_tipo').value,adv:G('m_adv').value,comp:G('m_comp').value,local:G('m_local').value,
      mod:G('m_mod').value,cat:G('m_cat').value});
    toast('Jogo atualizado!'); carregarJogos();
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

async function delJogo(id, adv, data) {
  if (!confirm(`Excluir jogo C7S x ${adv} em ${data}?`)) return;
  await api(`/api/jogos/${id}`,'DELETE'); toast('Jogo excluído.'); carregarJogos();
}

// PLACAR
let currentJogoId = null;
function abrirPlacar(id, adv, data, placar) {
  currentJogoId = id;
  G('placarInfo').textContent = `C7S x ${adv} — ${data}`;
  G('pl_adv_lbl').textContent = adv;
  const pts = placar.includes('x') ? placar.split('x') : ['',''];
  G('pl_c7s').value = pts[0].trim(); G('pl_adv').value = pts[1]?.trim()||'';
  new bootstrap.Modal(G('modalPlacar')).show();
}
G('placarOk')?.addEventListener('click', async () => {
  if (!currentJogoId) return;
  await api(`/api/jogos/${currentJogoId}/placar`,'PUT',{c7s:G('pl_c7s').value, adv:G('pl_adv').value});
  toast('Placar salvo!'); carregarJogos();
  bootstrap.Modal.getInstance(G('modalPlacar'))?.hide();
});

// DOWNLOADS
function downloadPDF(tipo) {
  window.open(`/download/pdf/atletas/${tipo}?mod=${gMod()}&cat=${gCat()}&naipe=${gNai()}`);
}
function downloadPDFAgenda() {
  const todos = G('chk_todos')?.checked||false;
  window.open(`/download/pdf/agenda?mod=${gMod()}&cat=${gCat()}&todos=${todos}`);
}
function downloadExcelViagens() { window.open('/download/excel/viagens'); }

// ════════════════════════════════════════════════════════
// CONVOCAÇÃO
// ════════════════════════════════════════════════════════
async function carregarComboConvocacao() {
  const rows = await api(`/api/jogos?mod=${gMod()}&cat=${gCat()}`);
  const sel = G('conv_jogo');
  if (!sel) return;
  const cur = sel.value;
  sel.innerHTML = '<option value="">— selecione —</option>';
  rows.forEach(r => {
    const lbl = `${r.data} ${r.hora} — C7S x ${r.adv}`;
    sel.innerHTML += `<option value="${r.id}"${r.id==cur?' selected':''}>${lbl}</option>`;
  });
}

async function carregarConvocacao() {
  const jid = G('conv_jogo')?.value;
  if (!jid) return;
  const rows = await api(`/api/convocacao/${jid}?mod=${gMod()}&cat=${gCat()}&naipe=${gNai()}`);
  const tbody = G('convBody');
  tbody.innerHTML = '';
  rows.forEach(r => {
    const cls = r.status==='Presente'?'status-presente':r.status==='Ausente'?'status-ausente':'status-convocado';
    tbody.innerHTML += `<tr onclick="selectConvAtleta(${r.id},this)" style="cursor:pointer" id="conv_at_${r.id}">
      <td>${r.nome}</td><td class="text-center"><span class="${cls}">${r.status}</span></td></tr>`;
  });
}

function selectConvAtleta(id, row) {
  document.querySelectorAll('#convBody tr').forEach(r=>r.classList.remove('table-active'));
  row.classList.add('table-active'); selectedConvAtleta = id;
}

async function setStatusConv(status) {
  if (!selectedConvAtleta) return toast('Selecione um atleta.','danger');
  const jid = G('conv_jogo')?.value;
  if (!jid) return toast('Selecione um jogo.','danger');
  await api(`/api/convocacao/${jid}/${selectedConvAtleta}`,'PUT',{status});
  toast(`Status: ${status}`); carregarConvocacao();
}

function downloadPDFConvocacao() {
  const jid = G('conv_jogo')?.value;
  if (!jid) return toast('Selecione um jogo.','danger');
  window.open(`/download/pdf/convocacao/${jid}?mod=${gMod()}&cat=${gCat()}&naipe=${gNai()}`);
}

async function verNumerosDisponiveis() {
  const rows = await api('/api/estoque/numeros_disponiveis');
  const tbody = G('numerosBody');
  tbody.innerHTML = rows.length ? rows.map(r=>`<tr><td>${r.nome}</td><td class="text-center fw-bold">${r.numero}</td><td class="text-center">${r.tamanho}</td><td class="text-center">${r.quantidade}</td></tr>`).join('') : '<tr><td colspan="4" class="text-center text-muted">Nenhum número cadastrado com estoque > 0</td></tr>';
  new bootstrap.Modal(G('modalNumeros')).show();
}

// ════════════════════════════════════════════════════════
// ESTATÍSTICAS
// ════════════════════════════════════════════════════════
async function carregarStats() {
  const d = await api(`/api/estatisticas?mod=${gMod()}&cat=${gCat()}`);
  const cont = G('statsContent');
  const cor = (v) => v==='Vitória'?'#27AE60':v==='Derrota'?'#E74C3C':'#E67E22';
  cont.innerHTML = `
    <div class="row g-3 mb-4">
      ${[['JOGOS',d.total,'#221C89'],['VITÓRIAS',d.vitorias,'#27AE60'],['EMPATES',d.empates,'#E67E22'],['DERROTAS',d.derrotas,'#E74C3C'],['GOLS PRÓ',d.gols_pro,'#4A4A6A'],['GOLS CONT',d.gols_contra,'#7F8C8D']].map(([t,v,c])=>`
        <div class="col-md-2"><div class="text-center p-3 rounded text-white" style="background:${c}"><div style="font-size:2rem;font-weight:700">${v}</div><div style="font-size:.78rem">${t}</div></div></div>`).join('')}
    </div>
    ${d.total>0?`<div class="alert alert-light border fw-bold text-center">Aproveitamento: ${d.aproveitamento}% &nbsp;·&nbsp; Saldo de Gols: ${d.saldo>=0?'+':''}${d.saldo}</div>`:''}
    <table class="table table-sm table-hover table-striped">
      <thead class="thead-azul"><tr><th>Data</th><th>Adversário</th><th>Mando</th><th>Placar</th><th>Resultado</th></tr></thead>
      <tbody>${d.jogos.map(r=>`<tr><td>${r.data}</td><td>${r.adv}</td><td>${r.tipo}</td><td class="fw-bold">${r.placar}</td><td style="color:${cor(r.res)};font-weight:700">${r.res}</td></tr>`).join('')}</tbody>
    </table>`;
}

// ════════════════════════════════════════════════════════
// ESTOQUE
// ════════════════════════════════════════════════════════
function getTipoEstoque() { return document.querySelector('input[name="estTipo"]:checked')?.value||'Escolinha'; }

async function carregarEstoque() {
  const tipo = getTipoEstoque();
  const rows = await api(`/api/estoque?tipo=${tipo}`);
  const lista = G('listaUniformes');
  lista.innerHTML = '';
  rows.forEach(r => {
    const cls = `status-${r.status}`;
    lista.innerHTML += `<a href="#" class="list-group-item list-group-item-action py-2 px-3 ${r.id===selectedUnifId?'selected-unif':''}"
      onclick="selecionarUniforme(${r.id},this);return false">
      <div class="d-flex justify-content-between align-items-center">
        <span class="fw-bold small">${r.nome}</span>
        <span class="badge ${cls} px-2" style="font-size:.78rem">${r.total}</span>
      </div></a>`;
  });
  if (selectedUnifId) carregarVariantes();
}

async function selecionarUniforme(id, el) {
  selectedUnifId = id; selectedVarId = null;
  document.querySelectorAll('#listaUniformes a').forEach(a=>a.classList.remove('selected-unif'));
  el.classList.add('selected-unif');
  carregarVariantes();
}

async function carregarVariantes() {
  if (!selectedUnifId) return;
  const d = await api(`/api/estoque/${selectedUnifId}/variantes`);
  G('detHeader').textContent = `👕  ${d.nome}   |   Estoque mínimo: ${d.minimo}`;
  const isSel = getTipoEstoque()==='Selecao';
  const tbody = G('variantesBody');
  tbody.innerHTML = '';
  let total=0, zeros=0, criticos=0;
  d.variantes.forEach(v => {
    total += v.quantidade;
    if(v.status==='zero') zeros++;
    if(v.status==='critico') criticos++;
    const cls = `status-${v.status}`;
    tbody.innerHTML += `<tr onclick="selecionarVariante(${v.id},this)" style="cursor:pointer" class="${v.id===selectedVarId?'table-active':''}">
      <td>${v.tamanho}</td>
      <td class="text-center">${isSel?v.numero:'-'}</td>
      <td class="text-center fw-bold">${v.quantidade}</td>
      <td class="text-center"><span class="badge ${cls}">${v.status.toUpperCase()}</span></td>
      <td>
        <button class="btn btn-sm btn-secondary btn-act" onclick="editVariante(${v.id},event)"><i class="fas fa-pen"></i></button>
        <button class="btn btn-sm btn-danger btn-act" onclick="delVariante(${v.id},'${v.tamanho}',event)"><i class="fas fa-trash"></i></button>
      </td></tr>`;
  });
  G('estResumo').textContent = `Total: ${total}  |  Tamanhos: ${d.variantes.length}  |  Zerados: ${zeros}  |  Críticos: ${criticos}`;
}

function selecionarVariante(id, row) {
  document.querySelectorAll('#variantesBody tr').forEach(r=>r.classList.remove('table-active'));
  row.classList.add('table-active'); selectedVarId = id;
}

function novoUniforme() {
  showModal('Novo Uniforme', `
    <div class="mb-2"><label class="form-label-sm">Nome do Uniforme</label><input id="m_nome" class="form-control form-control-sm" placeholder="Ex: Camisa Principal"></div>
    <div class="mb-2"><label class="form-label-sm">Estoque Mínimo (alerta)</label><input id="m_min" class="form-control form-control-sm" type="number" value="5" min="1"></div>
  `, async () => {
    const r = await api('/api/estoque','POST',{tipo:getTipoEstoque(),nome:G('m_nome').value.trim(),minimo:parseInt(G('m_min').value)||5});
    if(r.ok){toast('Uniforme cadastrado!');carregarEstoque();}else toast(r.msg||'Erro','danger');
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

async function editarUniforme() {
  if (!selectedUnifId) return toast('Selecione um uniforme.','danger');
  const d = await api(`/api/estoque/${selectedUnifId}/variantes`);
  showModal('Editar Uniforme', `
    <div class="mb-2"><label class="form-label-sm">Nome</label><input id="m_nome" class="form-control form-control-sm" value="${d.nome}"></div>
    <div class="mb-2"><label class="form-label-sm">Estoque Mínimo</label><input id="m_min" class="form-control form-control-sm" type="number" value="${d.minimo}"></div>
  `, async () => {
    await api(`/api/estoque/${selectedUnifId}`,'PUT',{nome:G('m_nome').value,minimo:parseInt(G('m_min').value)||5});
    toast('Atualizado!'); carregarEstoque();
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

async function excluirUniforme() {
  if (!selectedUnifId) return toast('Selecione um uniforme.','danger');
  if (!confirm('Excluir este uniforme e TODOS os tamanhos?')) return;
  await api(`/api/estoque/${selectedUnifId}`,'DELETE');
  selectedUnifId=null; toast('Excluído.'); carregarEstoque();
  G('detHeader').textContent='Selecione um uniforme para ver os tamanhos';
  G('variantesBody').innerHTML=''; G('estResumo').textContent='';
}

function novaVariante() {
  if (!selectedUnifId) return toast('Selecione um uniforme.','danger');
  const isSel = getTipoEstoque()==='Selecao';
  showVarianteModal('Novo Tamanho', null, null, null, 0, isSel, async () => {
    const tam = G('v_tam').value.trim().toUpperCase();
    if (!tam) return toast('Informe o tamanho.','danger');
    const r = await api('/api/variantes','POST',{estoque_id:selectedUnifId, tamanho:tam,
      numero:isSel?(G('v_num')?.value.trim()||''):'', quantidade:parseInt(G('v_qty').value)||0});
    if(r.ok){toast('Tamanho adicionado!');carregarVariantes();carregarEstoque();}
    bootstrap.Modal.getInstance(G('modalVariante'))?.hide();
  });
}

async function editVariante(id, e) {
  e.stopPropagation();
  selectedVarId = id;
  const rows = await api(`/api/estoque/${selectedUnifId}/variantes`);
  const v = rows.variantes?.find(x=>x.id===id);
  if (!v) return;
  const isSel = getTipoEstoque()==='Selecao';
  showVarianteModal('Editar Tamanho', v.tamanho, v.numero, null, v.quantidade, isSel, async () => {
    const tam = G('v_tam').value.trim().toUpperCase();
    await api(`/api/variantes/${id}`,'PUT',{tamanho:tam, numero:isSel?(G('v_num')?.value.trim()||''):'', quantidade:parseInt(G('v_qty').value)||0});
    toast('Atualizado!'); carregarVariantes(); carregarEstoque();
    bootstrap.Modal.getInstance(G('modalVariante'))?.hide();
  });
}

async function delVariante(id, tam, e) {
  e.stopPropagation();
  if (!confirm(`Excluir tamanho "${tam}"?`)) return;
  await api(`/api/variantes/${id}`,'DELETE'); toast('Excluído.'); carregarVariantes(); carregarEstoque();
}

function ajustarVariante(acao) {
  if (!selectedVarId) return toast('Selecione um tamanho.','danger');
  if (!selectedUnifId) return;
  const titulo = acao==='venda'?'Registrar Venda':'Entrada de Estoque';
  showModal(titulo, `
    <div class="text-center mb-3"><span class="badge bg-secondary">ID ${selectedVarId}</span></div>
    <div class="mb-2"><label class="form-label-sm">Quantidade</label><input id="m_qty" class="form-control text-center fw-bold fs-4" type="number" value="1" min="1" style="max-width:120px;margin:0 auto"></div>
  `, async () => {
    const qty = parseInt(G('m_qty').value)||1;
    const delta = acao==='venda' ? -qty : qty;
    const r = await api(`/api/variantes/${selectedVarId}`,'PUT',{delta});
    if(r.ok){toast(`${acao==='venda'?'Venda':'Entrada'} registrada!`);carregarVariantes();carregarEstoque();}
    else toast(r.msg||'Erro','danger');
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

function showVarianteModal(titulo, tam, num, label, qty, isSel, okFn) {
  G('varTitulo').textContent = titulo;
  G('varBody').innerHTML = `
    <div class="mb-2"><label class="form-label-sm">Tamanho (PP/P/M/G/GG/XGG...)</label><input id="v_tam" class="form-control form-control-sm" value="${tam||''}"></div>
    ${isSel?`<div class="mb-2"><label class="form-label-sm">Número da Camisa</label><input id="v_num" class="form-control form-control-sm" value="${num||''}"></div>`:''}
    <div class="mb-2"><label class="form-label-sm">Quantidade</label><input id="v_qty" class="form-control form-control-sm text-center fw-bold fs-5" type="number" value="${qty}" min="0"></div>
  `;
  const modal = new bootstrap.Modal(G('modalVariante'));
  G('varOk').onclick = okFn;
  modal.show();
  setTimeout(()=>G('v_tam')?.focus(),300);
}

// ════════════════════════════════════════════════════════
// E-MAILS
// ════════════════════════════════════════════════════════
async function gerarEmailDirecao() {
  const d = await api('/api/email/direcao');
  G('emailOutput').value = d.texto; toast('E-mail gerado!');
}
async function gerarEmailTransbaby() {
  const d = await api('/api/email/transbaby');
  G('emailOutput').value = d.texto; toast('E-mail gerado!');
}
function copiarEmail() {
  const txt = G('emailOutput');
  txt.select(); document.execCommand('copy');
  toast('Texto copiado para a área de transferência!');
}

async function carregarAssinaturas() {
  const d = await api('/api/config');
  if(G('ass_dir')) G('ass_dir').value = d.assinatura_direcao||'';
  if(G('ass_trn')) G('ass_trn').value = d.assinatura_trans||'';
}
async function salvarAssinaturas() {
  await api('/api/config','POST',{assinatura_direcao:G('ass_dir').value, assinatura_trans:G('ass_trn').value});
  toast('Assinaturas salvas!');
}

// ════════════════════════════════════════════════════════
// CONFIGURAÇÕES
// ════════════════════════════════════════════════════════
async function carregarConfig() {
  carregarUsuarios();
  ['modalidades','categorias','naipes'].forEach(t=>carregarListas(t));
}

async function carregarUsuarios() {
  const rows = await api('/api/usuarios');
  const tbody = G('usersBody');
  if(!tbody) return;
  tbody.innerHTML = '';
  rows.forEach(r => {
    tbody.innerHTML += `<tr>
      <td>${r.user}</td><td><span class="badge ${r.nivel==='admin'?'bg-danger':'bg-secondary'}">${r.nivel}</span></td>
      <td>
        <button class="btn btn-sm btn-secondary btn-act" onclick="alterarSenha('${r.user}')"><i class="fas fa-key"></i></button>
        <button class="btn btn-sm btn-danger btn-act" onclick="excluirUsuario('${r.user}')"><i class="fas fa-trash"></i></button>
      </td></tr>`;
  });
}

function novoUsuario() {
  showModal('Novo Usuário', `
    <div class="mb-2"><label class="form-label-sm">Usuário</label><input id="m_user" class="form-control form-control-sm"></div>
    <div class="mb-2"><label class="form-label-sm">Senha</label><input id="m_pass" type="password" class="form-control form-control-sm"></div>
    <div class="mb-2"><label class="form-label-sm">Nível</label><select id="m_nivel" class="form-select form-select-sm"><option>usuario</option><option>admin</option></select></div>
  `, async () => {
    const fd=new FormData(); fd.append('usuario',G('m_user').value); fd.append('senha',G('m_pass').value);
    const r = await fetch('/cadastro',{method:'POST',body:fd}).then(r=>r.json());
    if(r.ok){toast('Usuário criado!');carregarUsuarios();}else toast(r.msg,'danger');
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

function alterarSenha(user) {
  showModal(`Alterar senha — ${user}`, `
    <div class="mb-2"><label class="form-label-sm">Nova Senha</label><input id="m_p1" type="password" class="form-control form-control-sm"></div>
    <div class="mb-2"><label class="form-label-sm">Confirmar Senha</label><input id="m_p2" type="password" class="form-control form-control-sm"></div>
  `, async () => {
    if(G('m_p1').value!==G('m_p2').value) return toast('Senhas não conferem.','danger');
    await api(`/api/usuarios/${user}`,'PUT',{senha:G('m_p1').value});
    toast('Senha alterada!');
    bootstrap.Modal.getInstance(G('modalGenerico'))?.hide();
  });
}

async function excluirUsuario(user) {
  if (!confirm(`Excluir usuário "${user}"?`)) return;
  const r = await api(`/api/usuarios/${user}`,'DELETE');
  if(r.ok) toast('Excluído.');
  else toast(r.msg,'danger');
  carregarUsuarios();
}

// LISTAS
async function carregarListas(tabela) {
  const rows = await api(`/api/listas/${tabela}`);
  const el = G(`lista_${tabela}`);
  if (!el) return;
  el.innerHTML = `
    <div class="d-flex gap-2 mb-2">
      <input id="inp_${tabela}" class="form-control form-control-sm" placeholder="Novo item..." style="max-width:200px">
      <button class="btn btn-azul btn-sm" onclick="addLista('${tabela}')"><i class="fas fa-plus"></i></button>
    </div>
    <table class="table table-sm table-hover">
      <thead class="thead-azul"><tr><th>Nome</th><th style="width:80px">Ação</th></tr></thead>
      <tbody>${rows.map(r=>`<tr><td>${r.nome}</td><td><button class="btn btn-danger btn-sm btn-act" onclick="delLista('${tabela}',${r.id},'${r.nome}')"><i class="fas fa-trash"></i></button></td></tr>`).join('')}</tbody>
    </table>`;
  G(`inp_${tabela}`)?.addEventListener('keydown', e=>{ if(e.key==='Enter') addLista(tabela); });
}

async function addLista(tabela) {
  const inp = G(`inp_${tabela}`);
  const nome = inp?.value.trim();
  if (!nome) return;
  const r = await api(`/api/listas/${tabela}`,'POST',{nome});
  if(r.ok){toast(`${nome} adicionado!`);inp.value='';carregarListas(tabela);}
  else toast(r.msg,'danger');
}

async function delLista(tabela, id, nome) {
  if (!confirm(`Excluir "${nome}"?`)) return;
  await api(`/api/listas/${tabela}/${id}`,'DELETE');
  toast('Excluído.'); carregarListas(tabela);
}

// ════════════════════════════════════════════════════════
// MODAL GENÉRICO
// ════════════════════════════════════════════════════════
function showModal(titulo, html, okFn) {
  G('modalTitulo').textContent = titulo;
  G('modalBody').innerHTML = html;
  G('modalOk').onclick = okFn;
  new bootstrap.Modal(G('modalGenerico')).show();
  setTimeout(()=>G('modalBody').querySelector('input')?.focus(),300);
}

// ════════════════════════════════════════════════════════
// ATALHOS DE TECLADO
// ════════════════════════════════════════════════════════
document.addEventListener('keydown', e => {
  // Enter nos inputs do formulário de jogo
  if (e.key==='Enter') {
    const order = ['jg_d','jg_h','jg_ret','jg_comp','jg_adv','jg_local'];
    const idx = order.indexOf(document.activeElement?.id);
    if (idx>=0 && idx<order.length-1) { e.preventDefault(); G(order[idx+1])?.focus(); }
    else if (idx===order.length-1) { e.preventDefault(); addJogo(); }
  }
});
