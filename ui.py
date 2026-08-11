# =============================================================================
# ui.py — Interface gráfica Tkinter do Robô SAP
# =============================================================================

import os
from tkinter import (
    Button,
    DoubleVar,
    Entry,
    filedialog,
    Frame,
    Label,
    Tk,
    mainloop,
    messagebox,
    ttk,
)

from sap_connection import conectar_sap
from orchestrator import Orchestrator
from grupos_picking import TIPOS_CLASSIFICACAO, cadastrar_grupo, carregar_grupos


def criar_janela() -> None:
    """
    Cria e exibe a janela principal do robô.

    Estrutura (ttk.Notebook com duas abas):
        Aba 1 — "Processamento de Ordens" (fluxo original, preservado):
            - Botão para anexar a planilha Excel a ser processada (substitui
              o caminho fixo "C:\base") + label com as colunas obrigatórias
            - Label de status dinâmico (aguardando / em execução / concluído)
            - 3 Labels de resumo (total / sucesso / erro) — limpas a cada execução
            - ttk.Progressbar + Label de percentual, refletindo o andamento
              real do processamento (atualizados via update_idletasks())
            - Botão "Iniciar" desabilitado durante o processamento e
              reabilitado ao terminar, permitindo nova demanda sem reabrir
              o programa
        Aba 2 — "Cadastro de Grupos de Picking":
            - Campo "Grupo de Picking" + ComboBox "Tipo de Classificação"
            - Botão "Cadastrar", que atualiza TIPO_CARRO / CARRO_ZLOLMM027
              e persiste o cadastro em grupos_picking.json
    """
    # Restaura, antes de montar a janela, os grupos de picking cadastrados
    # em execuções anteriores (grupos_picking.json).
    carregar_grupos()

    window = Tk()
    window.title("🤖 Robô SAP - ZLOLMM025")
    window.geometry("460x400")
    window.resizable(False, False)

    notebook = ttk.Notebook(window)
    notebook.pack(fill="both", expand=True, padx=8, pady=8)

    aba_processamento = Frame(notebook)
    aba_cadastro = Frame(notebook)
    notebook.add(aba_processamento, text="📋 Processamento de Ordens")
    notebook.add(aba_cadastro, text="🗂️ Cadastro de Grupos de Picking")

    # =========================================================================
    # ABA 1 — Processamento de Ordens (fluxo original preservado)
    # =========================================================================

    # Caminho da planilha selecionada pelo usuário (substitui o antigo
    # caminho fixo "C:\base\ZLOLMM025.xlsx").
    caminho_planilha = ""

    # --- Seleção da planilha Excel ---
    frame_arquivo = Frame(aba_processamento)
    frame_arquivo.pack(pady=(12, 2))

    lbl_arquivo = Label(
        frame_arquivo,
        text="📄 Nenhum arquivo selecionado",
        font=("Segoe UI", 9),
        fg="gray",
        wraplength=340,
    )

    def selecionar_arquivo() -> None:
        """Abre o seletor de arquivos e guarda o caminho da planilha escolhida."""
        nonlocal caminho_planilha
        caminho = filedialog.askopenfilename(
            title="Selecione a planilha de ordens",
            filetypes=[("Arquivos Excel", "*.xlsx *.xls")],
        )
        if not caminho:
            return
        caminho_planilha = caminho
        lbl_arquivo.config(text=f"📄 {os.path.basename(caminho)}", fg="black")

    Button(
        frame_arquivo,
        text="📁 Selecionar planilha...",
        command=selecionar_arquivo,
        width=22,
    ).pack()
    lbl_arquivo.pack(pady=(4, 0))

    Label(
        aba_processamento,
        text='ℹ️ A planilha deve conter exatamente as colunas: "CARRO", "OP", "OPERAÇÃO" e "STATUS".',
        font=("Segoe UI", 8),
        fg="gray",
        wraplength=420,
        justify="center",
    ).pack(pady=(4, 8))

    # --- Label de status dinâmico ---
    lbl_status = Label(
        aba_processamento,
        text="🕹️ Pressione 'Iniciar' para processar a planilha.",
        font=("Segoe UI", 10),
        fg="gray",
    )
    lbl_status.pack(pady=(2, 2))

    # --- Labels de resumo ---
    lbl_total   = Label(aba_processamento, text="", font=("Segoe UI", 11))
    lbl_sucesso = Label(aba_processamento, text="", font=("Segoe UI", 11), fg="green")
    lbl_erro    = Label(aba_processamento, text="", font=("Segoe UI", 11), fg="red")
    lbl_total.pack(pady=2)
    lbl_sucesso.pack(pady=2)
    lbl_erro.pack(pady=2)

    # --- Barra de progresso + percentual ---
    progresso_var = DoubleVar(value=0)
    progressbar = ttk.Progressbar(
        aba_processamento,
        orient="horizontal",
        mode="determinate",
        maximum=100,
        variable=progresso_var,
        length=380,
    )
    lbl_percentual = Label(aba_processamento, text="⏳ 0%", font=("Segoe UI", 9), fg="gray")
    progressbar.pack(pady=(10, 2))
    lbl_percentual.pack(pady=(0, 6))

    def atualizar_progresso(atual: int, total: int) -> None:
        """
        Callback repassado ao Orchestrator: atualiza a barra e o percentual
        após cada ordem processada, sem travar a interface.
        """
        percentual = int((atual / total) * 100) if total else 0
        progresso_var.set(percentual)
        emoji_progresso = "✅" if percentual >= 100 else "⏳"
        lbl_percentual.config(text=f"{emoji_progresso} {percentual}%")
        window.update_idletasks()

    def iniciar() -> None:
        """
        Callback do botão 'Iniciar / Iniciar nova demanda'.

        Fluxo:
            1. Valida se uma planilha foi selecionada
            2. Desabilita o botão e exibe estado 'em execução'
            3. Limpa os resultados e a barra de progresso da execução anterior
            4. Força atualização visual da janela antes da chamada bloqueante
            5. Conecta ao SAP, instancia o Orchestrator com a planilha
               selecionada e dispara fazer_login() repassando o callback
               de progresso
            6. Exibe o resumo e reabilita o botão
            7. Agenda a abertura do Excel 3 s após o término
        """
        if not caminho_planilha:
            messagebox.showwarning("⚠️ Atenção", "Selecione a planilha de ordens antes de iniciar.")
            return

        botao.config(state="disabled", text="⏳ Processando...")
        lbl_status.config(text="⚙️ Robô em execução, aguarde...", fg="blue")
        lbl_total.config(text="")
        lbl_sucesso.config(text="")
        lbl_erro.config(text="")
        progresso_var.set(0)
        lbl_percentual.config(text="⏳ 0%")
        window.update()

        try:
            session = conectar_sap()
            if session is None:
                raise RuntimeError("Não foi possível conectar ao SAP.")
            resultado = Orchestrator(session, excel_path=caminho_planilha).fazer_login(
                progress_callback=atualizar_progresso
            )
            total, sucesso, erros = resultado if resultado else (0, 0, 0)
        except Exception as e:
            messagebox.showerror("❌ Erro", str(e))
            total = sucesso = erros = 0

        lbl_status.config(text="✅ Processamento concluído!", fg="black")
        lbl_total.config(text=f"📦 Total de ordens processadas :  {total}")
        lbl_sucesso.config(text=f"✅ Total de ordens com sucesso :  {sucesso}")
        lbl_erro.config(text=f"❌ Total de ordens com erro        :  {erros}")

        botao.config(state="normal", text="🔄 Iniciar nova demanda")
        window.after(3000, lambda: os.startfile(caminho_planilha))

    botao = Button(aba_processamento, text="▶️ Iniciar", command=iniciar, width=22, height=2)
    botao.pack(pady=(6, 12))

    # =========================================================================
    # ABA 2 — Cadastro de Grupos de Picking
    # =========================================================================
    Label(
        aba_cadastro,
        text="🗂️ Cadastro de Grupos de Picking",
        font=("Segoe UI", 11, "bold"),
    ).pack(pady=(16, 12))

    frame_form = Frame(aba_cadastro)
    frame_form.pack(pady=4)

    Label(frame_form, text="🏷️ Grupo de Picking:").grid(row=0, column=0, sticky="e", padx=6, pady=8)
    validar_3_digitos = (window.register(lambda texto: len(texto) <= 3), "%P")
    entry_grupo = Entry(frame_form, width=20, validate="key", validatecommand=validar_3_digitos)
    entry_grupo.grid(row=0, column=1, padx=6, pady=8)

    Label(frame_form, text="🔖 Tipo de Classificação:").grid(row=1, column=0, sticky="e", padx=6, pady=8)
    combo_tipo = ttk.Combobox(
        frame_form,
        values=list(TIPOS_CLASSIFICACAO),
        state="readonly",
        width=22,
    )
    combo_tipo.grid(row=1, column=1, padx=6, pady=8)

    def cadastrar() -> None:
        """
        Callback do botão 'Cadastrar': valida e registra o grupo de picking,
        atualizando TIPO_CARRO / CARRO_ZLOLMM027 e persistindo em JSON.
        """
        try:
            cadastrar_grupo(entry_grupo.get(), combo_tipo.get())
        except ValueError as e:
            messagebox.showwarning("⚠️ Atenção", str(e))
            return

        messagebox.showinfo("🎉 Sucesso", "✅ Grupo cadastrado com sucesso.")
        entry_grupo.delete(0, "end")
        combo_tipo.set("")

    btn_cadastrar = Button(aba_cadastro, text="➕ Cadastrar", command=cadastrar, width=18, height=2)
    btn_cadastrar.pack(pady=16)

    mainloop()
