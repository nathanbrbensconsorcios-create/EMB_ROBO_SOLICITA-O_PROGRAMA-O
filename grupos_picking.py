# =============================================================================
# grupos_picking.py — Cadastro e persistência de Grupos de Picking
# =============================================================================
# Permite cadastrar, em tempo de execução (via aba "Cadastro de Grupos de
# Picking" da UI), novos códigos de CARRO nos dicionários de roteamento
# TIPO_CARRO e CARRO_ZLOLMM027 — sem precisar alterar o código-fonte.
#
# Os grupos cadastrados são persistidos em GRUPOS_PICKING_PATH (JSON) e
# recarregados automaticamente na próxima abertura do robô, via
# carregar_grupos().
#
# Regras de roteamento (não alteradas — apenas alimentam os dicionários já
# usados por orchestrator.py):
#   • "Ordem MES - Montador"   → TIPO_CARRO[grupo]      = "Montador"
#   • "Ordem não MES"          → CARRO_ZLOLMM027[grupo] = "ZLOLMM027"
#   • "Ordem MES - Fabricante" → nenhum dicionário é alterado (o roteamento
#     padrão já direciona para FABRICANTE quando o carro não é encontrado em
#     nenhum dos dois dicionários acima)
# =============================================================================

import json
import os

from config import GRUPOS_PICKING_PATH, TIPO_CARRO, CARRO_ZLOLMM027

# ---------------------------------------------------------------------------
# Opções exibidas no ComboBox "Tipo de Classificação"
# ---------------------------------------------------------------------------
TIPO_MONTADOR: str   = "Ordem MES - Montador"
TIPO_NAO_MES: str    = "Ordem não MES"
TIPO_FABRICANTE: str = "Ordem MES - Fabricante"

TIPOS_CLASSIFICACAO: tuple[str, ...] = (TIPO_MONTADOR, TIPO_NAO_MES, TIPO_FABRICANTE)


def _grupo_existe(grupo: str) -> bool:
    """Verifica se o grupo já está cadastrado em TIPO_CARRO ou CARRO_ZLOLMM027."""
    return grupo in TIPO_CARRO or grupo in CARRO_ZLOLMM027


def carregar_grupos() -> None:
    """
    Carrega o JSON de grupos de picking (se existir) e atualiza TIPO_CARRO e
    CARRO_ZLOLMM027 em memória.

    Deve ser chamada uma única vez, na inicialização da aplicação (antes do
    processamento de ordens). Os dicionários são atualizados por mutação
    (atribuição de chave), preservando a mesma referência de objeto já
    importada por config.py e demais módulos (orchestrator.py, etc.).
    """
    if not os.path.exists(GRUPOS_PICKING_PATH):
        return

    try:
        with open(GRUPOS_PICKING_PATH, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except Exception as e:
        print(f"⚠ Falha ao carregar {GRUPOS_PICKING_PATH}: {e}")
        return

    for grupo in dados.get("montador", []):
        TIPO_CARRO[grupo] = "Montador"

    for grupo in dados.get("zlolmm027", []):
        CARRO_ZLOLMM027[grupo] = "ZLOLMM027"

    print(f"✓ Grupos de picking carregados de {GRUPOS_PICKING_PATH}")


def salvar_grupos() -> bool:
    """
    Persiste o estado atual de TIPO_CARRO e CARRO_ZLOLMM027 em
    GRUPOS_PICKING_PATH (JSON).

    Retorna:
        bool: True se salvo com sucesso, False em caso de erro.
    """
    dados = {
        "montador":  sorted(grupo for grupo, tipo in TIPO_CARRO.items() if tipo == "Montador"),
        "zlolmm027": sorted(CARRO_ZLOLMM027.keys()),
    }
    try:
        pasta = os.path.dirname(GRUPOS_PICKING_PATH)
        if pasta:
            os.makedirs(pasta, exist_ok=True)
        with open(GRUPOS_PICKING_PATH, "w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"⚠ Falha ao salvar {GRUPOS_PICKING_PATH}: {e}")
        return False


def cadastrar_grupo(grupo: str, tipo_classificacao: str) -> None:
    """
    Valida e cadastra um novo Grupo de Picking conforme o Tipo de Classificação.

    Parâmetros:
        grupo (str)              : Código do grupo de picking (ex.: "IA9").
        tipo_classificacao (str) : Uma das opções em TIPOS_CLASSIFICACAO.

    Regras:
        - "Ordem MES - Montador"   → TIPO_CARRO[grupo]      = "Montador"
        - "Ordem não MES"          → CARRO_ZLOLMM027[grupo] = "ZLOLMM027"
        - "Ordem MES - Fabricante" → apenas validado; nenhum dicionário é
          alterado (fluxo já coberto pelo roteamento padrão)

    Lança:
        ValueError: quando o grupo está vazio, não possui exatamente 3
                    caracteres, o tipo não foi selecionado, ou o grupo já
                    está cadastrado.
    """
    grupo = (grupo or "").strip().upper()

    if not grupo:
        raise ValueError("⚠️ Informe o Grupo de Picking.")

    if len(grupo) != 3:
        raise ValueError("⚠️ Grupo de Picking deve conter exatamente 3 caracteres.")

    if not tipo_classificacao:
        raise ValueError("⚠️ Selecione o Tipo de Classificação.")

    if _grupo_existe(grupo):
        raise ValueError("🔁 Grupo já cadastrado.")

    if tipo_classificacao == TIPO_MONTADOR:
        TIPO_CARRO[grupo] = "Montador"
    elif tipo_classificacao == TIPO_NAO_MES:
        CARRO_ZLOLMM027[grupo] = "ZLOLMM027"
    elif tipo_classificacao == TIPO_FABRICANTE:
        pass  # Coberto pelo roteamento padrão (FABRICANTE) — nenhum dicionário alterado
    else:
        raise ValueError("⚠️ Selecione um Tipo de Classificação válido.")

    salvar_grupos()
