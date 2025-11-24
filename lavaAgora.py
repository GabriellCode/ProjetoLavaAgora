import sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk
from functools import partial
import os 
import time
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph

DB_NAME = 'lavanderia_terminal.db' 

PRECOS_PESO = {
    "POUCO (até 10kg/12pçs)": 50.00,
    "MÉDIO (até 16kg/20pçs)": 130.00,
    "MUITO (até 24kg/31pçs)": 200.00
}

PRECOS_EDREDOM = {
    1: 60.00,
    2: 95.00,
    3: 159.00,
    4: 243.00
}


CARGOS = ['Atendente', 'Lavador', 'Gerente']
HORARIOS = ['Integral (08h-18h)', 'Meio Período (12h-18h)']
SALARIO_BASE = {
    'Atendente': 1800.00,
    'Lavador': 2100.00,
    'Gerente': 3500.00
}

def conectar():
    return sqlite3.connect(DB_NAME)

def iniciar_banco():
    conn = conectar()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT, cpf TEXT, passar INTEGER, status TEXT,
            valor REAL, data TEXT, tipo TEXT, detalhes_servico TEXT,
            empregado TEXT
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS empregados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT UNIQUE, senha TEXT, nome TEXT,
            cargo TEXT, salario REAL, horario TEXT,
            nivel_acesso TEXT DEFAULT 'COMUM' 
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS log_servicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empregado TEXT,
            valor REAL,
            data TEXT
        )
    ''')
    
    colunas_pedidos = [
        ('cpf', 'TEXT', "'N/D'"), ('tipo', 'TEXT', "'PESO'"),
        ('detalhes_servico', 'TEXT', "'Não especificado'"), ('empregado', 'TEXT', "'SISTEMA'"),
    ]
    for col_name, col_type, default_val in colunas_pedidos:
        try:
            c.execute(f"ALTER TABLE pedidos ADD COLUMN {col_name} {col_type} DEFAULT {default_val}")
        except sqlite3.OperationalError:
            pass
    
    colunas_empregados = [
        ('cargo', 'TEXT', "'Atendente'"), ('salario', 'REAL', "1800.00"), 
        ('horario', 'TEXT', "'Integral'"), ('nivel_acesso', 'TEXT', "'COMUM'")
    ]
    for col_name, col_type, default_val in colunas_empregados:
        try:
            c.execute(f"ALTER TABLE empregados ADD COLUMN {col_name} {col_type} DEFAULT {default_val}")
        except sqlite3.OperationalError:
            pass 
    conn.commit()
    conn.close()


def formatar_cpf(event, entry_widget):
    """Formata o CPF no padrão 123.456.789-00 enquanto o usuário digita."""
    
    current_text = entry_widget.get().replace('.', '').replace('-', '')

    if not current_text.isdigit():
        new_text = "".join(filter(str.isdigit, current_text))
    else:
        new_text = current_text

    new_text = new_text[:11]

    formatted_text = ''
    if len(new_text) > 9:
        formatted_text = f"{new_text[:3]}.{new_text[3:6]}.{new_text[6:9]}-{new_text[9:]}"
    elif len(new_text) > 6:
        formatted_text = f"{new_text[:3]}.{new_text[3:6]}.{new_text[6:]}"
    elif len(new_text) > 3:
        formatted_text = f"{new_text[:3]}.{new_text[3:]}"
    else:
        formatted_text = new_text

    entry_widget.delete(0, tk.END)
    entry_widget.insert(0, formatted_text)
    

class PlaceholderEntry(ttk.Entry):
    def __init__(self, master=None, placeholder="PLACEHOLDER", color='grey', **kw):
        super().__init__(master, **kw)
        self.placeholder = placeholder
        self.placeholder_color = color
        self.default_fg_color = self['foreground'] if self['foreground'] else 'black'

        self.bind("<FocusIn>", self.foc_in)
        self.bind("<FocusOut>", self.foc_out)

        self.put_placeholder()

    def put_placeholder(self):
        self.insert(0, self.placeholder)
        self['foreground'] = self.placeholder_color
        self.placeholder_set = True

    def foc_in(self, *args):
        if self.placeholder_set:
            self.delete('0', 'end')
            self['foreground'] = self.default_fg_color
            self.placeholder_set = False

    def foc_out(self, *args):
        if not self.get():
            self.put_placeholder()
        else:
            self.placeholder_set = False

class LoginApp:
    def __init__(self, master):
        self.master = master
        master.title("Login de Empregado")
        master.geometry("350x250")
        
        frame = ttk.Frame(master, padding="15")
        frame.pack(expand=True, fill='both')

        ttk.Label(frame, text="Usuário:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        self.user_entry = PlaceholderEntry(frame, placeholder="Nome de usuário")
        self.user_entry.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Senha:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        self.pass_entry = PlaceholderEntry(frame, placeholder="Sua senha", show="*")
        self.pass_entry.grid(row=1, column=1, pady=5)

        ttk.Button(frame, text="Login", command=self.fazer_login).grid(row=2, column=0, columnspan=2, pady=15, sticky='ew')
        ttk.Button(frame, text="Cadastrar Novo Empregado", command=self.abrir_cadastro).grid(row=3, column=0, columnspan=2, sticky='ew')

    def fazer_login(self):
        usuario = self.user_entry.get().strip() if not self.user_entry.placeholder_set else ''
        senha = self.pass_entry.get() if not self.pass_entry.placeholder_set else ''
        
        conn = conectar()
        cursor = conn.execute("SELECT nome, nivel_acesso FROM empregados WHERE usuario = ? AND senha = ?", (usuario, senha))
        empregado = cursor.fetchone()
        conn.close()

        if empregado:
            nome_empregado = empregado[0]
            nivel_acesso = empregado[1]
            messagebox.showinfo("Sucesso", f"Bem-vindo(a), {nome_empregado}!")
            self.master.destroy() 
            self.abrir_app_principal(nome_empregado, nivel_acesso)
        else:
            messagebox.showerror("Erro de Login", "Usuário ou senha inválidos.")

    def abrir_cadastro(self):
        cadastro_window = tk.Toplevel(self.master)
        CadastroEmpregado(cadastro_window)

    def abrir_app_principal(self, nome_empregado, nivel_acesso):
        root = tk.Tk()
        LavanderiaApp(root, nome_empregado, nivel_acesso)
        root.mainloop()


class CadastroEmpregado:
    def __init__(self, master):
        self.master = master
        master.title("Cadastro de Empregado")
        master.geometry("400x450")
        
        frame = ttk.Frame(master, padding="15")
        frame.pack(expand=True, fill='both')
        
        self.cargo_var = tk.StringVar(value=CARGOS[0])
        self.salario_var = tk.StringVar(value=f"{SALARIO_BASE['Atendente']:.2f}")
        self.horario_var = tk.StringVar(value=HORARIOS[0])
        self.acesso_var = tk.StringVar(value='COMUM')

        ttk.Label(frame, text="Nome Completo:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        self.nome_entry = PlaceholderEntry(frame, placeholder="Nome do empregado")
        self.nome_entry.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Usuário (Login):", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        self.user_entry = PlaceholderEntry(frame, placeholder="ex: user.lavanderia")
        self.user_entry.grid(row=1, column=1, pady=5)

        ttk.Label(frame, text="Senha:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky='w', pady=5)
        self.pass_entry = ttk.Entry(frame, show="*")
        self.pass_entry.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Repetir Senha:", font=('Arial', 10, 'bold')).grid(row=3, column=0, sticky='w', pady=5)
        self.pass_confirm_entry = ttk.Entry(frame, show="*")
        self.pass_confirm_entry.grid(row=3, column=1, pady=5)

        ttk.Label(frame, text="Cargo:", font=('Arial', 10, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
        ttk.Combobox(frame, textvariable=self.cargo_var, values=CARGOS, state='readonly').grid(row=4, column=1, pady=5)

        ttk.Label(frame, text="Horário:", font=('Arial', 10, 'bold')).grid(row=5, column=0, sticky='w', pady=5)
        ttk.Combobox(frame, textvariable=self.horario_var, values=HORARIOS, state='readonly').grid(row=5, column=1, pady=5)

        ttk.Label(frame, text="Nível (ADMIN/COMUM):", font=('Arial', 10, 'bold')).grid(row=6, column=0, sticky='w', pady=5)
        ttk.Combobox(frame, textvariable=self.acesso_var, values=['COMUM', 'ADMIN'], state='readonly').grid(row=6, column=1, pady=5)


        ttk.Button(frame, text="Registrar Empregado", command=self.registrar_empregado).grid(row=7, column=0, columnspan=2, pady=20, sticky='ew')
        
    def registrar_empregado(self):
        nome = self.nome_entry.get().strip()
        usuario = self.user_entry.get().strip()
        senha = self.pass_entry.get()
        confirm_senha = self.pass_confirm_entry.get()
        cargo = self.cargo_var.get()
        horario = self.horario_var.get()
        nivel_acesso = self.acesso_var.get()

        if senha != confirm_senha:
            messagebox.showerror("Erro", "As senhas não coincidem.")
            return

        salario = SALARIO_BASE.get(cargo, 0.00)

        conn = conectar()
        try:
            conn.execute("INSERT INTO empregados (nome, usuario, senha, cargo, salario, horario, nivel_acesso) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (nome, usuario, senha, cargo, salario, horario, nivel_acesso))
            conn.commit()
            messagebox.showinfo("Sucesso", f"Empregado **{nome}** cadastrado como {cargo} (Acesso: {nivel_acesso})!")
            self.master.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", "Nome de usuário já existe.")
        except Exception as e:
            messagebox.showerror("Erro no BD", f"Não foi possível registrar o empregado:\n{e}")
        finally:
            conn.close()
            
class LavanderiaApp:
    def __init__(self, master, nome_empregado, nivel_acesso):
        self.master = master
        self.nome_empregado = nome_empregado
        self.nivel_acesso = nivel_acesso
        master.title(f"🧺 Sistema da Lavanderia - Logado como: {nome_empregado} ({nivel_acesso})")
        master.geometry("900x650")
        
        self.pedido_consultado = None

        self.notebook = ttk.Notebook(master)
        self.notebook.pack(pady=10, padx=10, expand=True, fill='both')

        self.aba_novo = ttk.Frame(self.notebook)
        self.aba_edredom = ttk.Frame(self.notebook)
        self.aba_multiplo = ttk.Frame(self.notebook) 
        self.aba_listar = ttk.Frame(self.notebook)
        self.aba_status = ttk.Frame(self.notebook)
        self.aba_relatorio = ttk.Frame(self.notebook)
        self.aba_gerenciar = ttk.Frame(self.notebook)

        self.notebook.add(self.aba_novo, text="🧺 Lavagem por Peso")
        self.notebook.add(self.aba_edredom, text="🛏️ Edredons")
        self.notebook.add(self.aba_multiplo, text="➕ Pedido Múltiplo")
        self.notebook.add(self.aba_listar, text="🔎 Listar/Buscar")
        self.notebook.add(self.aba_status, text="🔄 Atualizar Status")
        self.notebook.add(self.aba_relatorio, text="💰 Relatório")
        
        if self.nivel_acesso == 'ADMIN':
            self.notebook.add(self.aba_gerenciar, text="👑 Gerenciar Empregados")
            self.criar_aba_gerenciar()


        self.criar_aba_novo()
        self.criar_aba_edredom()
        self.criar_aba_multiplo() 
        self.criar_aba_listar()
        self.criar_aba_status()
        self.criar_aba_relatorio()
        
        ttk.Button(master, text="🚪 Logout", command=self.fazer_logout).place(relx=1.0, rely=0, anchor='ne', x=-10, y=10)
        
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)
        
    def fazer_logout(self):
        """Destrói a janela principal e reabre a tela de Login."""
        self.master.destroy()
        root = tk.Tk()
        LoginApp(root)
        root.mainloop()

    def on_tab_change(self, event):
        selected_tab_index = self.notebook.index(self.notebook.select())
        
        gerenciar_index = self.notebook.index(self.aba_gerenciar) if self.nivel_acesso == 'ADMIN' and self.aba_gerenciar.winfo_exists() else -1 

        if selected_tab_index == 3:
            self.atualizar_tabela_pedidos()
        elif selected_tab_index == 5:
            self.atualizar_relatorio()
        elif selected_tab_index == gerenciar_index:
            self.atualizar_tabela_empregados()


    def get_servico_string(self, p):
        COLUNAS_ESPERADAS = 10
        if len(p) < COLUNAS_ESPERADAS:
             p = list(p) + [None] * (COLUNAS_ESPERADAS - len(p))
             
        tipo_servico = p[7] if p[7] else 'PESO' 
        detalhes_original = p[8] if p[8] else "Não especificado"
        
        if tipo_servico == 'PESO':
            categoria = next((k for k, v in PRECOS_PESO.items() if v == p[5]), 'Lavagem por Peso')
            passar_str = " + Passar" if p[3] == 1 else ""
            categoria_limpa = categoria.split('(')[0].strip()
            return f"[{categoria_limpa}{passar_str}] - {detalhes_original}"
        
        elif 'EDREDOM' in str(tipo_servico):
            qtd = str(tipo_servico).split('_')[-1]
            if qtd.isdigit():
                 return f"[{qtd} Edredon(s)] - {detalhes_original}"
            else:
                 return f"[Edredom (Qtd Desconhecida)] - {detalhes_original}"
            
        return f"[{tipo_servico}] - {detalhes_original}"

    def criar_aba_novo(self):
        frame = ttk.Frame(self.aba_novo, padding="20")
        frame.pack(expand=True, fill='both')

        self.cliente_peso_var = tk.StringVar()
        self.cpf_peso_var = tk.StringVar()
        self.passar_peso_var = tk.BooleanVar()
        self.categoria_peso_var = tk.StringVar()
        self.detalhes_peso_var = tk.StringVar()

        ttk.Label(frame, text="Nome do Cliente:", font=('Arial', 11, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        PlaceholderEntry(frame, textvariable=self.cliente_peso_var, placeholder="Nome completo", width=40).grid(row=0, column=1, sticky='w', pady=5)
        
        ttk.Label(frame, text="CPF (fictício):", font=('Arial', 11, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        cpf_entry = PlaceholderEntry(frame, textvariable=self.cpf_peso_var, placeholder="000.000.000-00", width=40)
        cpf_entry.grid(row=1, column=1, sticky='w', pady=5)
        cpf_entry.bind('<KeyRelease>', partial(formatar_cpf, entry_widget=cpf_entry)) 
        
        ttk.Label(frame, text="Categoria de Peso:", font=('Arial', 11, 'bold')).grid(row=2, column=0, sticky='w', pady=5)
        categorias = list(PRECOS_PESO.keys())
        self.categoria_peso_var.set(categorias[0])
        combobox_peso = ttk.Combobox(frame, textvariable=self.categoria_peso_var, values=categorias, state='readonly', width=37)
        combobox_peso.grid(row=2, column=1, sticky='w', pady=5)

        ttk.Checkbutton(frame, text="Deseja passar roupa? (Custo Adicional)", variable=self.passar_peso_var).grid(row=3, column=0, columnspan=2, sticky='w', pady=10)
        
        ttk.Label(frame, text="Detalhes do Serviço:", font=('Arial', 11, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
        PlaceholderEntry(frame, textvariable=self.detalhes_peso_var, placeholder="Ex: Roupas brancas", width=40).grid(row=4, column=1, sticky='w', pady=5)

        ttk.Button(frame, text="Registrar Pedido por Peso", command=self.registrar_pedido_peso).grid(row=5, column=0, columnspan=2, pady=20)

    def registrar_pedido_peso(self):
        nome = self.cliente_peso_var.get().strip()
        cpf_input = self.cpf_peso_var.get().strip().replace('.', '').replace('-', '') 
        passar = self.passar_peso_var.get()
        categoria = self.categoria_peso_var.get()
        detalhes = self.detalhes_peso_var.get().strip()
        
        if not nome:
            messagebox.showerror("Erro", "Nome do Cliente não pode ser vazio.")
            return

        cpf_a_salvar = cpf_input if cpf_input else 'N/D'
        valor = PRECOS_PESO.get(categoria)
        data = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        conn = conectar()
        try:
            conn.execute("INSERT INTO pedidos (cliente, cpf, passar, status, valor, data, tipo, detalhes_servico, empregado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (nome, cpf_a_salvar, 1 if passar else 0, 'LAVANDO', valor, data, 'PESO', detalhes, self.nome_empregado))
            conn.execute("INSERT INTO log_servicos (empregado, valor, data) VALUES (?, ?, ?)",
                         (self.nome_empregado, valor, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
            messagebox.showinfo("Sucesso", f"Pedido de **{nome}** ({categoria}) registrado por R$ {valor:.2f}!")
            
            self.cliente_peso_var.set("")
            self.cpf_peso_var.set("")
            self.passar_peso_var.set(False)
            self.detalhes_peso_var.set("")

        except Exception as e:
            messagebox.showerror("Erro no BD", f"Não foi possível registrar o pedido:\n{e}")
        finally:
            conn.close()


    def criar_aba_edredom(self):
        frame = ttk.Frame(self.aba_edredom, padding="20")
        frame.pack(expand=True, fill='both')
        
        self.cliente_edredom_var = tk.StringVar()
        self.cpf_edredom_var = tk.StringVar()
        self.qtd_edredom_var = tk.IntVar(value=1)
        self.detalhes_edredom_var = tk.StringVar()

        ttk.Label(frame, text="Nome do Cliente:", font=('Arial', 11, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        PlaceholderEntry(frame, textvariable=self.cliente_edredom_var, placeholder="Nome completo", width=40).grid(row=0, column=1, sticky='w', pady=5)
        
        ttk.Label(frame, text="CPF (fictício):", font=('Arial', 11, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        cpf_entry = PlaceholderEntry(frame, textvariable=self.cpf_edredom_var, placeholder="000.000.000-00", width=40)
        cpf_entry.grid(row=1, column=1, sticky='w', pady=5)
        cpf_entry.bind('<KeyRelease>', partial(formatar_cpf, entry_widget=cpf_entry)) # Máscara CPF
        
        ttk.Label(frame, text="Quantidade de Edredons (Máx 4):", font=('Arial', 11, 'bold')).grid(row=2, column=0, sticky='w', pady=5)

        quantidades = list(PRECOS_EDREDOM.keys())
        combobox_qtd = ttk.Combobox(frame, textvariable=self.qtd_edredom_var, values=quantidades, state='readonly', width=37)
        combobox_qtd.grid(row=2, column=1, sticky='w', pady=5)
        
        self.preco_edredom_var = tk.StringVar(value=f"R$ {PRECOS_EDREDOM[1]:.2f}")
        combobox_qtd.bind("<<ComboboxSelected>>", self.atualizar_preco_edredom)

        ttk.Label(frame, text="Preço Total:", font=('Arial', 11, 'bold')).grid(row=3, column=0, sticky='w', pady=5)
        ttk.Label(frame, textvariable=self.preco_edredom_var, font=('Arial', 11)).grid(row=3, column=1, sticky='w', pady=5)
        
        ttk.Label(frame, text="Detalhes do Serviço:", font=('Arial', 11, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
        PlaceholderEntry(frame, textvariable=self.detalhes_edredom_var, placeholder="Ex: 2 edredons queen", width=40).grid(row=4, column=1, sticky='w', pady=5)

        ttk.Button(frame, text="Registrar Pedido de Edredom", command=self.registrar_pedido_edredom).grid(row=5, column=0, columnspan=2, pady=20)
    
    def atualizar_preco_edredom(self, event=None):
        try:
            qtd = self.qtd_edredom_var.get()
            valor = PRECOS_EDREDOM.get(qtd, 0.00)
            self.preco_edredom_var.set(f"R$ {valor:.2f}")
        except:
            self.preco_edredom_var.set("Erro no Cálculo")
            
    def registrar_pedido_edredom(self):
        nome = self.cliente_edredom_var.get().strip()
        cpf_input = self.cpf_edredom_var.get().strip().replace('.', '').replace('-', '') # Limpa CPF
        qtd = self.qtd_edredom_var.get()
        detalhes = self.detalhes_edredom_var.get().strip()
        
        if not nome:
            messagebox.showerror("Erro", "Nome do Cliente não pode ser vazio.")
            return
        if qtd not in PRECOS_EDREDOM:
            messagebox.showerror("Erro", "Quantidade de edredons inválida.")
            return

        cpf_a_salvar = cpf_input if cpf_input else 'N/D'
        valor = PRECOS_EDREDOM[qtd]
        data = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        conn = conectar()
        try:
            conn.execute("INSERT INTO pedidos (cliente, cpf, passar, status, valor, data, tipo, detalhes_servico, empregado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (nome, cpf_a_salvar, 0, 'LAVANDO', valor, data, f'EDREDOM_{qtd}', detalhes, self.nome_empregado))
            conn.execute("INSERT INTO log_servicos (empregado, valor, data) VALUES (?, ?, ?)",
                         (self.nome_empregado, valor, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
            messagebox.showinfo("Sucesso", f"Pedido de **{nome}** ({qtd} Edredons) registrado por R$ {valor:.2f}!")
            
            self.cliente_edredom_var.set("")
            self.cpf_edredom_var.set("")
            self.qtd_edredom_var.set(1)
            self.detalhes_edredom_var.set("")
            self.atualizar_preco_edredom()

        except Exception as e:
            messagebox.showerror("Erro no BD", f"Não foi possível registrar o pedido:\n{e}")
        finally:
            conn.close()
            
    def criar_aba_multiplo(self):
        frame = ttk.Frame(self.aba_multiplo, padding="20")
        frame.pack(expand=True, fill='both')

        self.cliente_multi_var = tk.StringVar()
        self.cpf_multi_var = tk.StringVar()
        self.passar_multi_var = tk.BooleanVar()
        self.categoria_multi_var = tk.StringVar(value=list(PRECOS_PESO.keys())[0])
        self.qtd_edredom_multi_var = tk.IntVar(value=0)
        self.detalhes_multi_var = tk.StringVar()
        
        ttk.Label(frame, text="Cliente e CPF", font=('Arial', 12, 'bold')).grid(row=0, column=0, columnspan=2, sticky='w', pady=5)
        
        ttk.Label(frame, text="Nome do Cliente:", font=('Arial', 10)).grid(row=1, column=0, sticky='w', pady=3)
        PlaceholderEntry(frame, textvariable=self.cliente_multi_var, placeholder="Nome completo", width=30).grid(row=1, column=1, sticky='w', pady=3, padx=5)
        
        ttk.Label(frame, text="CPF (fictício):", font=('Arial', 10)).grid(row=2, column=0, sticky='w', pady=3)
        cpf_entry = PlaceholderEntry(frame, textvariable=self.cpf_multi_var, placeholder="000.000.000-00", width=30)
        cpf_entry.grid(row=2, column=1, sticky='w', pady=3, padx=5)
        cpf_entry.bind('<KeyRelease>', partial(formatar_cpf, entry_widget=cpf_entry))
        
        ttk.Separator(frame, orient='horizontal').grid(row=3, column=0, columnspan=2, sticky='ew', pady=10)

        ttk.Label(frame, text="1. Lavagem por Peso", font=('Arial', 11, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
        ttk.Label(frame, text="Categoria:", font=('Arial', 10)).grid(row=5, column=0, sticky='w', pady=3)
        ttk.Combobox(frame, textvariable=self.categoria_multi_var, values=list(PRECOS_PESO.keys()), state='readonly', width=27).grid(row=5, column=1, sticky='w', pady=3, padx=5)
        ttk.Checkbutton(frame, text="Incluir Passar Roupa", variable=self.passar_multi_var).grid(row=6, column=0, columnspan=2, sticky='w', pady=3)

        ttk.Separator(frame, orient='horizontal').grid(row=7, column=0, columnspan=2, sticky='ew', pady=10)

        ttk.Label(frame, text="2. Edredons", font=('Arial', 11, 'bold')).grid(row=8, column=0, sticky='w', pady=5)
        ttk.Label(frame, text="Quantidade (0 a 4):", font=('Arial', 10)).grid(row=9, column=0, sticky='w', pady=3)
        ttk.Combobox(frame, textvariable=self.qtd_edredom_multi_var, values=list(range(5)), state='readonly', width=27).grid(row=9, column=1, sticky='w', pady=3, padx=5)
        
        ttk.Separator(frame, orient='horizontal').grid(row=10, column=0, columnspan=2, sticky='ew', pady=10)

        ttk.Label(frame, text="Detalhes Gerais:", font=('Arial', 11, 'bold')).grid(row=11, column=0, sticky='w', pady=5)
        PlaceholderEntry(frame, textvariable=self.detalhes_multi_var, placeholder="Lista de peças ou observações", width=30).grid(row=11, column=1, sticky='w', pady=5, padx=5)
        
        ttk.Button(frame, text="REGISTRAR PEDIDOS MÚLTIPLOS", command=self.registrar_pedido_multiplo).grid(row=12, column=0, columnspan=2, pady=20, sticky='ew')
        
    def registrar_pedido_multiplo(self):
        nome = self.cliente_multi_var.get().strip()
        cpf_input = self.cpf_multi_var.get().strip().replace('.', '').replace('-', '')
        passar = self.passar_multi_var.get()
        categoria_peso = self.categoria_multi_var.get()
        qtd_edredom = self.qtd_edredom_multi_var.get()
        detalhes = self.detalhes_multi_var.get().strip()

        if not nome:
            messagebox.showerror("Erro", "Nome do Cliente não pode ser vazio.")
            return

        cpf_a_salvar = cpf_input if cpf_input else 'N/D'
        pedidos_a_salvar = []
        total_ganho = 0
        
        if categoria_peso in PRECOS_PESO:
            valor_peso = PRECOS_PESO[categoria_peso]
            pedidos_a_salvar.append({
                'nome': nome, 'cpf': cpf_a_salvar, 'passar': passar, 
                'valor': valor_peso, 'tipo': 'PESO', 'detalhes': detalhes,
            })
            total_ganho += valor_peso

        if qtd_edredom > 0:
            valor_edredom = PRECOS_EDREDOM.get(qtd_edredom, 0.00)
            pedidos_a_salvar.append({
                'nome': nome, 'cpf': cpf_a_salvar, 'passar': False, 
                'valor': valor_edredom, 'tipo': f'EDREDOM_{qtd_edredom}', 'detalhes': detalhes,
            })
            total_ganho += valor_edredom

        if not pedidos_a_salvar:
             messagebox.showwarning("Aviso", "Nenhum serviço válido para registrar.")
             return

        conn = conectar()
        data_hora = datetime.now().strftime("%Y-%m-%d %H:%M")
        data_log = datetime.now().strftime("%Y-%m-%d")

        try:
            for p in pedidos_a_salvar:
                conn.execute("INSERT INTO pedidos (cliente, cpf, passar, status, valor, data, tipo, detalhes_servico, empregado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (p['nome'], p['cpf'], 1 if p['passar'] else 0, 'LAVANDO', p['valor'], data_hora, p['tipo'], p['detalhes'], self.nome_empregado))
                
                conn.execute("INSERT INTO log_servicos (empregado, valor, data) VALUES (?, ?, ?)",
                             (self.nome_empregado, p['valor'], data_log))
            
            conn.commit()
            messagebox.showinfo("Sucesso", f"Pedidos múltiplos de **{nome}** registrados com sucesso!\nTotal: R$ {total_ganho:.2f}")
            self.cliente_multi_var.set("")
            self.cpf_multi_var.set("")
            self.passar_multi_var.set(False)
            self.qtd_edredom_multi_var.set(0)
            self.detalhes_multi_var.set("")

        except Exception as e:
            messagebox.showerror("Erro no BD", f"Não foi possível registrar o pedido:\n{e}")
        finally:
            conn.close()

    def criar_aba_listar(self):
        frame = ttk.Frame(self.aba_listar, padding="10")
        frame.pack(expand=True, fill='both')
        
        busca_frame = ttk.Frame(frame)
        busca_frame.pack(fill='x', pady=5)
        
        self.busca_var = tk.StringVar()
        ttk.Label(busca_frame, text="Filtrar por Cliente/CPF:").pack(side='left', padx=5)
        PlaceholderEntry(busca_frame, textvariable=self.busca_var, placeholder="Nome ou CPF", width=50).pack(side='left', padx=5, expand=True, fill='x')
        ttk.Button(busca_frame, text="Buscar", command=self.atualizar_tabela_pedidos).pack(side='left', padx=5)
        ttk.Button(busca_frame, text="Limpar", command=partial(self.busca_var.set, '')).pack(side='left', padx=5)


        self.tree = ttk.Treeview(frame, columns=('ID', 'Cliente', 'CPF', 'Detalhes', 'Status', 'Valor', 'Empregado'), show='headings')
        self.tree.heading('ID', text='ID', anchor='w')
        self.tree.heading('Cliente', text='Cliente', anchor='w')
        self.tree.heading('CPF', text='CPF', anchor='w')
        self.tree.heading('Detalhes', text='Serviço/Detalhes', anchor='w')
        self.tree.heading('Status', text='Status', anchor='w')
        self.tree.heading('Valor', text='Valor (R$)', anchor='e')
        self.tree.heading('Empregado', text='Empregado', anchor='w') 

        self.tree.column('ID', width=30, anchor='w')
        self.tree.column('Cliente', width=120, anchor='w')
        self.tree.column('CPF', width=90, anchor='w')
        self.tree.column('Detalhes', width=200, anchor='w')
        self.tree.column('Status', width=80, anchor='w')
        self.tree.column('Valor', width=70, anchor='e')
        self.tree.column('Empregado', width=90, anchor='w')

        self.tree.pack(expand=True, fill='both')
        
        vsb = ttk.Scrollbar(self.tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side='right', fill='y')
        
        excluir_frame = ttk.Frame(frame)
        excluir_frame.pack(fill='x', pady=10)
        ttk.Button(excluir_frame, text="Excluir Pedido Selecionado", command=self.excluir_pedido).pack(side='right', padx=5)

        self.atualizar_tabela_pedidos() 
    
    def excluir_pedido(self):
        selected_item = self.tree.focus()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione um pedido para excluir.")
            return
            
        valores = self.tree.item(selected_item, 'values')
        pedido_id = valores[0]
        cliente_nome = valores[1]
        
        confirm = messagebox.askyesno(
            "Confirmação de Exclusão", 
            f"Tem certeza que deseja EXCLUIR o pedido ID {pedido_id} do cliente {cliente_nome}?\nEsta ação não pode ser desfeita."
        )
        
        if confirm:
            conn = conectar()
            try:
                conn.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))
                conn.commit()
                messagebox.showinfo("Sucesso", f"Pedido ID {pedido_id} excluído com sucesso.")
                self.atualizar_tabela_pedidos()
            except Exception as e:
                messagebox.showerror("Erro no BD", f"Não foi possível excluir o pedido:\n{e}")
            finally:
                conn.close()

    def atualizar_tabela_pedidos(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        
        busca = self.busca_var.get().strip()
        conn = conectar()
        pedidos = []
        try:
            if busca:
                cursor = conn.execute("SELECT * FROM pedidos WHERE cliente LIKE ? OR cpf LIKE ? ORDER BY id DESC", (f'%{busca}%', f'%{busca}%'))
            else:
                cursor = conn.execute("SELECT * FROM pedidos ORDER BY id DESC") 
            pedidos = cursor.fetchall()
        finally:
            conn.close()

        COLUNAS_ESPERADAS = 10

        for p in pedidos:
            if len(p) < COLUNAS_ESPERADAS:
                 p = list(p) + [None] * (COLUNAS_ESPERADAS - len(p))
            
            try:
                valor_numerico = float(p[5]) if p[5] else 0.00
                valor_formatado = f"{valor_numerico:.2f}".replace('.', ',') 
            except (ValueError, TypeError):
                valor_formatado = "Erro/Inválido"
            
            detalhes_combinados = self.get_servico_string(p)
            empregado = p[9] if p[9] else "SISTEMA" 
            
            cpf_str = str(p[2]).strip() if p[2] is not None else ""
            cpf = cpf_str if cpf_str else "N/D"
            status = str(p[4]).strip() if p[4] is not None else "N/D"
            
            tag = 'concluido' if status == 'CONCLUIDO' else 'pendente' 
            
            self.tree.insert('', 'end', 
                             values=(p[0],
                                     p[1],
                                     cpf,
                                     detalhes_combinados,
                                     status,
                                     valor_formatado,
                                     empregado
                                    ), 
                             tags=(tag,))

        self.tree.tag_configure('concluido', background='#d4edda', foreground='#155724')
        self.tree.tag_configure('pendente', background='#f8d7da', foreground='#721c24')
        
    def criar_aba_status(self):
        frame = ttk.Frame(self.aba_status, padding="10")
        frame.pack(expand=True, fill='both')
        
        self.id_status_var = tk.StringVar()
        self.status_atual_var = tk.StringVar(value="Nenhum pedido selecionado.")

        ttk.Label(frame, text="ID do Pedido:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        PlaceholderEntry(frame, textvariable=self.id_status_var, placeholder="23", width=20).grid(row=0, column=1, sticky='w', pady=5, padx=5)
        ttk.Button(frame, text="Consultar", command=self.consultar_pedido_status).grid(row=0, column=2, sticky='w', pady=5)

        ttk.Label(frame, text="Status Atual:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=10)
        ttk.Label(frame, textvariable=self.status_atual_var, font=('Arial', 10)).grid(row=1, column=1, columnspan=2, sticky='w', pady=10)

        ttk.Separator(frame, orient='horizontal').grid(row=2, column=0, columnspan=3, sticky='ew', pady=10)

        ttk.Label(frame, text="Novo Status:", font=('Arial', 12, 'bold')).grid(row=3, column=0, columnspan=3, sticky='w', pady=10)
        
        self.novo_status_var = tk.StringVar(value='SECANDO')
        
        ttk.Radiobutton(frame, text="SECANDO", variable=self.novo_status_var, value='SECANDO').grid(row=4, column=0, sticky='w', pady=5)
        ttk.Radiobutton(frame, text="PASSANDO", variable=self.novo_status_var, value='PASSANDO').grid(row=4, column=1, sticky='w', pady=5)
        ttk.Radiobutton(frame, text="CONCLUIDO (Gera Nota)", variable=self.novo_status_var, value='CONCLUIDO').grid(row=4, column=2, sticky='w', pady=5)
        
        ttk.Button(frame, text="Atualizar Status", command=self.executar_atualizar_status).grid(row=5, column=0, columnspan=3, pady=20)
        
        self.nota_text = tk.Text(frame, height=10, width=60, state='disabled', bg='#f0f0f0')
        self.nota_text.grid(row=6, column=0, columnspan=3, pady=10)
        
        self.exportar_pdf_btn = ttk.Button(frame, text="Exportar Nota Fiscal (PDF)", command=self.exportar_nota_pdf, state='disabled')
        self.exportar_pdf_btn.grid(row=7, column=0, columnspan=3, pady=10)
    
    def consultar_pedido_status(self):
        id_pedido = self.id_status_var.get().strip()
        if not id_pedido.isdigit():
            self.status_atual_var.set("ID inválido.")
            return

        conn = conectar()
        pedido = None
        try:
            cursor = conn.execute("SELECT * FROM pedidos WHERE id = ?", (id_pedido,))
            pedido = cursor.fetchone()
        finally:
            conn.close()

        self.pedido_consultado = pedido 
        
        if pedido:
            COLUNAS_ESPERADAS = 10
            if len(pedido) < COLUNAS_ESPERADAS:
                 pedido = list(pedido) + [None] * (COLUNAS_ESPERADAS - len(pedido))
            
            servico_tipo = self.get_servico_string(pedido) 
            cpf_cliente = str(pedido[2]).strip() if pedido[2] is not None else "N/D"
            status = str(pedido[4]).strip() if pedido[4] is not None else "N/D"
            self.status_atual_var.set(f"Cliente: {pedido[1]} (CPF: {cpf_cliente}) | Serviço: {servico_tipo} | Status: **{status}**")
        else:
            self.status_atual_var.set("Pedido não encontrado.")
            self.nota_text.config(state='normal')
            self.nota_text.delete('1.0', tk.END)
            self.nota_text.config(state='disabled')
            self.exportar_pdf_btn.config(state='disabled')

    def executar_atualizar_status(self):
        if not hasattr(self, 'pedido_consultado') or not self.pedido_consultado:
            messagebox.showwarning("Aviso", "Consulte um pedido primeiro.")
            return

        id_pedido = self.pedido_consultado[0]
        novo_status = self.novo_status_var.get()

        conn = conectar()
        try:
            conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, id_pedido))
            conn.commit()
            messagebox.showinfo("Sucesso", f"Pedido ID **{id_pedido}** atualizado para **{novo_status}**!")
            
            conn = conectar()
            cursor = conn.execute("SELECT * FROM pedidos WHERE id = ?", (id_pedido,))
            self.pedido_consultado = cursor.fetchone()
            conn.close()
            
            self.consultar_pedido_status() 

            if novo_status == "CONCLUIDO":
                self.emitir_nota(self.pedido_consultado)
            else:
                self.nota_text.config(state='normal')
                self.nota_text.delete('1.0', tk.END)
                self.nota_text.config(state='disabled')
                self.exportar_pdf_btn.config(state='disabled')

        except Exception as e:
            messagebox.showerror("Erro no BD", f"Não foi possível atualizar o status:\n{e}")
        finally:
            conn.close()
            
    def emitir_nota(self, pedido):
        COLUNAS_ESPERADAS = 10
        if len(pedido) < COLUNAS_ESPERADAS:
             pedido = list(pedido) + [None] * (COLUNAS_ESPERADAS - len(pedido))
             
        cliente = pedido[1]
        cpf = str(pedido[2]).strip() if pedido[2] is not None else "N/D"
        
        try:
            valor = float(pedido[5]) if pedido[5] is not None else 0.00
        except (ValueError, TypeError):
            valor = 0.00 

        data_emissao = datetime.now().strftime('%d/%m/%Y %H:%M')
        detalhes = pedido[8] if pedido[8] else "Não especificado"
        empregado = str(pedido[9]).strip() if pedido[9] else "SISTEMA" 
        
        servico_tipo = self.get_servico_string(pedido)
        
        texto_nota = (
            "---CABECALHO---\n"
            "      CUPOM FISCAL     \n"
            "---CABECALHO---\n"
            " Lavanderia LavaAgora\n"
            " R. Dos Alfeneiros, n-4 \n"
            "50.233-333\n"
            "IE:39293242-NO            UF:LON\n"
            f"CLIENTE: {cliente}\n"
            f"CPF:     {cpf}\n"
            f"EMPREGADO: {empregado}\n"
            f"SERVIÇO: {servico_tipo}\n"
            f"DATA:    {data_emissao}\n"
            "---SEPARADOR---\n"
            f"TOTAL A PAGAR: R$ {valor:.2f}\n" 
            "---SEPARADOR---\n"
            "Chave: 3523 1234 5678 9000 \n"
            "Emitida em Simulação.\n"
            "---RODAPE---"
        )
        
        self.nota_text.config(state='normal')
        self.nota_text.delete('1.0', tk.END)
        self.nota_text.insert(tk.END, texto_nota)
        self.nota_text.config(state='disabled')
        
        self.exportar_pdf_btn.config(state='normal')

    def exportar_nota_pdf(self):
        if not hasattr(self, 'pedido_consultado') or not self.pedido_consultado:
            messagebox.showwarning("Aviso", "Consulte e conclua um pedido primeiro.")
            return

        id_pedido = self.pedido_consultado[0]
        cliente = "".join(c for c in self.pedido_consultado[1] if c.isalnum() or c == ' ').strip().replace(' ', '_')
        
        pdf_filename = f"Nota_ID{id_pedido}_{cliente}.pdf"
        
        try:
            c = canvas.Canvas(pdf_filename, pagesize=letter)
            width, height = letter
            y_position = height - 50 

            nota_text_content = self.nota_text.get('1.0', tk.END) 
            lines = [l.strip() for l in nota_text_content.strip().split('\n')]
            
            title_set = False
            c.setFont("Helvetica", 10)
            
            for line in lines:
                
                if line == "---CABECALHO---" and not title_set:
                    c.setFont("Helvetica-Bold", 16)
                    c.drawCentredString(width / 2, y_position, lines[lines.index(line) + 1].strip()) 
                    y_position -= 25
                    c.line(30, y_position, width - 30, y_position)
                    y_position -= 15
                    c.setFont("Helvetica", 10) 
                    title_set = True
                    continue 
                
                if title_set and line == lines[lines.index("---CABECALHO---") + 1].strip():
                    continue

                if line == "---SEPARADOR---":
                    c.line(30, y_position, width - 30, y_position) 
                    y_position -= 15
                    continue
                
                if line in ["---CABECALHO---", "---RODAPE---"]:
                    continue
                
                if y_position < 50:
                    c.showPage()
                    y_position = height - 50
                    c.setFont("Helvetica", 10) 
                
                c.drawString(30, y_position, line.replace('**', ''))
                y_position -= 15

            c.save()
            
            messagebox.showinfo("Sucesso", f"Nota Fiscal exportada com sucesso para:\n**{pdf_filename}**")

            if os.path.exists(pdf_filename):
                try:
                    os.startfile(pdf_filename)
                except AttributeError:
                    pass
                
        except Exception as e:
            messagebox.showerror("Erro ao Exportar PDF", f"Não foi possível exportar a nota:\n{e}")
            
    def criar_aba_gerenciar(self):
        frame = ttk.Frame(self.aba_gerenciar, padding="10")
        frame.pack(expand=True, fill='both')

        tabela_frame = ttk.Frame(frame)
        tabela_frame.pack(fill='both', expand=True, pady=10)

        self.tree_empregados = ttk.Treeview(tabela_frame, columns=('ID', 'Nome', 'Cargo', 'Acesso', 'Salario', 'Horario', 'Servicos', 'Total_Ganho'), show='headings')
        self.tree_empregados.heading('ID', text='ID', anchor='w')
        self.tree_empregados.heading('Nome', text='Nome', anchor='w')
        self.tree_empregados.heading('Cargo', text='Cargo', anchor='w')
        self.tree_empregados.heading('Acesso', text='Acesso', anchor='w')
        self.tree_empregados.heading('Salario', text='Salário (R$)', anchor='e')
        self.tree_empregados.heading('Horario', text='Horário', anchor='w')
        self.tree_empregados.heading('Servicos', text='Peças/Serviços', anchor='e')
        self.tree_empregados.heading('Total_Ganho', text='Total Ganho', anchor='e')

        self.tree_empregados.column('ID', width=30, anchor='w')
        self.tree_empregados.column('Nome', width=120, anchor='w')
        self.tree_empregados.column('Cargo', width=100, anchor='w')
        self.tree_empregados.column('Acesso', width=70, anchor='w')
        self.tree_empregados.column('Salario', width=80, anchor='e')
        self.tree_empregados.column('Horario', width=120, anchor='w')
        self.tree_empregados.column('Servicos', width=80, anchor='e')
        self.tree_empregados.column('Total_Ganho', width=100, anchor='e')

        self.tree_empregados.pack(expand=True, fill='both')

        resumo_frame = ttk.Frame(frame)
        resumo_frame.pack(fill='x', pady=10)

        self.resumo_salarios_var = tk.StringVar()
        self.resumo_total_servicos_var = tk.StringVar()
        
        ttk.Label(resumo_frame, text="Soma dos Salários:", font=('Arial', 10, 'bold')).pack(side='left', padx=5)
        ttk.Label(resumo_frame, textvariable=self.resumo_salarios_var, font=('Arial', 10)).pack(side='left', padx=5)
        
        ttk.Label(resumo_frame, text="Total de Serviços (R$):", font=('Arial', 10, 'bold')).pack(side='left', padx=20)
        ttk.Label(resumo_frame, textvariable=self.resumo_total_servicos_var, font=('Arial', 10)).pack(side='left', padx=5)
        
        botoes_frame = ttk.Frame(frame)
        botoes_frame.pack(fill='x', pady=10)
        ttk.Button(botoes_frame, text="Recarregar Dados", command=self.atualizar_tabela_empregados).pack(side='left', padx=5)
        ttk.Button(botoes_frame, text="Editar Empregado", command=self.abrir_editor_empregado).pack(side='left', padx=5)
        ttk.Button(botoes_frame, text="Excluir Empregado", command=self.excluir_empregado).pack(side='left', padx=5)


    def atualizar_tabela_empregados(self):
        for i in self.tree_empregados.get_children():
            self.tree_empregados.delete(i)
            
        conn = conectar()
        
        log_cursor = conn.execute("SELECT empregado, COUNT(empregado), SUM(valor) FROM log_servicos GROUP BY empregado")
        log_performance = {row[0]: {'servicos': row[1], 'ganho': row[2]} for row in log_cursor.fetchall()}

        empregados_cursor = conn.execute("SELECT id, nome, cargo, salario, horario, nivel_acesso FROM empregados")
        empregados = empregados_cursor.fetchall()
        conn.close()

        total_salarios = 0
        total_ganho_servicos = 0
        
        for e in empregados:
            e_nome = e[1]
            e_salario = float(e[3])
            
            perf = log_performance.get(e_nome, {'servicos': 0, 'ganho': 0.00})
            
            total_salarios += e_salario
            total_ganho_servicos += perf['ganho']

            self.tree_empregados.insert('', 'end', 
                                        values=(e[0], e_nome, e[2], e[5], 
                                                f"{e_salario:.2f}".replace('.', ','), 
                                                e[4], 
                                                perf['servicos'], 
                                                f"{perf['ganho']:.2f}".replace('.', ',')
                                               ))

        self.resumo_salarios_var.set(f"R$ {total_salarios:.2f}".replace('.', ','))
        self.resumo_total_servicos_var.set(f"R$ {total_ganho_servicos:.2f}".replace('.', ','))

    def abrir_editor_empregado(self):
        selected_item = self.tree_empregados.focus()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione um empregado para editar.")
            return
            
        valores = self.tree_empregados.item(selected_item, 'values')
        emp_id = valores[0]

        editor_window = tk.Toplevel(self.master)
        EditorEmpregado(editor_window, emp_id, self.atualizar_tabela_empregados)
        
    def excluir_empregado(self):
        selected_item = self.tree_empregados.focus()
        if not selected_item:
            messagebox.showwarning("Aviso", "Selecione um empregado para excluir.")
            return

        valores = self.tree_empregados.item(selected_item, 'values')
        emp_id = valores[0]
        emp_nome = valores[1]
        emp_acesso = valores[3]
        
        if emp_acesso == 'ADMIN':
            messagebox.showerror("Erro de Permissão", "Você não pode excluir um ADMIN (Requer acesso direto ao BD para segurança).")
            return

        confirm = messagebox.askyesno("Confirmação", f"Deseja realmente EXCLUIR o empregado {emp_nome}?")
        
        if confirm:
            conn = conectar()
            try:
                conn.execute("DELETE FROM empregados WHERE id = ?", (emp_id,))
                conn.commit()
                messagebox.showinfo("Sucesso", f"Empregado {emp_nome} excluído.")
                self.atualizar_tabela_empregados()
            except Exception as e:
                messagebox.showerror("Erro no BD", f"Não foi possível excluir:\n{e}")
            finally:
                conn.close()

    def criar_aba_relatorio(self):
        frame = ttk.Frame(self.aba_relatorio, padding="20")
        frame.pack(expand=True, fill='both')

        self.faturamento_label = ttk.Label(frame, text="💰 Total Faturado: R$ 0.00", font=('Arial', 14, 'bold'), foreground='green')
        self.faturamento_label.pack(anchor='w', pady=10)

        self.pendentes_label = ttk.Label(frame, text="⏳ Pedidos em Andamento: 0", font=('Arial', 14, 'bold'), foreground='orange')
        self.pendentes_label.pack(anchor='w', pady=10)
        
        ttk.Button(frame, text="Recarregar Relatório", command=self.atualizar_relatorio).pack(pady=20)
        
        self.atualizar_relatorio()

    def atualizar_relatorio(self):
        conn = conectar()
        todos = []
        try:
            cursor = conn.execute("SELECT * FROM pedidos")
            todos = cursor.fetchall()
        finally:
            conn.close()
            
        faturamento = 0.0
        pendentes = 0
        COLUNAS_ESPERADAS = 10
        
        for p in todos:
            if len(p) < COLUNAS_ESPERADAS:
                 p = list(p) + [None] * (COLUNAS_ESPERADAS - len(p))
                 
            if str(p[4]).strip() == 'CONCLUIDO':
                 try:
                     faturamento += float(p[5]) if p[5] is not None else 0.0
                 except (ValueError, TypeError):
                     pass 
            
            if str(p[4]).strip() != 'CONCLUIDO':
                 pendentes += 1
        
        self.faturamento_label.config(text=f"💰 Total Faturado (Concluídos): R$ {faturamento:.2f}".replace('.', ','))
        self.pendentes_label.config(text=f"⏳ Pedidos em Andamento: {pendentes}")

class EditorEmpregado:
    def __init__(self, master, emp_id, callback):
        self.master = master
        self.emp_id = emp_id
        self.callback = callback
        master.title("Editar Empregado")
        master.geometry("400x350")

        self.carregar_dados()
        self.criar_interface()

    def carregar_dados(self):
        conn = conectar()
        cursor = conn.execute("SELECT nome, cargo, salario, horario, nivel_acesso FROM empregados WHERE id = ?", (self.emp_id,))
        dados = cursor.fetchone()
        conn.close()
        
        if dados:
            self.nome_atual, self.cargo_atual, self.salario_atual, self.horario_atual, self.acesso_atual = dados
        else:
            messagebox.showerror("Erro", "Empregado não encontrado.")
            self.master.destroy()

    def criar_interface(self):
        frame = ttk.Frame(self.master, padding="15")
        frame.pack(expand=True, fill='both')

        self.cargo_var = tk.StringVar(value=self.cargo_atual)
        self.salario_var = tk.StringVar(value=f"{self.salario_atual:.2f}")
        self.horario_var = tk.StringVar(value=self.horario_atual)
        self.acesso_var = tk.StringVar(value=self.acesso_atual)

        ttk.Label(frame, text=f"Editando: {self.nome_atual}", font=('Arial', 12, 'bold')).grid(row=0, column=0, columnspan=2, sticky='w', pady=10)

        ttk.Label(frame, text="Cargo:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        ttk.Combobox(frame, textvariable=self.cargo_var, values=CARGOS, state='readonly').grid(row=1, column=1, pady=5)

        ttk.Label(frame, text="Salário (R$):", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky='w', pady=5)
        ttk.Entry(frame, textvariable=self.salario_var).grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Horário:", font=('Arial', 10, 'bold')).grid(row=3, column=0, sticky='w', pady=5)
        ttk.Combobox(frame, textvariable=self.horario_var, values=HORARIOS, state='readonly').grid(row=3, column=1, pady=5)

        ttk.Label(frame, text="Nível de Acesso:", font=('Arial', 10, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
        ttk.Combobox(frame, textvariable=self.acesso_var, values=['COMUM', 'ADMIN'], state='readonly').grid(row=4, column=1, pady=5)

        ttk.Button(frame, text="Salvar Alterações", command=self.salvar_alteracoes).grid(row=5, column=0, columnspan=2, pady=20, sticky='ew')

    def salvar_alteracoes(self):
        try:
            novo_salario = float(self.salario_var.get().replace(',', '.'))
        except ValueError:
            messagebox.showerror("Erro", "Salário deve ser um número válido.")
            return

        conn = conectar()
        try:
            conn.execute("UPDATE empregados SET cargo = ?, salario = ?, horario = ?, nivel_acesso = ? WHERE id = ?",
                         (self.cargo_var.get(), novo_salario, self.horario_var.get(), self.acesso_var.get(), self.emp_id))
            conn.commit()
            messagebox.showinfo("Sucesso", f"Dados de {self.nome_atual} atualizados.")
            self.callback() 
            self.master.destroy()
        except Exception as e:
            messagebox.showerror("Erro no BD", f"Não foi possível salvar:\n{e}")
        finally:
            conn.close()


if __name__ == "__main__":
    iniciar_banco()
    login_root = tk.Tk()
    LoginApp(login_root)
    login_root.mainloop()