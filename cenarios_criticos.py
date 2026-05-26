"""
docs/cenarios_criticos.py
=========================
Identificação e Classificação de Cenários Críticos
Conforme seção 3 do documento da atividade.

Execute com:
    python docs/cenarios_criticos.py
"""

from colorama import Fore, Style, init
from tabulate import tabulate

init(autoreset=True)

# ─── Definição dos Cenários ───────────────────────────────────────────────────

CENARIOS = [
    # (prioridade, emoji, cenário, risco, justificativa, caso_relacionado)
    ("CRÍTICO",  "🔴", "Login com credenciais válidas",
     "ALTO",
     "Falha impede acesso legítimo ao sistema, impactando todos os usuários.",
     "CT01"),

    ("CRÍTICO",  "🔴", "Bloqueio após tentativas inválidas",
     "ALTO",
     "Sem bloqueio, ataques de força bruta comprometem todas as contas.",
     "CT06"),

    ("CRÍTICO",  "🔴", "SQL Injection no campo de login",
     "ALTO",
     "Permite acesso não autorizado e exposição do banco de dados.",
     "Extra"),

    ("CRÍTICO",  "🔴", "Controle de sessão (expiração de token)",
     "ALTO",
     "Sessões sem expiração permitem acesso mesmo após logout.",
     "CT07"),

    ("CRÍTICO",  "🔴", "Recuperação de senha segura",
     "ALTO",
     "Fluxo inseguro permite que invasores redefinam senhas alheias.",
     "Extra"),

    ("MÉDIO",    "🟡", "Mensagens de erro informativas",
     "MÉDIO",
     "Mensagens vagas prejudicam UX; mensagens detalhadas expõem dados.",
     "CT02/CT03"),

    ("MÉDIO",    "🟡", "Validação de campos obrigatórios",
     "MÉDIO",
     "Campos vazios podem causar erros internos no servidor.",
     "CT04"),

    ("MÉDIO",    "🟡", "Validação de formato de email",
     "MÉDIO",
     "Email mal formatado pode causar falhas silenciosas no sistema.",
     "CT05"),

    ("BAIXO",    "🟢", "Layout e responsividade da tela de login",
     "BAIXO",
     "Afeta experiência visual, mas não compromete segurança ou acesso.",
     "UI"),

    ("BAIXO",    "🟢", "Visibilidade da senha (mostrar/ocultar)",
     "BAIXO",
     "Melhoria de UX sem impacto direto na segurança funcional.",
     "UI"),
]


def exibir_por_prioridade(prioridade: str, cor):
    filtrado = [c for c in CENARIOS if c[0] == prioridade]
    print(cor + f"\n  {'🔴' if prioridade == 'CRÍTICO' else '🟡' if prioridade == 'MÉDIO' else '🟢'} "
          f"Prioridade {prioridade} ({len(filtrado)} cenários)" + Style.RESET_ALL)

    tabela = [
        [c[2], c[3], c[4], c[5]]
        for c in filtrado
    ]
    print(tabulate(tabela,
                   headers=["Cenário", "Risco", "Justificativa", "CT"],
                   tablefmt="rounded_outline",
                   maxcolwidths=[30, 8, 45, 8]))


def main():
    print("\n" + "=" * 65)
    print("  🚨 IDENTIFICAÇÃO DE CENÁRIOS CRÍTICOS – Sistema de Login")
    print("  UNINORTE | Ciência da Computação | Teste de Software")
    print("=" * 65)

    print("""
  Critério de classificação:
  🔴 CRÍTICO – Comprometem segurança ou impedem acesso ao sistema
  🟡 MÉDIO   – Afetam qualidade e experiência do usuário
  🟢 BAIXO   – Melhorias visuais sem impacto funcional crítico
    """)

    exibir_por_prioridade("CRÍTICO", Fore.RED)
    exibir_por_prioridade("MÉDIO",   Fore.YELLOW)
    exibir_por_prioridade("BAIXO",   Fore.GREEN)

    criticos = sum(1 for c in CENARIOS if c[0] == "CRÍTICO")
    medios   = sum(1 for c in CENARIOS if c[0] == "MÉDIO")
    baixos   = sum(1 for c in CENARIOS if c[0] == "BAIXO")

    print(f"\n  📊 Resumo: 🔴 {criticos} críticos | 🟡 {medios} médios | 🟢 {baixos} baixos")
    print("""
  💡 Recomendação de automação:
     → Automatizar TODOS os cenários críticos (regressão contínua)
     → Automatizar cenários médios de validação de campo
     → Cenários baixos podem ser verificados manualmente por sprint
    """)


if __name__ == "__main__":
    main()
