"""
manual/casos_de_teste.py
========================
Casos de Teste Manuais – CT01 a CT07
Tabela completa conforme o documento da atividade.

Execute com:
    python manual/casos_de_teste.py

⚠️  O servidor_mock.py deve estar rodando antes de executar este arquivo.
"""

import requests
from colorama import Fore, Style, init
from tabulate import tabulate
import sys
import os

init(autoreset=True)

BASE_URL = "http://127.0.0.1:5000"

# ─── Utilitários de exibição ──────────────────────────────────────────────────

def cabecalho(titulo: str):
    print("\n" + "=" * 60)
    print(f"  {titulo}")
    print("=" * 60)


def resultado_linha(passou: bool, id_ct: str, cenario: str, obtido: str) -> list:
    status = f"{Fore.GREEN}✅ PASSOU{Style.RESET_ALL}" if passou else f"{Fore.RED}❌ FALHOU{Style.RESET_ALL}"
    return [id_ct, cenario, obtido, status]


# ─── Casos de Teste ───────────────────────────────────────────────────────────

def resetar_conta(email="teste@email.com"):
    """Reseta o estado da conta entre testes."""
    requests.post(f"{BASE_URL}/resetar-tentativas", json={"email": email})


def ct01_login_valido():
    """CT01 – Login com email e senha corretos → acesso ao sistema."""
    resetar_conta()
    r = requests.post(f"{BASE_URL}/login", json={
        "email": "teste@email.com",
        "senha": "123456"
    })
    passou = r.status_code == 200 and r.json().get("sucesso") is True
    obtido = f"Status {r.status_code} | token={'sim' if r.json().get('token') else 'não'}"
    return resultado_linha(passou, "CT01", "Login válido", obtido)


def ct02_senha_incorreta():
    """CT02 – Senha inválida → mensagem de erro."""
    resetar_conta()
    r = requests.post(f"{BASE_URL}/login", json={
        "email": "teste@email.com",
        "senha": "senha_errada"
    })
    passou = r.status_code == 401 and "SENHA_INVALIDA" in r.json().get("erro", "")
    obtido = f"Status {r.status_code} | erro={r.json().get('erro')}"
    return resultado_linha(passou, "CT02", "Senha incorreta", obtido)


def ct03_usuario_inexistente():
    """CT03 – Usuário que não existe → erro de autenticação."""
    r = requests.post(f"{BASE_URL}/login", json={
        "email": "naoexiste@email.com",
        "senha": "qualquer"
    })
    passou = r.status_code == 401 and "USUARIO_NAO_ENCONTRADO" in r.json().get("erro", "")
    obtido = f"Status {r.status_code} | erro={r.json().get('erro')}"
    return resultado_linha(passou, "CT03", "Usuário inexistente", obtido)


def ct04_campos_vazios():
    """CT04 – Campos em branco → validação obrigatória."""
    r = requests.post(f"{BASE_URL}/login", json={"email": "", "senha": ""})
    passou = r.status_code == 400 and "CAMPOS_OBRIGATORIOS" in r.json().get("erro", "")
    obtido = f"Status {r.status_code} | erro={r.json().get('erro')}"
    return resultado_linha(passou, "CT04", "Campos vazios", obtido)


def ct05_email_invalido():
    """CT05 – Email com formato incorreto → mensagem de erro."""
    r = requests.post(f"{BASE_URL}/login", json={
        "email": "email-sem-arroba",
        "senha": "123456"
    })
    passou = r.status_code == 400 and "EMAIL_INVALIDO" in r.json().get("erro", "")
    obtido = f"Status {r.status_code} | erro={r.json().get('erro')}"
    return resultado_linha(passou, "CT05", "Email inválido", obtido)


def ct06_conta_bloqueada():
    """CT06 – Exceder tentativas → conta bloqueada."""
    resetar_conta()
    for _ in range(3):
        requests.post(f"{BASE_URL}/login", json={
            "email": "teste@email.com",
            "senha": "errada"
        })
    # Tenta logar mesmo com senha correta após bloqueio
    r = requests.post(f"{BASE_URL}/login", json={
        "email": "teste@email.com",
        "senha": "123456"
    })
    passou = r.status_code == 403 and "BLOQUEADA" in r.json().get("erro", "")
    obtido = f"Status {r.status_code} | erro={r.json().get('erro')}"
    return resultado_linha(passou, "CT06", "Conta bloqueada", obtido)


def ct07_logout():
    """CT07 – Fazer logout → sessão encerrada."""
    resetar_conta()
    # Primeiro faz login para obter token
    login_r = requests.post(f"{BASE_URL}/login", json={
        "email": "teste@email.com",
        "senha": "123456"
    })
    token = login_r.json().get("token", "")

    # Verifica que o token está ativo
    perfil_antes = requests.get(
        f"{BASE_URL}/perfil",
        headers={"Authorization": f"Bearer {token}"}
    )

    # Faz logout
    logout_r = requests.post(f"{BASE_URL}/logout", json={"token": token})

    # Verifica que o token foi invalidado
    perfil_depois = requests.get(
        f"{BASE_URL}/perfil",
        headers={"Authorization": f"Bearer {token}"}
    )

    passou = (
        logout_r.status_code == 200
        and perfil_antes.status_code == 200
        and perfil_depois.status_code == 401
    )
    obtido = f"Logout={logout_r.status_code} | Sessão depois={perfil_depois.status_code}"
    return resultado_linha(passou, "CT07", "Logout", obtido)


# ─── Runner Principal ─────────────────────────────────────────────────────────

def main():
    cabecalho("🧪 CASOS DE TESTE MANUAIS – Sistema de Login")
    print(f"  Conectando em: {BASE_URL}\n")

    # Verificar servidor
    try:
        requests.get(BASE_URL, timeout=3)
    except requests.ConnectionError:
        print(Fore.RED + "❌ Erro: Servidor não está rodando.")
        print(Fore.YELLOW + "   Execute primeiro: python servidor_mock.py")
        sys.exit(1)

    casos = [
        ct01_login_valido,
        ct02_senha_incorreta,
        ct03_usuario_inexistente,
        ct04_campos_vazios,
        ct05_email_invalido,
        ct06_conta_bloqueada,
        ct07_logout,
    ]

    tabela = []
    passou_total = 0

    for caso in casos:
        linha = caso()
        tabela.append(linha)
        if "PASSOU" in linha[3]:
            passou_total += 1

    print(tabulate(
        tabela,
        headers=["ID", "Cenário", "Resultado Obtido", "Status"],
        tablefmt="rounded_outline"
    ))

    total = len(casos)
    falhou = total - passou_total
    print(f"\n  📊 Total: {total} | ✅ Passou: {passou_total} | ❌ Falhou: {falhou}")

    if falhou == 0:
        print(Fore.GREEN + "\n  🎉 Todos os casos de teste passaram!\n")
    else:
        print(Fore.RED + f"\n  ⚠️  {falhou} caso(s) falharam. Verifique os resultados.\n")


if __name__ == "__main__":
    main()
