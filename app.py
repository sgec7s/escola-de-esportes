from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
import sqlite3, os, io, traceback
from datetime import datetime, timedelta
from fpdf import FPDF
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "c7s_sge_2026_secret")

# ── Caminho do banco (variável de ambiente para deploy) ──────
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "SGE_MasterPro_Web.db"))
NOME_ESCOLA  = "COLÉGIO 7 DE SETEMBRO - NGS"
NOME_SISTEMA = "SGE Master Pro C7S"

# ─────────────────────────────────────────────────────────────
# BANCO DE DADOS
# ─────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db(); c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS usuarios (user TEXT PRIMARY KEY, senha TEXT, nivel TEXT DEFAULT 'usuario')")
    c.execute("""CREATE TABLE IF NOT EXISTS atletas
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, mod TEXT, cat TEXT, naipe TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS tecnicos
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, mod TEXT, cat TEXT, naipe TEXT, cargo TEXT DEFAULT 'Técnico')""")
    c.execute("""CREATE TABLE IF NOT EXISTS jogos
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, hora TEXT, mod TEXT, cat TEXT,
                  adv TEXT, comp TEXT, tipo TEXT, local TEXT, saida TEXT,
                  retorno TEXT DEFAULT '', placar_c7s TEXT DEFAULT '', placar_adv TEXT DEFAULT '')""")
    c.execute("""CREATE TABLE IF NOT EXISTS convocacoes
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, jogo_id INTEGER, atleta_id INTEGER,
                  status TEXT DEFAULT 'Convocado', UNIQUE(jogo_id, atleta_id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS modalidades (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT UNIQUE)""")
    c.execute("""CREATE TABLE IF NOT EXISTS categorias  (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT UNIQUE)""")
    c.execute("""CREATE TABLE IF NOT EXISTS naipes      (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT UNIQUE)""")
    for m in ["Futsal","Vôlei","Basquete","Handebol"]:
        c.execute("INSERT OR IGNORE INTO modalidades(nome) VALUES(?)",(m,))
    for cat in ["Sub-12","Sub-14","Sub-15","Sub-17","Livre"]:
        c.execute("INSERT OR IGNORE INTO categorias(nome) VALUES(?)",(cat,))
    for n in ["Masculino","Feminino"]:
        c.execute("INSERT OR IGNORE INTO naipes(nome) VALUES(?)",(n,))

    # Estoque
    c.execute("PRAGMA table_info(estoque)")
    cols = [r[1] for r in c.fetchall()]
    if "tamanho" in cols or "quantidade" in cols:
        c.execute("ALTER TABLE estoque RENAME TO estoque_legado")
        c.execute("CREATE TABLE estoque (id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT, nome TEXT, estoque_minimo INTEGER DEFAULT 5)")
        c.execute("INSERT OR IGNORE INTO estoque(tipo,nome,estoque_minimo) SELECT DISTINCT tipo,nome,5 FROM estoque_legado")
        conn.commit()
    c.execute("PRAGMA table_info(estoque)")
    cols = [r[1] for r in c.fetchall()]
    if not cols:
        c.execute("CREATE TABLE IF NOT EXISTS estoque (id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT, nome TEXT, estoque_minimo INTEGER DEFAULT 5)")
    if "estoque_minimo" not in cols:
        try: c.execute("ALTER TABLE estoque ADD COLUMN estoque_minimo INTEGER DEFAULT 5")
        except: pass
    c.execute("""CREATE TABLE IF NOT EXISTS estoque_variantes
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, estoque_id INTEGER,
                  tamanho TEXT DEFAULT '', numero TEXT DEFAULT '', quantidade INTEGER DEFAULT 0)""")
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='estoque_legado'")
    if c.fetchone():
        c.execute("""INSERT INTO estoque_variantes(estoque_id,tamanho,numero,quantidade)
                     SELECT e.id,l.tamanho,l.numero,l.quantidade FROM estoque_legado l
                     JOIN estoque e ON e.tipo=l.tipo AND e.nome=l.nome WHERE l.tamanho!='' OR l.quantidade>0""")
        c.execute("DROP TABLE estoque_legado"); conn.commit()

    c.execute("CREATE TABLE IF NOT EXISTS config (chave TEXT PRIMARY KEY, valor TEXT)")
    c.execute("INSERT OR IGNORE INTO config VALUES('assinatura_direcao','Atenciosamente,\nCoordenação de Cursos Livres\nCOLÉGIO 7 DE SETEMBRO - NGS')")
    c.execute("INSERT OR IGNORE INTO config VALUES('assinatura_trans','Atenciosamente,\nCoordenação de Cursos Livres\nCOLÉGIO 7 DE SETEMBRO - NGS')")
    c.execute("INSERT OR IGNORE INTO usuarios VALUES('admin','c7s2026','admin')")
    c.execute("INSERT OR IGNORE INTO usuarios VALUES('italo','esporte','admin')")
    conn.commit(); conn.close()

# ── Auth decorator ───────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def parse_data(s):
    try: return datetime.strptime(s, "%d/%m/%Y").date()
    except: return datetime.max.date()

# ─────────────────────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────────────────────
@app.route("/login", methods=["GET","POST"])
@app.route("/", methods=["GET","POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        u = request.form.get("usuario","").strip()
        s = request.form.get("senha","").strip()
        conn = get_db(); c = conn.cursor()
        c.execute("SELECT user,nivel FROM usuarios WHERE user=? AND senha=?",(u,s))
        row = c.fetchone(); conn.close()
        if row:
            session["user"] = row["user"]
            session["nivel"] = row["nivel"]
            return redirect(url_for("dashboard"))
        error = "Usuário ou senha inválidos."
    return render_template("login.html", error=error, nome_escola=NOME_ESCOLA)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/cadastro", methods=["POST"])
def cadastro():
    u = request.form.get("usuario","").strip()
    s = request.form.get("senha","").strip()
    if not u or not s:
        return jsonify(ok=False, msg="Preencha todos os campos.")
    conn = get_db(); c = conn.cursor()
    try:
        c.execute("INSERT INTO usuarios VALUES(?,?,'usuario')",(u,s))
        conn.commit(); conn.close()
        return jsonify(ok=True, msg="Cadastrado com sucesso! Faça login.")
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify(ok=False, msg="Usuário já existe.")

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT nome FROM modalidades ORDER BY nome")
    mods = [r[0] for r in c.fetchall()]
    c.execute("SELECT nome FROM categorias ORDER BY nome")
    cats = [r[0] for r in c.fetchall()]
    c.execute("SELECT nome FROM naipes ORDER BY nome")
    nais = [r[0] for r in c.fetchall()]
    conn.close()
    return render_template("dashboard.html",
        nome_escola=NOME_ESCOLA, nome_sistema=NOME_SISTEMA,
        user=session["user"], nivel=session.get("nivel","usuario"),
        modalidades=mods, categorias=cats, naipes=nais)

# ─────────────────────────────────────────────────────────────
# API — LISTAS (modalidades/categorias/naipes)
# ─────────────────────────────────────────────────────────────
@app.route("/api/listas/<tabela>", methods=["GET"])
@login_required
def lista_get(tabela):
    if tabela not in ("modalidades","categorias","naipes"):
        return jsonify([])
    conn = get_db(); c = conn.cursor()
    c.execute(f"SELECT id,nome FROM {tabela} ORDER BY nome")
    rows = [dict(r) for r in c.fetchall()]; conn.close()
    return jsonify(rows)

@app.route("/api/listas/<tabela>", methods=["POST"])
@login_required
def lista_add(tabela):
    if tabela not in ("modalidades","categorias","naipes"):
        return jsonify(ok=False, msg="Tabela inválida.")
    nome = (request.json or {}).get("nome","").strip()
    if not nome: return jsonify(ok=False, msg="Informe o nome.")
    conn = get_db(); c = conn.cursor()
    try:
        c.execute(f"INSERT INTO {tabela}(nome) VALUES(?)",(nome,))
        conn.commit(); new_id = c.lastrowid; conn.close()
        return jsonify(ok=True, id=new_id, nome=nome)
    except sqlite3.IntegrityError:
        conn.close(); return jsonify(ok=False, msg="Já existe.")

@app.route("/api/listas/<tabela>/<int:item_id>", methods=["PUT","DELETE"])
@login_required
def lista_edit(tabela, item_id):
    if tabela not in ("modalidades","categorias","naipes"):
        return jsonify(ok=False)
    conn = get_db(); c = conn.cursor()
    if request.method == "DELETE":
        c.execute(f"DELETE FROM {tabela} WHERE id=?",(item_id,))
        conn.commit(); conn.close(); return jsonify(ok=True)
    nome = (request.json or {}).get("nome","").strip()
    c.execute(f"UPDATE {tabela} SET nome=? WHERE id=?",(nome,item_id))
    conn.commit(); conn.close(); return jsonify(ok=True)

# ─────────────────────────────────────────────────────────────
# API — ATLETAS
# ─────────────────────────────────────────────────────────────
@app.route("/api/atletas", methods=["GET"])
@login_required
def atletas_get():
    m = request.args.get("mod",""); c = request.args.get("cat",""); n = request.args.get("naipe","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT id,nome,mod,cat,naipe FROM atletas WHERE mod=? AND cat=? AND naipe=? ORDER BY nome",(m,c,n))
    rows = [dict(r) for r in cur.fetchall()]; conn.close()
    return jsonify(rows)

@app.route("/api/atletas", methods=["POST"])
@login_required
def atleta_add():
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    c.execute("INSERT INTO atletas(nome,mod,cat,naipe) VALUES(?,?,?,?)",
              (d.get("nome",""), d.get("mod",""), d.get("cat",""), d.get("naipe","")))
    conn.commit(); new_id = c.lastrowid; conn.close()
    return jsonify(ok=True, id=new_id)

@app.route("/api/atletas/<int:aid>", methods=["PUT","DELETE"])
@login_required
def atleta_edit(aid):
    conn = get_db(); c = conn.cursor()
    if request.method == "DELETE":
        c.execute("DELETE FROM atletas WHERE id=?",(aid,)); conn.commit(); conn.close()
        return jsonify(ok=True)
    d = request.json or {}
    c.execute("UPDATE atletas SET nome=?,mod=?,cat=?,naipe=? WHERE id=?",
              (d.get("nome"),d.get("mod"),d.get("cat"),d.get("naipe"),aid))
    conn.commit(); conn.close(); return jsonify(ok=True)

# ─────────────────────────────────────────────────────────────
# API — TÉCNICOS
# ─────────────────────────────────────────────────────────────
@app.route("/api/tecnicos", methods=["GET"])
@login_required
def tecnicos_get():
    m = request.args.get("mod",""); c = request.args.get("cat",""); n = request.args.get("naipe","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT id,nome,cargo,mod,cat,naipe FROM tecnicos WHERE mod=? AND cat=? AND naipe=? ORDER BY nome",(m,c,n))
    rows = [dict(r) for r in cur.fetchall()]; conn.close()
    return jsonify(rows)

@app.route("/api/tecnicos", methods=["POST"])
@login_required
def tecnico_add():
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    c.execute("INSERT INTO tecnicos(nome,mod,cat,naipe,cargo) VALUES(?,?,?,?,?)",
              (d.get("nome"),d.get("mod"),d.get("cat"),d.get("naipe"),d.get("cargo","Técnico")))
    conn.commit(); new_id = c.lastrowid; conn.close()
    return jsonify(ok=True, id=new_id)

@app.route("/api/tecnicos/<int:tid>", methods=["PUT","DELETE"])
@login_required
def tecnico_edit(tid):
    conn = get_db(); c = conn.cursor()
    if request.method == "DELETE":
        c.execute("DELETE FROM tecnicos WHERE id=?",(tid,)); conn.commit(); conn.close()
        return jsonify(ok=True)
    d = request.json or {}
    c.execute("UPDATE tecnicos SET nome=?,cargo=?,mod=?,cat=?,naipe=? WHERE id=?",
              (d.get("nome"),d.get("cargo"),d.get("mod"),d.get("cat"),d.get("naipe"),tid))
    conn.commit(); conn.close(); return jsonify(ok=True)

# ─────────────────────────────────────────────────────────────
# API — JOGOS
# ─────────────────────────────────────────────────────────────
@app.route("/api/jogos", methods=["GET"])
@login_required
def jogos_get():
    m = request.args.get("mod",""); c_cat = request.args.get("cat","")
    todos = request.args.get("todos","false") == "true"
    conn = get_db(); cur = conn.cursor()
    if todos:
        cur.execute("""SELECT id,data,hora,mod,cat,adv,comp,tipo,local,saida,retorno,
                              placar_c7s||CASE WHEN placar_c7s!='' THEN ' x ' ELSE '' END||placar_adv AS placar
                       FROM jogos ORDER BY data ASC""")
    else:
        cur.execute("""SELECT id,data,hora,mod,cat,adv,comp,tipo,local,saida,retorno,
                              placar_c7s||CASE WHEN placar_c7s!='' THEN ' x ' ELSE '' END||placar_adv AS placar
                       FROM jogos WHERE mod=? AND cat=? ORDER BY data ASC""",(m,c_cat))
    rows = [dict(r) for r in cur.fetchall()]; conn.close()
    rows.sort(key=lambda r: parse_data(r["data"]))
    return jsonify(rows)

@app.route("/api/jogos", methods=["POST"])
@login_required
def jogo_add():
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    c.execute("""INSERT INTO jogos(data,hora,mod,cat,adv,comp,tipo,local,saida,retorno)
                 VALUES(?,?,?,?,?,?,?,?,?,?)""",
              (d.get("data"),d.get("hora"),d.get("mod"),d.get("cat"),
               d.get("adv"),d.get("comp"),d.get("tipo"),d.get("local"),
               d.get("saida","N/A"),d.get("retorno","A definir")))
    conn.commit(); new_id = c.lastrowid; conn.close()
    return jsonify(ok=True, id=new_id)

@app.route("/api/jogos/<int:jid>", methods=["GET","PUT","DELETE"])
@login_required
def jogo_edit(jid):
    conn = get_db(); c = conn.cursor()
    if request.method == "GET":
        c.execute("SELECT * FROM jogos WHERE id=?",(jid,))
        row = c.fetchone(); conn.close()
        return jsonify(dict(row) if row else {})
    if request.method == "DELETE":
        c.execute("DELETE FROM jogos WHERE id=?",(jid,)); conn.commit(); conn.close()
        return jsonify(ok=True)
    d = request.json or {}
    c.execute("""UPDATE jogos SET data=?,hora=?,adv=?,comp=?,tipo=?,local=?,retorno=?,mod=?,cat=?
                 WHERE id=?""",
              (d.get("data"),d.get("hora"),d.get("adv"),d.get("comp"),d.get("tipo"),
               d.get("local"),d.get("retorno"),d.get("mod"),d.get("cat"),jid))
    conn.commit(); conn.close(); return jsonify(ok=True)

@app.route("/api/jogos/<int:jid>/placar", methods=["PUT"])
@login_required
def jogo_placar(jid):
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    c.execute("UPDATE jogos SET placar_c7s=?,placar_adv=? WHERE id=?",(d.get("c7s",""),d.get("adv",""),jid))
    conn.commit(); conn.close(); return jsonify(ok=True)

# ─────────────────────────────────────────────────────────────
# API — CONVOCAÇÃO
# ─────────────────────────────────────────────────────────────
@app.route("/api/convocacao/<int:jid>", methods=["GET"])
@login_required
def convocacao_get(jid):
    m = request.args.get("mod",""); cat = request.args.get("cat",""); n = request.args.get("naipe","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT id,nome FROM atletas WHERE mod=? AND cat=? AND naipe=? ORDER BY nome",(m,cat,n))
    atletas = cur.fetchall()
    result = []
    for at in atletas:
        cur.execute("SELECT status FROM convocacoes WHERE jogo_id=? AND atleta_id=?",(jid,at["id"]))
        row = cur.fetchone(); status = row["status"] if row else "Convocado"
        if not row:
            cur.execute("INSERT OR IGNORE INTO convocacoes(jogo_id,atleta_id,status) VALUES(?,?,?)",(jid,at["id"],"Convocado"))
        result.append({"id":at["id"],"nome":at["nome"],"status":status})
    conn.commit(); conn.close()
    return jsonify(result)

@app.route("/api/convocacao/<int:jid>/<int:aid>", methods=["PUT"])
@login_required
def convocacao_status(jid, aid):
    status = (request.json or {}).get("status","Convocado")
    conn = get_db(); c = conn.cursor()
    c.execute("UPDATE convocacoes SET status=? WHERE jogo_id=? AND atleta_id=?",(status,jid,aid))
    conn.commit(); conn.close(); return jsonify(ok=True)

# ─────────────────────────────────────────────────────────────
# API — ESTATÍSTICAS
# ─────────────────────────────────────────────────────────────
@app.route("/api/estatisticas", methods=["GET"])
@login_required
def estatisticas():
    m = request.args.get("mod",""); cat = request.args.get("cat","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT data,adv,tipo,placar_c7s,placar_adv FROM jogos WHERE mod=? AND cat=? AND placar_c7s!='' ORDER BY data ASC",(m,cat))
    jogos = cur.fetchall(); conn.close()
    vit=emp=der=gp=gc=0; rows=[]
    for j in jogos:
        try:
            pi,ai = int(j["placar_c7s"]),int(j["placar_adv"]); gp+=pi; gc+=ai
            if pi>ai: res="Vitória"; vit+=1
            elif pi==ai: res="Empate"; emp+=1
            else: res="Derrota"; der+=1
            rows.append({"data":j["data"],"adv":j["adv"],"tipo":j["tipo"],"placar":f"{pi} x {ai}","res":res})
        except: pass
    total = vit+emp+der
    aproveitamento = round((vit/total)*100,1) if total>0 else 0
    return jsonify({"vitorias":vit,"empates":emp,"derrotas":der,"gols_pro":gp,"gols_contra":gc,
                    "total":total,"aproveitamento":aproveitamento,"saldo":gp-gc,"jogos":rows})

# ─────────────────────────────────────────────────────────────
# API — ESTOQUE
# ─────────────────────────────────────────────────────────────
@app.route("/api/estoque", methods=["GET"])
@login_required
def estoque_get():
    tipo = request.args.get("tipo","Escolinha")
    conn = get_db(); cur = conn.cursor()
    cur.execute("""SELECT e.id,e.nome,e.estoque_minimo,COALESCE(SUM(v.quantidade),0) as total
                   FROM estoque e LEFT JOIN estoque_variantes v ON v.estoque_id=e.id
                   WHERE e.tipo=? GROUP BY e.id ORDER BY e.nome""", (tipo,))
    rows = []
    for r in cur.fetchall():
        qty = r["total"]; minimo = r["estoque_minimo"]
        if qty == 0: status = "zero"
        elif qty/max(minimo,1) > 1.0: status = "ok"
        elif qty/max(minimo,1) > 0.5: status = "baixo"
        else: status = "critico"
        rows.append({"id":r["id"],"nome":r["nome"],"minimo":minimo,"total":qty,"status":status})
    conn.close(); return jsonify(rows)

@app.route("/api/estoque", methods=["POST"])
@login_required
def estoque_add():
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    try:
        c.execute("INSERT INTO estoque(tipo,nome,estoque_minimo) VALUES(?,?,?)",
                  (d.get("tipo"),d.get("nome"),d.get("minimo",5)))
        conn.commit(); new_id = c.lastrowid; conn.close()
        return jsonify(ok=True, id=new_id)
    except Exception as e:
        conn.close(); return jsonify(ok=False, msg=str(e))

@app.route("/api/estoque/<int:eid>", methods=["PUT","DELETE"])
@login_required
def estoque_edit(eid):
    conn = get_db(); c = conn.cursor()
    if request.method == "DELETE":
        c.execute("DELETE FROM estoque_variantes WHERE estoque_id=?",(eid,))
        c.execute("DELETE FROM estoque WHERE id=?",(eid,)); conn.commit(); conn.close()
        return jsonify(ok=True)
    d = request.json or {}
    c.execute("UPDATE estoque SET nome=?,estoque_minimo=? WHERE id=?",(d.get("nome"),d.get("minimo",5),eid))
    conn.commit(); conn.close(); return jsonify(ok=True)

@app.route("/api/estoque/<int:eid>/variantes", methods=["GET"])
@login_required
def variantes_get(eid):
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT e.nome,e.estoque_minimo FROM estoque e WHERE e.id=?",(eid,))
    unif = cur.fetchone()
    cur.execute("SELECT id,tamanho,numero,quantidade FROM estoque_variantes WHERE estoque_id=? ORDER BY tamanho,numero",(eid,))
    rows = []
    minimo = unif["estoque_minimo"] if unif else 5
    for r in cur.fetchall():
        qty = r["quantidade"]
        if qty==0: status="zero"
        elif qty/max(minimo,1)>1.0: status="ok"
        elif qty/max(minimo,1)>0.5: status="baixo"
        else: status="critico"
        rows.append({"id":r["id"],"tamanho":r["tamanho"],"numero":r["numero"],"quantidade":qty,"status":status})
    conn.close()
    return jsonify({"nome":unif["nome"] if unif else "","minimo":minimo,"variantes":rows})

@app.route("/api/variantes", methods=["POST"])
@login_required
def variante_add():
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    c.execute("INSERT INTO estoque_variantes(estoque_id,tamanho,numero,quantidade) VALUES(?,?,?,?)",
              (d.get("estoque_id"),d.get("tamanho",""),d.get("numero",""),d.get("quantidade",0)))
    conn.commit(); new_id = c.lastrowid; conn.close()
    return jsonify(ok=True, id=new_id)

@app.route("/api/variantes/<int:vid>", methods=["PUT","DELETE"])
@login_required
def variante_edit(vid):
    conn = get_db(); c = conn.cursor()
    if request.method == "DELETE":
        c.execute("DELETE FROM estoque_variantes WHERE id=?",(vid,)); conn.commit(); conn.close()
        return jsonify(ok=True)
    d = request.json or {}
    if "delta" in d:
        c.execute("SELECT quantidade FROM estoque_variantes WHERE id=?",(vid,))
        row = c.fetchone()
        if not row: conn.close(); return jsonify(ok=False,msg="Não encontrado.")
        nova = row["quantidade"] + d["delta"]
        if nova < 0: conn.close(); return jsonify(ok=False,msg=f"Estoque insuficiente! Disponível: {row['quantidade']}")
        c.execute("UPDATE estoque_variantes SET quantidade=? WHERE id=?",(nova,vid))
    else:
        c.execute("UPDATE estoque_variantes SET tamanho=?,numero=?,quantidade=? WHERE id=?",
                  (d.get("tamanho"),d.get("numero"),d.get("quantidade"),vid))
    conn.commit(); conn.close(); return jsonify(ok=True)

@app.route("/api/estoque/numeros_disponiveis", methods=["GET"])
@login_required
def numeros_disponiveis():
    conn = get_db(); cur = conn.cursor()
    cur.execute("""SELECT e.nome,ev.numero,ev.tamanho,ev.quantidade
                   FROM estoque e JOIN estoque_variantes ev ON ev.estoque_id=e.id
                   WHERE e.tipo='Selecao' AND ev.numero!='' AND ev.quantidade>0
                   ORDER BY e.nome, CAST(ev.numero AS INTEGER)""")
    rows = [dict(r) for r in cur.fetchall()]; conn.close()
    return jsonify(rows)

# ─────────────────────────────────────────────────────────────
# API — CONFIGURAÇÕES
# ─────────────────────────────────────────────────────────────
@app.route("/api/config", methods=["GET"])
@login_required
def config_get():
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT chave,valor FROM config"); rows = {r["chave"]:r["valor"] for r in cur.fetchall()}; conn.close()
    return jsonify(rows)

@app.route("/api/config", methods=["POST"])
@login_required
def config_save():
    d = request.json or {}
    conn = get_db(); c = conn.cursor()
    for chave, valor in d.items():
        c.execute("INSERT OR REPLACE INTO config VALUES(?,?)",(chave,valor))
    conn.commit(); conn.close(); return jsonify(ok=True)

@app.route("/api/usuarios", methods=["GET"])
@login_required
def usuarios_get():
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT user,nivel FROM usuarios ORDER BY user")
    rows = [dict(r) for r in c.fetchall()]; conn.close()
    return jsonify(rows)

@app.route("/api/usuarios/<usuario>", methods=["PUT","DELETE"])
@login_required
def usuario_edit(usuario):
    conn = get_db(); c = conn.cursor()
    if request.method == "DELETE":
        c.execute("SELECT COUNT(*) as cnt FROM usuarios"); total = c.fetchone()["cnt"]
        if total <= 1: conn.close(); return jsonify(ok=False,msg="Não é possível excluir o único usuário.")
        c.execute("DELETE FROM usuarios WHERE user=?",(usuario,)); conn.commit(); conn.close()
        return jsonify(ok=True)
    d = request.json or {}
    if "senha" in d:
        c.execute("UPDATE usuarios SET senha=? WHERE user=?",(d["senha"],usuario))
    if "nivel" in d:
        c.execute("UPDATE usuarios SET nivel=? WHERE user=?",(d["nivel"],usuario))
    conn.commit(); conn.close(); return jsonify(ok=True)

# ─────────────────────────────────────────────────────────────
# GERAÇÃO DE TEXTOS
# ─────────────────────────────────────────────────────────────
def _calc_hora_saida(hora_jogo, ant):
    try:
        if ant in ["1h antes","2h antes"]:
            h = datetime.strptime(hora_jogo,"%H:%M") - timedelta(hours=1 if ant=="1h antes" else 2)
            return h.strftime("%H:%M")
    except: pass
    return hora_jogo

def _get_todos_futuros():
    conn = get_db(); cur = conn.cursor()
    cur.execute("""SELECT id,data,hora,adv,local,tipo,comp,saida,retorno,mod,cat,
                          placar_c7s||CASE WHEN placar_c7s!='' THEN ' x ' ELSE '' END||placar_adv as placar
                   FROM jogos""")
    todos = cur.fetchall(); conn.close()
    futuros = []
    hoje = datetime.now().date()
    for r in todos:
        try:
            dt = datetime.strptime(f"{r['data']} {r['hora']}", "%d/%m/%Y %H:%M")
            if dt.date() >= hoje:
                futuros.append(dict(r, dt_obj=dt))
        except: pass
    futuros.sort(key=lambda x: x["dt_obj"]); return futuros

@app.route("/api/email/direcao", methods=["GET"])
@login_required
def email_direcao():
    jogos = _get_todos_futuros()
    total = len(jogos)
    tem_casa = any(j["tipo"]=="CASA" for j in jogos)
    tem_fora = any(j["tipo"]=="FORA" for j in jogos)
    if tem_casa and tem_fora: desc = "dentro e fora dos nossos domínios"
    elif tem_casa: desc = "dentro dos nossos domínios"
    elif tem_fora: desc = "fora dos nossos domínios"
    else: desc = "previstos"

    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT valor FROM config WHERE chave='assinatura_direcao'")
    ass_row = cur.fetchone(); conn.close()
    ass = ass_row["valor"] if ass_row else ""

    txt = f"Prezados,\n\nInformamos que teremos {total} jogo{'s' if total!=1 else ''} essa semana, {desc}.\n\n"
    casa = [j for j in jogos if j["tipo"]=="CASA"]
    fora = [j for j in jogos if j["tipo"]=="FORA"]
    if casa:
        txt += "━━━  JOGOS EM CASA  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        for j in casa:
            ret = j["retorno"] if j["retorno"] and j["retorno"] not in ("A definir","") else "Ao término da partida"
            txt += f"  Data          : {j['data']}\n  Horário       : {j['hora']}h\n"
            txt += f"  Modalidade    : {j['mod']} {j['cat']}\n  Competição    : {j['comp']}\n"
            txt += f"  Confronto     : C7S x {j['adv']}\n  Local/Quadra  : {j['local']}\n  Retorno       : {ret}\n\n"
        txt += "⚠️  Nos jogos em casa, solicitamos que a Direção providencie a limpeza e preparação das quadras com antecedência.\n\n"
    if fora:
        txt += "━━━  JOGOS FORA DE CASA  ━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        for j in fora:
            hs = _calc_hora_saida(j["hora"],j["saida"])
            ret = j["retorno"] if j["retorno"] and j["retorno"] not in ("A definir","") else "A confirmar"
            txt += f"  Data            : {j['data']}\n  Horário do Jogo : {j['hora']}h\n"
            txt += f"  Modalidade      : {j['mod']} {j['cat']}\n  Competição      : {j['comp']}\n"
            txt += f"  Confronto       : C7S x {j['adv']}\n  Destino         : {j['local']}\n"
            txt += f"  Saída (C7S)     : {hs}h\n  Retorno         : {ret}\n\n"
    txt += ass
    return jsonify(texto=txt)

@app.route("/api/email/transbaby", methods=["GET"])
@login_required
def email_transbaby():
    jogos = [j for j in _get_todos_futuros() if j["tipo"]=="FORA"]
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT valor FROM config WHERE chave='assinatura_trans'")
    ass_row = cur.fetchone(); conn.close()
    ass = ass_row["valor"] if ass_row else ""
    txt = "Prezados,\n\nEsperamos que estejam bem.\n\nGostaríamos de solicitar os transportes da semana para as nossas seleções esportivas, conforme o cronograma de competições abaixo:\n\n"
    if not jogos:
        txt += "Não há jogos fora de casa previstos para este período.\n\n"
    else:
        for i,j in enumerate(jogos,1):
            hs = _calc_hora_saida(j["hora"],j["saida"])
            ret = j["retorno"] if j["retorno"] and j["retorno"] not in ("A definir","") else "A confirmar"
            txt += f"{'─'*44}\nVIAGEM {i}\n\n"
            txt += f"  Jogo              : C7S x {j['adv']}\n  Modalidade        : {j['mod']} {j['cat']}\n"
            txt += f"  Competição        : {j['comp']}\n  Data              : {j['data']}\n"
            txt += f"  Local de Saída    : C7S Centro\n  Horário de Saída  : {hs}h\n"
            txt += f"  Destino (Jogo)    : {j['local']}\n  Horário do Jogo   : {j['hora']}h\n"
            txt += f"  Horário de Retorno: {ret}\n\n"
    txt += f"{'─'*44}\n\n{ass}"
    return jsonify(texto=txt)

# ─────────────────────────────────────────────────────────────
# PDF GERAÇÃO
# ─────────────────────────────────────────────────────────────
class PDF_Elite(FPDF):
    def header(self):
        self.set_font("Arial","B",16); self.set_text_color(34,28,137)
        self.cell(0,9,NOME_ESCOLA,border=0,ln=1,align="C")
        self.set_font("Arial","",9); self.set_text_color(100,100,100)
        self.cell(0,5,"Sistema de Gestao Esportiva - Coordenacao de Cursos Livres",border=0,ln=1,align="C")
        self.set_draw_color(242,179,26); self.set_line_width(0.8)
        self.line(10,28,200,28); self.ln(8)
    def footer(self):
        self.set_y(-15); self.set_font("Arial","I",8); self.set_text_color(150,150,150)
        self.cell(0,10,f'Doc. Oficial C7S - {datetime.now().strftime("%d/%m/%Y %H:%M")} - Pag {self.page_no()}/{{nb}}',border=0,ln=0,align="C")

@app.route("/download/pdf/atletas/<tipo>")
@login_required
def pdf_atletas(tipo):
    m = request.args.get("mod",""); c = request.args.get("cat",""); n = request.args.get("naipe","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT nome FROM atletas WHERE mod=? AND cat=? AND naipe=? ORDER BY nome",(m,c,n))
    atletas = cur.fetchall()
    cur.execute("SELECT nome,cargo FROM tecnicos WHERE mod=? AND cat=? AND naipe=? ORDER BY nome",(m,c,n))
    tecs = cur.fetchall(); conn.close()
    if not atletas:
        return "Nenhum atleta encontrado.", 404
    pdf = PDF_Elite(); pdf.alias_nb_pages(); pdf.add_page()
    t_doc = "LISTA OFICIAL VISITANTE" if tipo=="visitante" else "DISPENSA - EDUCACAO FISICA"
    pdf.set_font("Arial","B",14); pdf.set_text_color(34,28,137)
    pdf.cell(190,10,t_doc,ln=1,align="C")
    pdf.set_font("Arial","B",11); pdf.set_text_color(74,74,106)
    pdf.cell(190,8,f"Selecao: {m.upper()}  .  Categoria: {c}  .  Naipe: {n}",ln=1,align="C"); pdf.ln(6)
    if tecs:
        pdf.set_font("Arial","B",10); pdf.set_fill_color(242,179,26); pdf.set_text_color(34,28,137)
        pdf.cell(190,8,"COMISSAO TECNICA",1,1,"C",True)
        pdf.set_font("Arial","",10); pdf.set_text_color(0,0,0)
        for tnome,tcargo in tecs:
            pdf.cell(130,9,f"  {tnome}",1,0,"L"); pdf.cell(60,9,f"  {tcargo}",1,1,"L")
        pdf.ln(4)
    pdf.set_font("Arial","B",10); pdf.set_fill_color(34,28,137); pdf.set_text_color(255,255,255)
    pdf.cell(20,10,"No",1,0,"C",True); pdf.cell(170,10,"NOME COMPLETO DO ATLETA",1,1,"L",True)
    pdf.set_font("Arial","",10); pdf.set_text_color(0,0,0); z=False
    for i,at in enumerate(atletas,1):
        pdf.set_fill_color(244,247,246) if z else pdf.set_fill_color(255,255,255)
        pdf.cell(20,10,str(i),1,0,"C",True); pdf.cell(170,10,f"  {at['nome']}",1,1,"L",True); z=not z
    buf = io.BytesIO(); pdf.output(buf); buf.seek(0)
    fn = f"{'Visitante' if tipo=='visitante' else 'DispensaEF'}_{m}_{c}.pdf"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=fn)

@app.route("/download/pdf/convocacao/<int:jid>")
@login_required
def pdf_convocacao(jid):
    m = request.args.get("mod",""); cat = request.args.get("cat",""); n = request.args.get("naipe","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT data,hora,adv,local FROM jogos WHERE id=?",(jid,)); jogo = cur.fetchone()
    if not jogo: conn.close(); return "Jogo não encontrado.", 404
    cur.execute("""SELECT a.nome,cv.status FROM atletas a JOIN convocacoes cv ON a.id=cv.atleta_id
                   WHERE cv.jogo_id=? ORDER BY a.nome""",(jid,))
    lista = cur.fetchall()
    cur.execute("SELECT nome,cargo FROM tecnicos WHERE mod=? AND cat=? AND naipe=? ORDER BY nome",(m,cat,n))
    tecs = cur.fetchall(); conn.close()
    pdf = PDF_Elite(); pdf.alias_nb_pages(); pdf.add_page()
    pdf.set_font("Arial","B",14); pdf.set_text_color(34,28,137)
    pdf.cell(190,10,"LISTA DE CONVOCACAO",ln=1,align="C")
    pdf.set_font("Arial","",11); pdf.set_text_color(74,74,106)
    pdf.cell(190,8,f"{m} {cat} {n}  .  C7S x {jogo['adv']}  .  {jogo['data']} as {jogo['hora']}",ln=1,align="C")
    pdf.cell(190,7,f"Local: {jogo['local']}",ln=1,align="C"); pdf.ln(6)
    if tecs:
        pdf.set_font("Arial","B",10); pdf.set_fill_color(242,179,26); pdf.set_text_color(34,28,137)
        pdf.cell(190,8,"COMISSAO TECNICA",1,1,"C",True)
        pdf.set_font("Arial","",10); pdf.set_text_color(0,0,0)
        for tnome,tcargo in tecs:
            pdf.cell(130,9,f"  {tnome}",1,0,"L"); pdf.cell(60,9,f"  {tcargo}",1,1,"L")
        pdf.ln(4)
    pdf.set_font("Arial","B",10); pdf.set_fill_color(34,28,137); pdf.set_text_color(255,255,255)
    pdf.cell(15,10,"#",1,0,"C",True); pdf.cell(120,10,"NOME",1,0,"L",True); pdf.cell(55,10,"STATUS",1,1,"C",True)
    pdf.set_font("Arial","",10); z=False
    for i,(nome,status) in enumerate(lista,1):
        pdf.set_fill_color(244,247,246) if z else pdf.set_fill_color(255,255,255)
        pdf.set_text_color(0,0,0); pdf.cell(15,10,str(i),1,0,"C",True); pdf.cell(120,10,f"  {nome}",1,0,"L",True)
        if status=="Presente": pdf.set_text_color(39,174,96)
        elif status=="Ausente": pdf.set_text_color(231,76,60)
        else: pdf.set_text_color(34,28,137)
        pdf.cell(55,10,status,1,1,"C",True); z=not z
    buf = io.BytesIO(); pdf.output(buf); buf.seek(0)
    fn = f"Convocacao_{m}_{cat}_{jogo['data'].replace('/','_')}.pdf"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=fn)

@app.route("/download/pdf/agenda")
@login_required
def pdf_agenda():
    m = request.args.get("mod",""); cat = request.args.get("cat","")
    todos = request.args.get("todos","false") == "true"
    conn = get_db(); cur = conn.cursor()
    if todos:
        cur.execute("SELECT data,hora,adv,comp,tipo,local,retorno,placar_c7s,placar_adv,mod,cat FROM jogos")
    else:
        cur.execute("SELECT data,hora,adv,comp,tipo,local,retorno,placar_c7s,placar_adv,mod,cat FROM jogos WHERE mod=? AND cat=?",(m,cat))
    jogos = cur.fetchall(); conn.close()
    if not jogos: return "Nenhum jogo.", 404
    jogos = sorted(jogos, key=lambda r: parse_data(r["data"]))
    pdf = PDF_Elite(); pdf.alias_nb_pages(); pdf.add_page()
    pdf.set_font("Arial","B",14); pdf.set_text_color(34,28,137)
    pdf.cell(190,10,"AGENDA DE JOGOS E COMPETICOES",ln=1,align="C")
    pdf.set_font("Arial","B",11); pdf.set_text_color(74,74,106)
    lbl = "TODAS AS MODALIDADES" if todos else f"Selecao: {m.upper()}  .  Categoria: {cat}"
    pdf.cell(190,8,lbl,ln=1,align="C"); pdf.ln(4)
    pdf.set_font("Arial","B",9); pdf.set_fill_color(34,28,137); pdf.set_text_color(255,255,255)
    for h,w in [("Data",22),("Hora",14),("Mod",16),("Cat",14),("Adversario",34),("Competicao",34),("Mando",16),("Local",26),("Retorno",14),("Placar",16)]:
        pdf.cell(w,10,h,1,0,"C",True)
    pdf.ln(); pdf.set_font("Arial","",8); pdf.set_text_color(0,0,0); z=False
    for r in jogos:
        pdf.set_fill_color(244,247,246) if z else pdf.set_fill_color(255,255,255)
        placar = f"{r['placar_c7s']}x{r['placar_adv']}" if r['placar_c7s'] else "-"
        for val,w in [(r["data"],22),(r["hora"],14),(r["mod"],16),(r["cat"],14),(r["adv"],34),(r["comp"],34),(r["tipo"],16),(r["local"],26),(r["retorno"] or "-",14),(placar,16)]:
            pdf.cell(w,9,str(val)[:15],1,0,"C",True)
        pdf.ln(); z=not z
    buf = io.BytesIO(); pdf.output(buf); buf.seek(0)
    fn = f"Agenda_{'TODAS' if todos else f'{m}_{cat}'}.pdf"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=fn)

# ─────────────────────────────────────────────────────────────
# EXCEL VIAGENS
# ─────────────────────────────────────────────────────────────
@app.route("/download/excel/viagens")
@login_required
def excel_viagens():
    jogos = [j for j in _get_todos_futuros() if j["tipo"]=="FORA"]
    if not jogos: return "Nenhuma viagem futura.", 404
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Viagens"
    azul  = PatternFill("solid",fgColor="221C89"); cinza = PatternFill("solid",fgColor="EEF0F5"); branco = PatternFill("solid",fgColor="FFFFFF")
    borda = Border(left=Side(style="thin"),right=Side(style="thin"),top=Side(style="thin"),bottom=Side(style="thin"))
    aln_c = Alignment(horizontal="center",vertical="center",wrap_text=True)
    aln_l = Alignment(horizontal="left",vertical="center",wrap_text=True)
    ws.merge_cells("A1:K1"); ws["A1"] = NOME_ESCOLA
    ws["A1"].font = Font(name="Segoe UI",bold=True,size=14,color="221C89"); ws["A1"].alignment = aln_c
    ws.merge_cells("A2:K2"); ws["A2"] = "RELATÓRIO DE VIAGENS — JOGOS FORA DE CASA"
    ws["A2"].font = Font(name="Segoe UI",bold=True,size=11,color="4A4A6A"); ws["A2"].alignment = aln_c
    ws.merge_cells("A3:K3"); ws["A3"] = f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    ws["A3"].font = Font(name="Segoe UI",italic=True,size=9,color="888888"); ws["A3"].alignment = aln_c
    ws.row_dimensions[1].height=22; ws.row_dimensions[2].height=18; ws.append([])
    headers = ["#","Data","Hora Jogo","Modalidade","Categoria","Adversário","Competição","Local (Destino)","Saída (C7S)","Retorno","Placar"]
    ws.append(headers); hr = ws.max_row
    for i,h in enumerate(headers,1):
        cel = ws.cell(hr,i); cel.fill=azul; cel.font=Font(name="Segoe UI",bold=True,size=10,color="FFFFFF")
        cel.alignment=aln_c; cel.border=borda
    ws.row_dimensions[hr].height = 24
    for idx,j in enumerate(jogos,1):
        hs = _calc_hora_saida(j["hora"],j["saida"])
        ret = j["retorno"] if j["retorno"] and j["retorno"] not in ("A definir","") else "A confirmar"
        row_data = [idx,j["data"],j["hora"],j["mod"],j["cat"],j["adv"],j["comp"],j["local"],hs,ret,j.get("placar","")]
        ws.append(row_data); r=ws.max_row; fill=cinza if idx%2==0 else branco
        for ci in range(1,12):
            cel=ws.cell(r,ci); cel.fill=fill; cel.font=Font(name="Segoe UI",size=10)
            cel.alignment=aln_c if ci!=6 else aln_l; cel.border=borda
        ws.row_dimensions[r].height=20
    for col,w in zip("ABCDEFGHIJK",[5,12,11,12,10,22,22,28,12,12,10]): ws.column_dimensions[col].width=w
    ws.append([]); ws.append([f"Total de viagens: {len(jogos)}"]);
    ws.cell(ws.max_row,1).font = Font(name="Segoe UI",bold=True,size=10,color="221C89")
    buf = io.BytesIO(); wb.save(buf); buf.seek(0)
    fn = f"Viagens_C7S_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    return send_file(buf, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     as_attachment=True, download_name=fn)

# ─────────────────────────────────────────────────────────────
# Inicializa banco ao importar (funciona com gunicorn e python direto)
with app.app_context():
    init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
