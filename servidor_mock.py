"""
servidor_mock.py
================
Servidor Flask que simula um sistema de login real para fins de teste.
Cobre todos os cenários dos casos de teste CT01 a CT07.
"""

from flask import Flask, request, jsonify, session, redirect
import re
import time

app = Flask(__name__)
app.secret_key = "chave-super-secreta-uninorte"

# ─── Banco de dados simulado ───────────────────────────────────────────────────
USUARIOS = {
    "teste@email.com": {
        "senha": "123456",
        "bloqueado": False,
        "tentativas": 0,
    },
    "admin@uninorte.com": {
        "senha": "Admin@2026",
        "bloqueado": False,
        "tentativas": 0,
    },
}

MAX_TENTATIVAS = 3
TOKENS_ATIVOS = {}  # token -> email
REPORT_EVENTS = []
MAX_EVENTS = 30


def log_event(acao: str, email: str, status: int, detalhe: str, passou: bool):
    REPORT_EVENTS.append({
        "hora": time.strftime("%H:%M:%S"),
        "acao": acao,
        "email": email,
        "status": status,
        "detalhe": detalhe,
        "resultado": "PASSOU" if passou else "FALHOU"
    })
    while len(REPORT_EVENTS) > MAX_EVENTS:
        REPORT_EVENTS.pop(0)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def email_valido(email: str) -> bool:
    padrao = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
    return re.match(padrao, email) is not None


def gerar_token(email: str) -> str:
    import hashlib
    raw = f"{email}{time.time()}"
    token = hashlib.sha256(raw.encode()).hexdigest()
    TOKENS_ATIVOS[token] = email
    return token


def resetar_conta(email="teste@email.com"):
    if email in USUARIOS:
        USUARIOS[email]["tentativas"] = 0
        USUARIOS[email]["bloqueado"] = False


def login_logic(email: str, senha: str):
    email = email.strip()

    def out(resp, status):
        log_event("LOGIN", email, status, resp.get("mensagem", ""), resp.get("sucesso") is True)
        return resp, status

    if not email or not senha:
        return out({
            "sucesso": False,
            "erro": "CAMPOS_OBRIGATORIOS",
            "mensagem": "Email e senha são obrigatórios."
        }, 400)

    if not email_valido(email):
        return out({
            "sucesso": False,
            "erro": "EMAIL_INVALIDO",
            "mensagem": "Formato de e-mail inválido."
        }, 400)

    if email not in USUARIOS:
        return out({
            "sucesso": False,
            "erro": "USUARIO_NAO_ENCONTRADO",
            "mensagem": "Usuário não encontrado."
        }, 401)

    usuario = USUARIOS[email]

    if usuario["bloqueado"]:
        return out({
            "sucesso": False,
            "erro": "CONTA_BLOQUEADA",
            "mensagem": "Conta bloqueada. Entre em contato com o suporte."
        }, 403)

    if usuario["senha"] != senha:
        usuario["tentativas"] += 1
        restantes = MAX_TENTATIVAS - usuario["tentativas"]

        if usuario["tentativas"] >= MAX_TENTATIVAS:
            usuario["bloqueado"] = True
            return out({
                "sucesso": False,
                "erro": "CONTA_BLOQUEADA",
                "mensagem": "Conta bloqueada por excesso de tentativas."
            }, 403)

        return out({
            "sucesso": False,
            "erro": "SENHA_INVALIDA",
            "mensagem": f"Senha inválida. {restantes} tentativa(s) restante(s)."
        }, 401)

    usuario["tentativas"] = 0
    token = gerar_token(email)
    session["usuario"] = email

    return out({
        "sucesso": True,
        "mensagem": "Login realizado com sucesso.",
        "token": token,
        "usuario": email
    }, 200)


def logout_logic(token: str):
    email = TOKENS_ATIVOS.get(token, "(desconhecido)")
    if token in TOKENS_ATIVOS:
        del TOKENS_ATIVOS[token]
        resp = {
            "sucesso": True,
            "mensagem": "Sessão encerrada com sucesso."
        }
        log_event("LOGOUT", email, 200, resp["mensagem"], True)
        return resp, 200
    resp = {
        "sucesso": False,
        "erro": "TOKEN_INVALIDO",
        "mensagem": "Token inválido ou sessão já encerrada."
    }
    log_event("LOGOUT", email, 401, resp["mensagem"], False)
    return resp, 401


def perfil_logic(token: str):
    if token in TOKENS_ATIVOS:
        return {
            "sucesso": True,
            "usuario": TOKENS_ATIVOS[token]
        }, 200
    return {
        "sucesso": False,
        "erro": "NAO_AUTORIZADO",
        "mensagem": "Token inválido ou expirado."
    }, 401


# ─── Rotas ────────────────────────────────────────────────────────────────────

@app.route("/login", methods=["POST"])
def login():
    dados = request.get_json(silent=True) or {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    resp, status = login_logic(email, senha)
    return jsonify(resp), status


@app.route("/logout", methods=["POST"])
def logout():
    dados = request.get_json(silent=True) or {}
    token = dados.get("token", "")
    resp, status = logout_logic(token)
    if status == 200:
        session.clear()
    return jsonify(resp), status


@app.route("/perfil", methods=["GET"])
def perfil():
    """Rota protegida – verifica token ativo (teste de controle de sessão)."""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    resp, status = perfil_logic(token)
    return jsonify(resp), status


@app.route("/relatorio")
def relatorio():
    eventos = list(REPORT_EVENTS)
    total = len(eventos)
    passou = sum(1 for evento in eventos if evento["resultado"] == "PASSOU")
    falhou = sum(1 for evento in eventos if evento["resultado"] == "FALHOU")
    conta = USUARIOS.get("teste@email.com", {})
    status_conta = "BLOQUEADA" if conta.get("bloqueado") else "ATIVA"
    tentativas = conta.get("tentativas", 0)
    linhas = "".join(
        f"<tr><td>{evento['hora']}</td><td>{evento['acao']}</td><td>{evento['email']}</td>"
        f"<td>{evento['status']}</td><td>{evento['detalhe']}</td><td>{evento['resultado']}</td></tr>"
        for evento in eventos
    )
    if not linhas:
        linhas = "<tr><td colspan='6' style='text-align:center;color:#9fffd0;'>Nenhum evento registrado ainda.</td></tr>"

    return f"""<!DOCTYPE html>
<html lang='pt-BR'>
<head>
  <meta charset='UTF-8'>
  <title>Relatório de Testes</title>
  <style>
    body {{ font-family: Arial, sans-serif; background: #050807; color: #d8ffe8; padding: 18px; }}
    .card {{ background: #0b1410; border: 1px solid #19ff83; border-radius: 12px; padding: 22px; box-shadow: 0 0 24px rgba(25,255,131,0.18); margin-bottom: 20px; }}
    .header-row {{ display: flex; flex-wrap: wrap; gap: 16px; justify-content: space-between; align-items: center; }}
    h1 {{ margin: 0 0 10px; color: #19ff83; text-shadow: 0 0 12px rgba(25,255,131,0.45); }}
    h2 {{ color: #7dffb0; margin-top: 0; }}
    .badge {{ display: inline-flex; gap: 8px; align-items: center; font-weight: bold; }}
    .badge span {{ padding: 6px 12px; border-radius: 999px; color: #04110a; }}
    .badge.total span {{ background: #19ff83; }}
    .badge.passou span {{ background: #00e676; }}
    .badge.falhou span {{ background: #ff3b5c; color: white; }}
    .info-list {{ display: grid; grid-template-columns: repeat(3, minmax(180px, 1fr)); gap: 12px; margin-top: 12px; }}
    .info-item {{ background: #08110d; padding: 12px 14px; border: 1px solid rgba(25,255,131,0.35); border-radius: 10px; color: #d8ffe8; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 18px; }}
    th, td {{ padding: 12px 10px; border-bottom: 1px solid rgba(25,255,131,0.25); text-align: left; font-size: 0.95rem; }}
    th {{ background: #10251a; color: #19ff83; text-transform: uppercase; letter-spacing: 0.04em; }}
    tr:hover td {{ background: rgba(25,255,131,0.08); }}
    .resultado-passou {{ color: #19ff83; }}
    .resultado-falhou {{ color: #ff5c73; }}
    .meta-table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    .meta-table th, .meta-table td {{ padding: 10px 12px; border: 1px solid rgba(25,255,131,0.25); }}
    .meta-table th {{ background: #10251a; color: #19ff83; text-align: left; }}
    .flow-list {{ margin-top: 12px; padding-left: 18px; }}
    .flow-list li {{ margin-bottom: 8px; }}
    a.button {{ display: inline-block; margin-top: 14px; padding: 12px 18px; background: #19ff83; color: #04110a; border-radius: 10px; text-decoration: none; font-weight: bold; box-shadow: 0 0 16px rgba(25,255,131,0.35); }}
    a.button:hover {{ background: #7dffb0; }}
  </style>
</head>
<body>
  <div class='card'>
    <div class='header-row'>
      <div>
        <h1>Relatório Atual</h1>
        <p>Resultados baseados em eventos reais de login, logout e reset desde que o servidor foi iniciado.</p>
      </div>
      <a class='button' href='/login-page'>Voltar ao Login</a>
    </div>
    <div class='info-list'>
      <div class='info-item'><strong>Status da conta:</strong><br>{status_conta}</div>
      <div class='info-item'><strong>Tentativas atuais:</strong><br>{tentativas}</div>
      <div class='info-item'><strong>Eventos registrados:</strong><br>{total}</div>
    </div>
    <div class='info-list'>
      <div class='info-item badge total'><span>Total</span> {total}</div>
      <div class='info-item badge passou'><span>Passaram</span> {passou}</div>
      <div class='info-item badge falhou'><span>Falharam</span> {falhou}</div>
    </div>
  </div>

  <div class='card'>
    <h2>Tabela de Casos de Teste</h2>
    <table class='meta-table'>
      <thead>
        <tr><th>ID</th><th>Cenário</th><th>Passos</th><th>Resultado Esperado</th></tr>
      </thead>
      <tbody>
        <tr><td>CT01</td><td>Login válido</td><td>Inserir email e senha corretos</td><td>Acesso ao sistema</td></tr>
        <tr><td>CT02</td><td>Senha incorreta</td><td>Inserir senha inválida</td><td>Mensagem de erro</td></tr>
        <tr><td>CT03</td><td>Usuário inexistente</td><td>Inserir usuário inválido</td><td>Erro de autenticação</td></tr>
        <tr><td>CT04</td><td>Campos vazios</td><td>Não preencher campos</td><td>Validação obrigatória</td></tr>
        <tr><td>CT05</td><td>Email inválido</td><td>Inserir formato incorreto</td><td>Mensagem de erro</td></tr>
        <tr><td>CT06</td><td>Conta bloqueada</td><td>Exceder tentativas</td><td>Conta bloqueada</td></tr>
        <tr><td>CT07</td><td>Logout</td><td>Fazer logout</td><td>Sessão encerrada</td></tr>
      </tbody>
    </table>
  </div>

  <div class='card'>
    <h2>Identificação de Cenários Críticos</h2>
    <div class='info-list'>
      <div class='info-item'><strong>Críticos</strong><br>• Login com credenciais válidas<br>• Bloqueio após tentativas inválidas<br>• Segurança contra ataques (SQL Injection)<br>• Controle de sessão (expiração)<br>• Recuperação de senha</div>
      <div class='info-item'><strong>Médios</strong><br>• Mensagens de erro<br>• Validações de campo</div>
    </div>
  </div>

  <div class='card'>
    <h2>Fluxo da Atividade</h2>
    <ol class='flow-list'>
      <li>Definir regras do sistema de login</li>
      <li>Criar casos de teste manuais</li>
      <li>Classificar cenários críticos</li>
      <li>Escolher o que automatizar</li>
      <li>Implementar testes automatizados</li>
      <li>Apresentar resultados</li>
    </ol>
  </div>

  <div class='card'>
    <h2>Eventos de Execução</h2>
    <table>
      <thead>
        <tr><th>Hora</th><th>Ação</th><th>Email</th><th>Status</th><th>Detalhe</th><th>Resultado</th></tr>
      </thead>
      <tbody>
        {linhas}
      </tbody>
    </table>
  </div>
</body>
</html>"""


@app.route("/resetar-tentativas", methods=["POST"])
def resetar_tentativas():
    """Utilitário de teste – reseta tentativas e desbloqueio de conta."""
    dados = request.get_json(silent=True) or {}
    email = dados.get("email", "")
    if email in USUARIOS:
        USUARIOS[email]["tentativas"] = 0
        USUARIOS[email]["bloqueado"] = False
        log_event("RESET", email, 200, "Conta resetada.", True)
        return jsonify({"sucesso": True, "mensagem": "Resetado."}), 200
    log_event("RESET", email, 404, "Email não encontrado.", False)
    return jsonify({"sucesso": False}), 404


@app.route("/qa-coleta", methods=["POST"])
def qa_coleta():
    """Registra no relatorio o andamento da coleta QA feita pela tela."""
    dados = request.get_json(silent=True) or {}
    etapa = dados.get("etapa", "Coleta QA")
    detalhe = dados.get("detalhe", "Execucao automatizada pela interface.")
    log_event("QA", "automacao@login", 200, f"{etapa}: {detalhe}", True)
    return jsonify({"sucesso": True, "mensagem": "Coleta QA registrada."}), 200


@app.route("/")
def index():
    """Redireciona para a página de login."""
    return redirect("/login-page")


@app.route("/login-page")
def login_page():
    """Serve a página HTML de login para testes."""
    return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <title>Login de Teste</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      background: radial-gradient(circle at top, #10251a 0, #050807 42%, #020403 100%);
      color: #d8ffe8;
      margin: 0;
      padding: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
    }
    .container {
      width: min(100%, 420px);
      margin: 20px;
      background: #0b1410;
      padding: 28px;
      border: 1px solid #19ff83;
      border-radius: 18px;
      box-shadow: 0 0 34px rgba(25,255,131,0.22);
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    h2 { margin-bottom: 4px; color: #19ff83; text-shadow: 0 0 12px rgba(25,255,131,0.45); }
    p.tip { color: #9fffd0; margin-bottom: 14px; font-size: 0.95rem; line-height: 1.5; }
    input { width: 100%; padding: 14px 16px; border: 1px solid rgba(25,255,131,0.45); border-radius: 10px; font-size: 1rem; background: #050807; color: #d8ffe8; box-sizing: border-box; transition: border-color 0.3s, box-shadow 0.3s; }
    input::placeholder { color: #6fa88a; }
    input:focus { outline: none; border-color: #19ff83; box-shadow: 0 0 0 3px rgba(25,255,131,0.16), 0 0 18px rgba(25,255,131,0.25); }
    button { width: 100%; padding: 14px; border: none; border-radius: 10px; background: #19ff83; color: #04110a; font-size: 1rem; font-weight: bold; cursor: pointer; box-shadow: 0 0 16px rgba(25,255,131,0.35); }
    button:hover { background: #7dffb0; }
    button.secondary { background: transparent; color: #19ff83; border: 1px solid #19ff83; box-shadow: none; }
    button.secondary:hover { background: rgba(25,255,131,0.12); }
    #mensagem { display: none; margin-top: 14px; padding: 12px; border-radius: 10px; }
    .erro { background: rgba(255,59,92,0.14); border: 1px solid #ff3b5c; color: #ff9bad; }
    .sucesso { background: rgba(25,255,131,0.14); border: 1px solid #19ff83; color: #9fffd0; }
    .qa-panel { display: none; margin-top: 4px; padding: 14px; border: 1px solid rgba(25,255,131,0.35); border-radius: 12px; background: #050807; }
    .qa-panel.active { display: block; }
    .qa-panel h3 { margin: 0 0 10px; color: #19ff83; font-size: 1rem; }
    .qa-status { color: #9fffd0; font-size: 0.92rem; margin-bottom: 10px; }
    .qa-list { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
    .qa-list li { display: flex; justify-content: space-between; gap: 10px; padding: 9px 10px; border-radius: 8px; background: rgba(25,255,131,0.08); font-size: 0.9rem; }
    .qa-ok { color: #19ff83; font-weight: bold; }
    .qa-fail { color: #ff9bad; font-weight: bold; }
    .links { margin-top: 18px; font-size: 0.95rem; display: flex; flex-direction: column; gap: 8px; }
    .links a { color: #19ff83; text-decoration: none; }
    .links a:hover { color: #7dffb0; }
    @media (max-width: 480px) {
      .container { padding: 22px; border-radius: 16px; }
      input, button { font-size: 0.95rem; }
    }
  </style>
</head>
<body>
  <div class="container">
    <h2>Tela de Login</h2>
    <p class="tip">Use o login de teste: <strong>teste@email.com</strong></p>
    <input type="email" id="email" placeholder="E-mail" autocomplete="username" />
    <input type="password" id="senha" placeholder="Senha" autocomplete="current-password" />
    <button id="btnLogin">Entrar</button>
    <button id="btnQA" class="secondary" type="button">QA</button>
    <div id="mensagem"></div>
    <div id="qaPanel" class="qa-panel">
      <h3>QA automatizado</h3>
      <div id="qaStatus" class="qa-status">Aguardando execucao.</div>
      <ul id="qaList" class="qa-list"></ul>
    </div>
    <div class="links">
      <p><a href="/relatorio">Ver relatório de testes</a></p>
      <p><a href="/recuperar-senha">Esqueci minha senha</a></p>
    </div>
  </div>
  <script>
    document.getElementById('btnLogin').addEventListener('click', async () => {
      const email = document.getElementById('email').value;
      const senha = document.getElementById('senha').value;
      const msg = document.getElementById('mensagem');
      msg.style.display = 'none';

      try {
        const resp = await fetch('/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, senha })
        });
        const dados = await resp.json();
        msg.style.display = 'block';
        if (dados.sucesso) {
          msg.className = 'sucesso';
          msg.textContent = 'Login realizado com sucesso! Redirecionando...';
          setTimeout(() => { window.location.href = '/home'; }, 700);
        } else {
          msg.className = 'erro';
          msg.textContent = dados.mensagem || 'Erro desconhecido';
        }
      } catch (e) {
        msg.style.display = 'block';
        msg.className = 'erro';
        msg.textContent = 'Erro de conexão com o servidor.';
      }
    });

    const esperar = (ms) => new Promise(resolve => setTimeout(resolve, ms));

    async function registrarQA(etapa, detalhe) {
      await fetch('/qa-coleta', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ etapa, detalhe })
      });
    }

    async function resetarConta() {
      await fetch('/resetar-tentativas', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: 'teste@email.com' })
      });
    }

    async function testarLogin(caso) {
      const resp = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(caso.payload)
      });
      const dados = await resp.json();
      return {
        nome: caso.nome,
        esperado: caso.esperado,
        statusRecebido: resp.status,
        passou: resp.status === caso.status && dados.sucesso === caso.sucesso
      };
    }

    document.getElementById('btnQA').addEventListener('click', async () => {
      const btnQA = document.getElementById('btnQA');
      const panel = document.getElementById('qaPanel');
      const status = document.getElementById('qaStatus');
      const lista = document.getElementById('qaList');
      const msg = document.getElementById('mensagem');

      const casos = [
        { nome: 'Campos vazios', payload: { email: '', senha: '' }, status: 400, sucesso: false, esperado: 'erro obrigatorio' },
        { nome: 'E-mail invalido', payload: { email: 'emailsemarroba.com', senha: '123456' }, status: 400, sucesso: false, esperado: 'formato invalido' },
        { nome: 'Usuario inexistente', payload: { email: 'fantasma@email.com', senha: 'qualquer' }, status: 401, sucesso: false, esperado: 'usuario nao encontrado' },
        { nome: 'Senha incorreta', payload: { email: 'teste@email.com', senha: 'senha_errada' }, status: 401, sucesso: false, esperado: 'senha invalida' },
        { nome: 'Bloqueio por tentativas', payload: { email: 'teste@email.com', senha: 'errada' }, status: 403, sucesso: false, esperado: 'conta bloqueada' },
        { nome: 'Login valido', payload: { email: 'teste@email.com', senha: '123456' }, status: 200, sucesso: true, esperado: 'entrada liberada' }
      ];

      btnQA.disabled = true;
      btnQA.textContent = 'QA em execucao...';
      panel.classList.add('active');
      lista.innerHTML = '';
      msg.style.display = 'none';

      try {
        status.textContent = 'Iniciando coleta QA no dashboard...';
        await registrarQA('INICIO', 'Varredura automatizada de erros de login iniciada.');
        await resetarConta();

        for (const caso of casos) {
          status.textContent = `Digitalizando: ${caso.nome}`;

          if (caso.nome === 'Bloqueio por tentativas') {
            await testarLogin({ ...caso, status: 401, sucesso: false });
            await esperar(350);
            await testarLogin({ ...caso, status: 401, sucesso: false });
            await esperar(350);
          }

          if (caso.nome === 'Login valido') {
            status.textContent = 'Resetando conta para validar entrada final...';
            await resetarConta();
            await esperar(350);
          }

          const resultado = await testarLogin(caso);
          const item = document.createElement('li');
          item.innerHTML = `<span>${resultado.nome}<br><small>${resultado.esperado} | HTTP ${resultado.statusRecebido}</small></span><span class="${resultado.passou ? 'qa-ok' : 'qa-fail'}">${resultado.passou ? 'OK' : 'FALHOU'}</span>`;
          lista.appendChild(item);
          await esperar(650);
        }

        await registrarQA('FIM', 'Coleta concluida. Eventos disponiveis no relatorio.');
        status.innerHTML = 'Coleta finalizada. <a href="/relatorio">Abrir dashboard</a>';
        msg.style.display = 'block';
        msg.className = 'sucesso';
        msg.textContent = 'QA finalizado: erros testados, login validado e coleta registrada no dashboard.';
      } catch (e) {
        status.textContent = 'Erro ao executar QA automatizado.';
        msg.style.display = 'block';
        msg.className = 'erro';
        msg.textContent = 'Nao foi possivel concluir o QA automatico.';
      } finally {
        btnQA.disabled = false;
        btnQA.textContent = 'QA';
      }
    });
  </script>
</body>
</html>"""


@app.route("/recuperar-senha", methods=["GET", "POST"])
def recuperar_senha():
    if request.method == "POST":
        dados = request.get_json(silent=True) or {}
        email = dados.get("email", "").strip()
        if not email:
            resp = {"sucesso": False, "mensagem": "Informe um e-mail válido."}
            log_event("RECUPERACAO", "(nenhum)", 400, resp["mensagem"], False)
            return jsonify(resp), 400
        if email not in USUARIOS:
            resp = {"sucesso": False, "mensagem": "E-mail não cadastrado."}
            log_event("RECUPERACAO", email, 404, resp["mensagem"], False)
            return jsonify(resp), 404
        resp = {"sucesso": True, "mensagem": "Instruções de recuperação enviadas para o e-mail."}
        log_event("RECUPERACAO", email, 200, resp["mensagem"], True)
        return jsonify(resp), 200

    return """<!DOCTYPE html>
<html lang='pt-BR'>
<head>
  <meta charset='UTF-8'>
  <title>Recuperar Senha</title>
  <style>
    body { font-family: Arial, sans-serif; background: radial-gradient(circle at top, #10251a 0, #050807 42%, #020403 100%); color: #d8ffe8; margin: 0; padding: 0; }
    .container { max-width: 420px; margin: 60px auto; background: #0b1410; padding: 28px; border: 1px solid #19ff83; border-radius: 14px; box-shadow: 0 0 34px rgba(25,255,131,0.22); }
    h2 { margin-bottom: 12px; color: #19ff83; text-shadow: 0 0 12px rgba(25,255,131,0.45); }
    input { width: 100%; padding: 12px 14px; margin: 10px 0; border: 1px solid rgba(25,255,131,0.45); border-radius: 8px; font-size: 1rem; background: #050807; color: #d8ffe8; box-sizing: border-box; }
    input::placeholder { color: #6fa88a; }
    input:focus { outline: none; border-color: #19ff83; box-shadow: 0 0 0 3px rgba(25,255,131,0.16), 0 0 18px rgba(25,255,131,0.25); }
    button { width: 100%; padding: 14px; border: none; border-radius: 8px; background: #19ff83; color: #04110a; font-size: 1rem; font-weight: bold; cursor: pointer; box-shadow: 0 0 16px rgba(25,255,131,0.35); }
    button:hover { background: #7dffb0; }
    #mensagem { display: none; margin-top: 14px; padding: 12px; border-radius: 8px; }
    .erro { background: rgba(255,59,92,0.14); border: 1px solid #ff3b5c; color: #ff9bad; }
    .sucesso { background: rgba(25,255,131,0.14); border: 1px solid #19ff83; color: #9fffd0; }
    .links { margin-top: 20px; font-size: 0.95rem; }
    .links a { color: #19ff83; text-decoration: none; }
    .links a:hover { color: #7dffb0; }
  </style>
</head>
<body>
  <div class='container'>
    <h2>Recuperar Senha</h2>
    <p>Informe o e-mail de cadastro para receber instruções de recuperação.</p>
    <input type='email' id='email' placeholder='E-mail' autocomplete='username' />
    <button id='btnRecuperar'>Enviar instruções</button>
    <div id='mensagem'></div>
    <div class='links'>
      <p><a href='/login-page'>Voltar ao Login</a></p>
    </div>
  </div>
  <script>
    document.getElementById('btnRecuperar').addEventListener('click', async () => {
      const email = document.getElementById('email').value;
      const msg = document.getElementById('mensagem');
      msg.style.display = 'none';
      try {
        const resp = await fetch('/recuperar-senha', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email })
        });
        const dados = await resp.json();
        msg.style.display = 'block';
        msg.className = dados.sucesso ? 'sucesso' : 'erro';
        msg.textContent = dados.mensagem;
      } catch (e) {
        msg.style.display = 'block';
        msg.className = 'erro';
        msg.textContent = 'Erro de conexão com o servidor.';
      }
    });
  </script>
</body>
</html>"""


@app.route("/home")
def home():
    return """<!DOCTYPE html>
<html lang='pt-BR'>
<head>
  <meta charset='UTF-8'>
  <title>Bem-vindo</title>
  <style>
    body { font-family: Arial, sans-serif; background: radial-gradient(circle at top, #10251a 0, #050807 42%, #020403 100%); color: #d8ffe8; padding: 0; margin: 0; }
    .page { max-width: 780px; margin: 60px auto; padding: 30px; background: #0b1410; border: 1px solid #19ff83; border-radius: 16px; box-shadow: 0 0 34px rgba(25,255,131,0.22); }
    h1 { color: #19ff83; margin-bottom: 12px; text-shadow: 0 0 12px rgba(25,255,131,0.45); }
    p { line-height: 1.7; margin-bottom: 18px; }
    a.button { display: inline-block; padding: 12px 22px; background: #19ff83; color: #04110a; text-decoration: none; border-radius: 10px; font-weight: bold; box-shadow: 0 0 16px rgba(25,255,131,0.35); }
    a.button:hover { background: #7dffb0; }
  </style>
</head>
<body>
  <div class='page'>
    <h1>Bem-vindo ao sistema de login</h1>
    <p>O login foi realizado com sucesso. Agora você pode acessar o relatório de testes para ver quais casos passaram ou falharam.</p>
    <a class='button' href='/relatorio'>Ver relatório de testes</a>
  </div>
</body>
</html>"""


if __name__ == "__main__":
    print("=" * 55)
    print("  Servidor de Testes de Login – UNINORTE")
    print("  Rodando em: http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000, threaded=True)
