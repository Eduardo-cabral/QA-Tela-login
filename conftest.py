import threading
import time

import pytest
import requests

from servidor_mock import app as flask_app


@pytest.fixture(scope="session", autouse=True)
def flask_server():
    """Inicia o servidor Flask de teste antes de executar qualquer teste."""
    thread = threading.Thread(
        target=flask_app.run,
        kwargs={"host": "127.0.0.1", "port": 5000, "debug": False, "use_reloader": False},
        daemon=True,
    )
    thread.start()

    # Aguarda o servidor ficar disponível.
    for _ in range(20):
        try:
            requests.get("http://127.0.0.1:5000/login-page", timeout=1)
            break
        except requests.exceptions.RequestException:
            time.sleep(0.5)
    else:
        pytest.skip("O servidor de teste Flask não iniciou.")

    yield
