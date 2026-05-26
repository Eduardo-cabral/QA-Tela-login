# 🔐 Projeto de Testes de Login
**UNINORTE – Ciência da Computação – Teste de Software**  
Professora: Lucélia Mota | Data de entrega: 11/05/26

---

## 📁 Estrutura do Projeto

```
testes_login/
├── manual/
│   └── casos_de_teste.py        # CT01 a CT07 (testes manuais simulados)
├── automacao/
│   ├── web/
│   │   └── test_login_web.py    # Automação Web com Selenium
│   └── api/
│       └── test_login_api.py    # Automação API com requests + pytest
├── relatorios/
│   └── gerar_relatorio.py       # Geração de relatório HTML
├── docs/
│   └── cenarios_criticos.py     # Classificação de cenários críticos
├── servidor_mock.py             # Servidor Flask de login para testes
├── requirements.txt
└── README.md
```

## ⚙️ Instalação

```bash
pip install -r requirements.txt
```

## 🚀 Como Executar

### Subir o servidor de testes:
```bash
python servidor_mock.py
```

### Testes manuais:
```bash
python manual/casos_de_teste.py
```

### Testes de API:
```bash
pytest automacao/api/test_login_api.py -v
```

### Relatório HTML:
```bash
pytest automacao/api/test_login_api.py --html=relatorios/resultado.html
```

### Testes Web (requer Chrome + ChromeDriver):
```bash
pytest automacao/web/test_login_web.py -v
```
