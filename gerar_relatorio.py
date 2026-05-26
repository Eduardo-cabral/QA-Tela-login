"""
relatorios/gerar_relatorio.py
==============================
Gera um relatório HTML completo dos testes de login,
executando os testes de API automaticamente e compilando os resultados.

Execute com:
    python relatorios/gerar_relatorio.py
"""

import requests
import json
from datetime import datetime
import os
import sys

BASE_URL = "http://127.0.0.1:5000"

# ─── Execução dos Testes ──────────────────────────────────────────────────────

def resetar(email="teste@email.com"):
    try:
        requests.post(f"{BASE_URL}/resetar-tentativas", json={"email": email}, timeout=3)
    except Exception:
        pass


def executar_teste(nome, fn):
    try:
        resultado = fn()
        return {"nome": nome, **resultado}
    except Exception as e:
        return {"nome": nome, "passou": False, "detalhe": str(e), "status_code": "ERR"}


def teste_ct01():
    resetar()
    r = requests.post(f"{BASE_URL}/login", json={"email": "teste@email.com", "senha": "123456"})
    passou = r.status_code == 200 and r.json().get("sucesso") is True
    return {"passou": passou, "status_code": r.status_code,
            "detalhe": f"Token recebido: {'sim' if r.json().get('token') else 'não'}"}


def teste_ct02():
    resetar()
    r = requests.post(f"{BASE_URL}/login", json={"email": "teste@email.com", "senha": "errada"})
    passou = r.status_code == 401
    return {"passou": passou, "status_code": r.status_code,
            "detalhe": r.json().get("mensagem", "")}


def teste_ct03():
    r = requests.post(f"{BASE_URL}/login", json={"email": "nao@existe.com", "senha": "123"})
    passou = r.status_code == 401
    return {"passou": passou, "status_code": r.status_code,
            "detalhe": r.json().get("mensagem", "")}


def teste_ct04():
    r = requests.post(f"{BASE_URL}/login", json={"email": "", "senha": ""})
    passou = r.status_code == 400
    return {"passou": passou, "status_code": r.status_code,
            "detalhe": r.json().get("mensagem", "")}


def teste_ct05():
    r = requests.post(f"{BASE_URL}/login", json={"email": "invalido", "senha": "123"})
    passou = r.status_code == 400
    return {"passou": passou, "status_code": r.status_code,
            "detalhe": r.json().get("mensagem", "")}


def teste_ct06():
    resetar()
    for _ in range(3):
        requests.post(f"{BASE_URL}/login", json={"email": "teste@email.com", "senha": "x"})
    r = requests.post(f"{BASE_URL}/login", json={"email": "teste@email.com", "senha": "123456"})
    passou = r.status_code == 403
    return {"passou": passou, "status_code": r.status_code,
            "detalhe": r.json().get("mensagem", "")}


def teste_ct07():
    resetar()
    login = requests.post(f"{BASE_URL}/login", json={"email": "teste@email.com", "senha": "123456"})
    token = login.json().get("token", "")
    requests.post(f"{BASE_URL}/logout", json={"token": token})
    perfil = requests.get(f"{BASE_URL}/perfil", headers={"Authorization": f"Bearer {token}"})
    passou = perfil.status_code == 401
    return {"passou": passou, "status_code": perfil.status_code,
            "detalhe": "Token invalidado após logout" if passou else "Token ainda ativo!"}


def teste_sql_injection():
    resetar()
    payloads = [("' OR '1'='1", "' OR '1'='1"), ("admin'--", "x")]
    todos_bloqueados = True
    for email, senha in payloads:
        r = requests.post(f"{BASE_URL}/login", json={"email": email, "senha": senha})
        if r.status_code == 200:
            todos_bloqueados = False
    return {"passou": todos_bloqueados, "status_code": "N/A",
            "detalhe": f"{len(payloads)} payloads testados, todos bloqueados: {todos_bloqueados}"}


# ─── Geração do HTML ──────────────────────────────────────────────────────────

TEMPLATE_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Relatório de Testes – Login</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f0f2f5; color: #333; }}
  header {{ background: linear-gradient(135deg, #1a237e, #283593); color: white; padding: 30px 40px; }}
  header h1 {{ font-size: 1.8rem; margin-bottom: 5px; }}
  header p {{ opacity: 0.85; font-size: 0.9rem; }}
  .container {{ max-width: 1000px; margin: 30px auto; padding: 0 20px; }}
  .summary {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin-bottom: 30px; }}
  .card {{ background: white; border-radius: 10px; padding: 20px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,.08); }}
  .card .num {{ font-size: 2.5rem; font-weight: bold; }}
  .card.total .num {{ color: #1a237e; }}
  .card.passou .num {{ color: #2e7d32; }}
  .card.falhou .num {{ color: #c62828; }}
  .card p {{ font-size: 0.85rem; color: #666; margin-top: 5px; }}
  table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,.08); }}
  th {{ background: #1a237e; color: white; padding: 12px 16px; text-align: left; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.5px; }}
  td {{ padding: 12px 16px; border-bottom: 1px solid #f0f2f5; font-size: 0.9rem; }}
  tr:last-child td {{ border-bottom: none; }}
  tr:hover td {{ background: #f5f7ff; }}
  .badge {{ display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 0.78rem; font-weight: bold; }}
  .badge-pass {{ background: #e8f5e9; color: #2e7d32; }}
  .badge-fail {{ background: #ffebee; color: #c62828; }}
  .badge-status {{ background: #e3f2fd; color: #1565c0; font-family: monospace; }}
  footer {{ text-align: center; padding: 30px; color: #999; font-size: 0.8rem; }}
  .section-title {{ margin: 25px 0 12px; font-size: 1.1rem; font-weight: 600; color: #1a237e; border-left: 4px solid #1a237e; padding-left: 10px; }}
</style>
</head>
<body>
<header>
  <h1>🔐 Relatório de Testes – Sistema de Login</h1>
  <p>UNINORTE | Ciência da Computação | Teste de Software | Professora: Lucélia Mota</p>
  <p>Gerado em: {data_hora}</p>
</header>

<div class="container">
  <div class="summary">
    <div class="card total"><div class="num">{total}</div><p>Total de Testes</p></div>
    <div class="card passou"><div class="num">{passou}</div><p>✅ Passaram</p></div>
    <div class="card falhou"><div class="num">{falhou}</div><p>❌ Falharam</p></div>
  </div>

  <div class="section-title">📋 Casos de Teste Manuais (CT01–CT07)</div>
  <table>
    <thead>
      <tr><th>ID</th><th>Cenário</th><th>Status HTTP</th><th>Detalhe</th><th>Resultado</th></tr>
    </thead>
    <tbody>
      {linhas_manual}
    </tbody>
  </table>

  <div class="section-title">🔒 Testes de Segurança</div>
  <table>
    <thead>
      <tr><th>Cenário</th><th>Status HTTP</th><th>Detalhe</th><th>Resultado</th></tr>
    </thead>
    <tbody>
      {linhas_seguranca}
    </tbody>
  </table>
</div>

<footer>
  Relatório gerado automaticamente por gerar_relatorio.py &mdash; UNINORTE 2026
</footer>
</body>
</html>"""


def linha_manual(r):
    badge = '<span class="badge badge-pass">✅ PASSOU</span>' if r["passou"] else '<span class="badge badge-fail">❌ FALHOU</span>'
    status_badge = f'<span class="badge badge-status">{r["status_code"]}</span>'
    return f"<tr><td><b>{r['id']}</b></td><td>{r['cenario']}</td><td>{status_badge}</td><td>{r['detalhe']}</td><td>{badge}</td></tr>"


def linha_seg(r):
    badge = '<span class="badge badge-pass">✅ PASSOU</span>' if r["passou"] else '<span class="badge badge-fail">❌ FALHOU</span>'
    status_badge = f'<span class="badge badge-status">{r["status_code"]}</span>'
    return f"<tr><td>{r['nome']}</td><td>{status_badge}</td><td>{r['detalhe']}</td><td>{badge}</td></tr>"


def main():
    print("🔄 Verificando conexão com servidor...")
    try:
        requests.get(BASE_URL, timeout=3)
    except requests.ConnectionError:
        print("❌ Servidor não está rodando. Execute: python servidor_mock.py")
        sys.exit(1)

    print("🧪 Executando testes...\n")

    testes_manuais = [
        {"id": "CT01", "cenario": "Login válido", **executar_teste("CT01", teste_ct01)},
        {"id": "CT02", "cenario": "Senha incorreta", **executar_teste("CT02", teste_ct02)},
        {"id": "CT03", "cenario": "Usuário inexistente", **executar_teste("CT03", teste_ct03)},
        {"id": "CT04", "cenario": "Campos vazios", **executar_teste("CT04", teste_ct04)},
        {"id": "CT05", "cenario": "Email inválido", **executar_teste("CT05", teste_ct05)},
        {"id": "CT06", "cenario": "Conta bloqueada", **executar_teste("CT06", teste_ct06)},
        {"id": "CT07", "cenario": "Logout", **executar_teste("CT07", teste_ct07)},
    ]

    testes_seg = [
        {"nome": "SQL Injection", **executar_teste("SQL Injection", teste_sql_injection)},
    ]

    todos = testes_manuais + testes_seg
    total = len(todos)
    passou = sum(1 for t in todos if t["passou"])
    falhou = total - passou

    linhas_m = "\n".join(linha_manual(r) for r in testes_manuais)
    linhas_s = "\n".join(linha_seg(r) for r in testes_seg)

    html = TEMPLATE_HTML.format(
        data_hora=datetime.now().strftime("%d/%m/%Y às %H:%M:%S"),
        total=total, passou=passou, falhou=falhou,
        linhas_manual=linhas_m,
        linhas_seguranca=linhas_s
    )

    os.makedirs("relatorios", exist_ok=True)
    caminho = "relatorios/relatorio_login.html"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✅ Relatório gerado: {caminho}")
    print(f"📊 Resultado: {passou}/{total} testes passaram")

    for t in todos:
        ic = t.get("id", t.get("nome", ""))
        status = "✅" if t["passou"] else "❌"
        print(f"  {status} {ic}: {t['detalhe']}")


if __name__ == "__main__":
    main()
