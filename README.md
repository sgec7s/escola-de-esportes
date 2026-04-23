# SGE Master Pro C7S — Versão Web

Sistema de Gestão Esportiva do Colégio 7 de Setembro (NGS).
Desenvolvido em Flask + SQLite, pronto para deploy no Render.com.

---

## 🚀 Como publicar no Render.com (gratuito)

### Passo 1 — Criar conta no GitHub
Acesse https://github.com e crie uma conta gratuita.

### Passo 2 — Criar repositório e enviar os arquivos
1. Clique em **New repository**
2. Dê um nome: `sge-c7s`
3. Deixe **público** (necessário no plano gratuito)
4. Faça upload de todos os arquivos desta pasta

Ou via terminal:
```bash
git init
git add .
git commit -m "SGE C7S Web"
git remote add origin https://github.com/SEU_USUARIO/sge-c7s.git
git push -u origin main
```

### Passo 3 — Criar conta no Render.com
Acesse https://render.com e crie conta gratuita (pode usar o GitHub).

### Passo 4 — Criar novo Web Service
1. Clique em **New → Web Service**
2. Conecte o repositório `sge-c7s`
3. Configure:
   - **Name:** sge-c7s (ou qualquer nome)
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
4. Clique em **Create Web Service**

Após alguns minutos, o sistema estará disponível em:
`https://sge-c7s.onrender.com`

---

## ⚠️ Importante — Banco de Dados

O Render gratuito usa **armazenamento efêmero** — os dados podem ser perdidos ao reiniciar.

Para **dados permanentes**, há duas opções:

### Opção A — Render Disk (pago, ~$1/mês)
No painel do Render, adicione um **Disk** e configure:
- Mount Path: `/data`
- Adicione a variável de ambiente: `DB_PATH=/data/SGE_MasterPro_Web.db`

### Opção B — Usar Railway.app
O Railway tem plano gratuito com armazenamento persistente:
1. Acesse https://railway.app
2. Conecte o GitHub
3. Deploy automático

---

## 🔧 Variáveis de Ambiente

| Variável   | Descrição                    | Padrão                      |
|------------|------------------------------|-----------------------------|
| `DB_PATH`  | Caminho do banco de dados    | `./SGE_MasterPro_Web.db`    |
| `SECRET_KEY` | Chave secreta do Flask     | `c7s_sge_2026_secret`       |
| `PORT`     | Porta (definida pelo Render) | `5000`                      |

---

## 💻 Rodar localmente

```bash
# Instalar dependências
pip install -r requirements.txt

# Inicializar banco e rodar
python app.py
```

Acesse: http://localhost:5000

**Login padrão:**
- Usuário: `admin` / Senha: `c7s2026`
- Usuário: `italo` / Senha: `esporte`

---

## 📁 Estrutura do projeto

```
sge_c7s_web/
├── app.py                  # Aplicação Flask (todas as rotas)
├── requirements.txt        # Dependências Python
├── Procfile               # Configuração para Render/Railway
├── init_db.py             # Script para inicializar banco
├── static/
│   ├── css/style.css      # Estilo visual C7S
│   └── js/app.js          # Lógica JavaScript
└── templates/
    ├── login.html         # Página de login
    └── dashboard.html     # Dashboard principal
```

---

## 🎨 Identidade Visual

- **Azul C7S:** `#221C89`
- **Dourado C7S:** `#F2B31A`
- **Cinza:** `#4A4A6A`

---

## ✅ Funcionalidades

- Login com múltiplos usuários
- Gestão de Atletas e Técnicos/Comissão
- Agenda de Jogos com contadores (Casa/Fora/Total)
- Convocação por jogo com status (Convocado/Presente/Ausente)
- Estatísticas de desempenho
- Estoque de Uniformes com alertas por cor
- Gerador de E-mails (Direção e Transbaby)
- Download de PDFs (listas, convocação, agenda)
- Download de Excel (viagens)
- Configurações de usuários e listas do sistema
- **Banco de dados compartilhado** — todos os usuários veem os mesmos dados em tempo real
