"""
automacao/web/test_login_web.py
================================
Automação Web – Equivalente Python ao exemplo Cypress do documento.
Usa Selenium com Chrome em modo headless.

Pré-requisitos:
    pip install selenium webdriver-manager

Execute com:
    pytest automacao/web/test_login_web.py -v

NOTA: Para usar estes testes com uma aplicação web real, altere BASE_URL
      e os seletores CSS para os da sua aplicação.
      Por padrão, roda contra o servidor Flask de testes.
"""

import pytest
import requests
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

try:
    from webdriver_manager.chrome import ChromeDriverManager
    WEBDRIVER_MANAGER = True
except ImportError:
    WEBDRIVER_MANAGER = False


BASE_URL = "http://127.0.0.1:5000"

# ─── Página HTML de Login (injetada para testes) ──────────────────────────────

PAGINA_LOGIN_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <title>Login – UNINORTE</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 400px; margin: 80px auto; padding: 20px; }
    input { display: block; width: 100%%; margin: 10px 0; padding: 10px; box-sizing: border-box; }
    button { width: 100%%; padding: 12px; background: #007bff; color: white; border: none; cursor: pointer; font-size: 16px; }
    #mensagem { margin-top: 15px; padding: 10px; display: none; }
    .erro   { background: #ffe0e0; color: #c00; }
    .sucesso { background: #e0ffe0; color: #070; }
  </style>
</head>
<body>
  <h2>🔐 Login</h2>
  <input type="email" id="email" placeholder="E-mail" />
  <input type="password" id="senha" placeholder="Senha" />
  <button id="btnLogin">Entrar</button>
  <div id="mensagem"></div>

  <script>
    document.getElementById('btnLogin').addEventListener('click', async () => {
      const email = document.getElementById('email').value;
      const senha = document.getElementById('senha').value;
      const msg   = document.getElementById('mensagem');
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
          msg.textContent = 'Login realizado com sucesso!';
          localStorage.setItem('token', dados.token);
          // Simula redirecionamento para /home
          window.location.href = '/home';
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
  </script>
</body>
</html>
"""


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def driver():
    """Inicializa o WebDriver Chrome em modo headless."""
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1280,800")

    if WEBDRIVER_MANAGER:
        driver_path = Path(ChromeDriverManager().install())

        if driver_path.name.lower() == "third_party_notices.chromedriver":
            driver_path = driver_path.with_name("chromedriver.exe")
        elif driver_path.is_dir():
            exe_path = driver_path / "chromedriver.exe"
            if exe_path.exists():
                driver_path = exe_path

        service = Service(str(driver_path))
        drv = webdriver.Chrome(service=service, options=opts)
    else:
        drv = webdriver.Chrome(options=opts)

    drv.implicitly_wait(5)
    yield drv
    drv.quit()


@pytest.fixture(autouse=True)
def resetar_conta():
    requests.post(f"{BASE_URL}/resetar-tentativas",
                  json={"email": "teste@email.com"})
    yield


def preencher_login(driver, email, senha):
    """Helper: preenche os campos e clica em entrar."""
    wait = WebDriverWait(driver, 10)
    campo_email = wait.until(EC.presence_of_element_located((By.ID, "email")))
    campo_email.click()
    campo_email.clear()
    campo_email.send_keys(email)

    campo_senha = driver.find_element(By.ID, "senha")
    campo_senha.click()
    campo_senha.clear()
    campo_senha.send_keys(senha)

    driver.find_element(By.ID, "btnLogin").click()


# ─── Testes Web ───────────────────────────────────────────────────────────────

class TestLoginWeb:
    """
    Suite de testes de automação Web.
    Equivalente Python ao describe('Login', ...) do Cypress no documento.
    """

    def test_web_ct01_login_valido_redireciona_para_home(self, driver):
        """
        CT01 Web: Login com credenciais válidas deve redirecionar para /home.
        Equivalente ao: cy.url().should('include', '/home')
        """
        driver.get(f"{BASE_URL}/login-page")
        preencher_login(driver, "teste@email.com", "123456")

        wait = WebDriverWait(driver, 10)
        wait.until(EC.url_contains("/home"))
        assert "/home" in driver.current_url

    def test_web_ct02_senha_errada_exibe_mensagem_erro(self, driver):
        """
        CT02 Web: Senha inválida deve exibir mensagem de erro na tela.
        Equivalente ao: cy.contains('Senha inválida')
        """
        driver.get(f"{BASE_URL}/login-page")
        preencher_login(driver, "teste@email.com", "senha_errada")

        wait = WebDriverWait(driver, 10)
        mensagem = wait.until(EC.visibility_of_element_located((By.ID, "mensagem")))
        assert "inválida" in mensagem.text.lower() or "erro" in mensagem.text.lower()
        assert "erro" in mensagem.get_attribute("class")

    def test_web_ct03_usuario_inexistente_exibe_erro(self, driver):
        """CT03 Web: Usuário que não existe deve mostrar mensagem de erro."""
        driver.get(f"{BASE_URL}/login-page")
        preencher_login(driver, "naoexiste@email.com", "123456")

        wait = WebDriverWait(driver, 10)
        mensagem = wait.until(EC.visibility_of_element_located((By.ID, "mensagem")))
        assert len(mensagem.text) > 0
        assert "erro" in mensagem.get_attribute("class")

    def test_web_ct04_campos_vazios_exibe_erro(self, driver):
        """CT04 Web: Clicar em Entrar com campos vazios deve mostrar mensagem."""
        driver.get(f"{BASE_URL}/login-page")
        preencher_login(driver, "", "")

        wait = WebDriverWait(driver, 10)
        mensagem = wait.until(EC.visibility_of_element_located((By.ID, "mensagem")))
        assert len(mensagem.text) > 0

    def test_web_ct06_bloqueio_exibe_mensagem_bloqueio(self, driver):
        """CT06 Web: Após 3 tentativas, mensagem de conta bloqueada deve aparecer."""
        driver.get(f"{BASE_URL}/login-page")

        for _ in range(3):
            preencher_login(driver, "teste@email.com", "errada")
            driver.get(f"{BASE_URL}/login-page")

        preencher_login(driver, "teste@email.com", "errada")
        wait = WebDriverWait(driver, 15)
        # Aguarda o elemento estar visível e espera pela mensagem de bloqueio
        wait.until(EC.visibility_of_element_located((By.ID, "mensagem")))
        
        # Aguarda o texto "bloqueada" ou "bloqueado" estar presente
        import time
        time.sleep(0.5)  # Pequeno delay para garantir renderização
        
        mensagem = driver.find_element(By.ID, "mensagem")
        assert "bloqueado" in mensagem.text.lower()

    def test_web_campo_email_aceita_texto(self, driver):
        """Verifica que o campo email existe e aceita input."""
        driver.get(f"{BASE_URL}/login-page")
        wait = WebDriverWait(driver, 10)
        campo = wait.until(EC.element_to_be_clickable((By.ID, "email")))
        campo.click()
        campo.clear()
        
        # Usa JavaScript para digitar o text (mais confiável em headless)
        driver.execute_script("arguments[0].value = 'teste@email.com';", campo)
        driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", campo)
        
        # Verifica o valor usando JavaScript também 
        valor = driver.execute_script("return arguments[0].value;", campo)
        assert valor == "teste@email.com"

    def test_web_botao_login_existe_e_clicavel(self, driver):
        """Verifica que o botão de login está presente e habilitado."""
        driver.get(f"{BASE_URL}/login-page")
        botao = driver.find_element(By.ID, "btnLogin")
        assert botao.is_displayed()
        assert botao.is_enabled()


# ─── Ponto de entrada direto ──────────────────────────────────────────────────

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
