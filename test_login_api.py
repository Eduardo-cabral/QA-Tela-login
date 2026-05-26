"""
automacao/api/test_login_api.py
================================
Automação de Testes de API – POST /login
Equivalente Python ao exemplo Node.js do documento.

Execute com:
    pytest automacao/api/test_login_api.py -v
    pytest automacao/api/test_login_api.py -v --html=relatorios/resultado.html

⚠️  O servidor_mock.py deve estar rodando antes de executar.
"""

import pytest
import requests

BASE_URL = "http://127.0.0.1:5000"


# ─── Fixture: reseta conta antes de cada teste ────────────────────────────────

@pytest.fixture(autouse=True)
def resetar_conta_principal():
    """Garante estado limpo para cada teste."""
    requests.post(f"{BASE_URL}/resetar-tentativas",
                  json={"email": "teste@email.com"})
    yield
    requests.post(f"{BASE_URL}/resetar-tentativas",
                  json={"email": "teste@email.com"})


# ─── Classe de Testes ─────────────────────────────────────────────────────────

class TestLoginAPI:
    """
    Suite de testes automatizados para o endpoint POST /login.
    Cobre CT01 a CT07 e cenários críticos de segurança.
    """

    # CT01 – Login válido
    def test_ct01_login_valido_retorna_200_e_token(self):
        """CT01: Login com credenciais corretas deve retornar 200 e um token."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "teste@email.com",
            "senha": "123456"
        })
        assert response.status_code == 200
        dados = response.json()
        assert dados["sucesso"] is True
        assert "token" in dados
        assert len(dados["token"]) > 0

    # CT02 – Senha incorreta
    def test_ct02_senha_incorreta_retorna_401(self):
        """CT02: Senha errada deve retornar 401 com erro SENHA_INVALIDA."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "teste@email.com",
            "senha": "senha_errada"
        })
        assert response.status_code == 401
        dados = response.json()
        assert dados["sucesso"] is False
        assert dados["erro"] == "SENHA_INVALIDA"

    # CT03 – Usuário inexistente
    def test_ct03_usuario_inexistente_retorna_401(self):
        """CT03: Usuário desconhecido deve retornar 401 com USUARIO_NAO_ENCONTRADO."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "fantasma@email.com",
            "senha": "qualquer"
        })
        assert response.status_code == 401
        dados = response.json()
        assert dados["erro"] == "USUARIO_NAO_ENCONTRADO"

    # CT04 – Campos vazios
    def test_ct04_campos_vazios_retorna_400(self):
        """CT04: Campos obrigatórios em branco devem retornar 400."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "",
            "senha": ""
        })
        assert response.status_code == 400
        assert response.json()["erro"] == "CAMPOS_OBRIGATORIOS"

    def test_ct04b_apenas_email_vazio_retorna_400(self):
        """CT04b: Email em branco com senha preenchida também deve falhar."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "",
            "senha": "123456"
        })
        assert response.status_code == 400

    def test_ct04c_body_vazio_retorna_400(self):
        """CT04c: Body vazio deve retornar 400."""
        response = requests.post(f"{BASE_URL}/login", json={})
        assert response.status_code == 400

    # CT05 – Email inválido
    def test_ct05_email_sem_arroba_retorna_400(self):
        """CT05: Email sem '@' deve retornar 400 com EMAIL_INVALIDO."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "emailsemarroba.com",
            "senha": "123456"
        })
        assert response.status_code == 400
        assert response.json()["erro"] == "EMAIL_INVALIDO"

    def test_ct05b_email_sem_dominio_retorna_400(self):
        """CT05b: Email sem domínio deve retornar 400."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "usuario@",
            "senha": "123456"
        })
        assert response.status_code == 400

    # CT06 – Conta bloqueada
    def test_ct06_bloqueio_apos_3_tentativas_invalidas(self):
        """CT06: Após 3 tentativas erradas, conta deve ser bloqueada (403)."""
        for _ in range(3):
            requests.post(f"{BASE_URL}/login", json={
                "email": "teste@email.com",
                "senha": "errada"
            })

        # Mesmo com a senha correta, deve estar bloqueada
        response = requests.post(f"{BASE_URL}/login", json={
            "email": "teste@email.com",
            "senha": "123456"
        })
        assert response.status_code == 403
        assert "BLOQUEADA" in response.json()["erro"]

    # CT07 – Logout
    def test_ct07_logout_invalida_token(self):
        """CT07: Após logout, o token não deve mais ser aceito em rotas protegidas."""
        # Login
        login_resp = requests.post(f"{BASE_URL}/login", json={
            "email": "teste@email.com",
            "senha": "123456"
        })
        token = login_resp.json()["token"]

        # Acesso autorizado antes do logout
        perfil_antes = requests.get(
            f"{BASE_URL}/perfil",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert perfil_antes.status_code == 200

        # Logout
        logout_resp = requests.post(f"{BASE_URL}/logout", json={"token": token})
        assert logout_resp.status_code == 200

        # Acesso negado após logout
        perfil_depois = requests.get(
            f"{BASE_URL}/perfil",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert perfil_depois.status_code == 401

    # ── Segurança: SQL Injection ──────────────────────────────────────────────

    @pytest.mark.parametrize("payload_email, payload_senha", [
        ("' OR '1'='1", "' OR '1'='1"),
        ("admin'--", "qualquer"),
        ("'; DROP TABLE usuarios; --", "senha"),
        (" OR 1=1 --", "123456"),
    ])
    def test_seguranca_sql_injection_deve_falhar(self, payload_email, payload_senha):
        """Segurança: Tentativas de SQL Injection NÃO devem resultar em login."""
        response = requests.post(f"{BASE_URL}/login", json={
            "email": payload_email,
            "senha": payload_senha
        })
        dados = response.json()
        assert response.status_code in (400, 401)
        assert dados.get("sucesso") is not True

    # ── Segurança: Acesso a rota protegida sem token ──────────────────────────

    def test_seguranca_rota_protegida_sem_token_retorna_401(self):
        """Segurança: Acesso à rota protegida sem token deve ser bloqueado."""
        response = requests.get(f"{BASE_URL}/perfil")
        assert response.status_code == 401

    def test_seguranca_rota_protegida_com_token_falso_retorna_401(self):
        """Segurança: Token inventado não deve conceder acesso."""
        response = requests.get(
            f"{BASE_URL}/perfil",
            headers={"Authorization": "Bearer token_completamente_falso"}
        )
        assert response.status_code == 401


# ─── Ponto de entrada direto ──────────────────────────────────────────────────

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
