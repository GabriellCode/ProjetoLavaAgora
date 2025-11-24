# 🧺 Sistema de Gerenciamento de Lavanderia (Desktop)

Este é um sistema de gerenciamento de lavanderia construído em Python com Tkinter para a interface gráfica. O sistema inclui autenticação de empregados, registro de pedidos complexos (por peso e unidade), controle de status, gerenciamento de funcionários e exportação de notas fiscais (NFC-e simulada) para PDF.

## ✨ Funcionalidades Principais

* **Autenticação:** Login e cadastro de empregados com diferentes níveis de acesso (`COMUM` e `ADMIN`).
* **Controle de Pedidos:** Registro de pedidos por peso, por unidade (edredons) e pedidos múltiplos.
* **Máscara de CPF:** Validação e formatação automática do CPF no padrão `000.000.000-00`.
* **Gerenciamento ADMIN:** Edição de cargos, horários e salários de empregados.
* **Relatórios:** Visualização do faturamento total, pedidos pendentes e relatórios de performance de empregados.
* **Exportação:** Emissão de nota fiscal para PDF.

## ⚙️ Configuração e Execução

### 1. Pré-requisitos

Você deve ter o Python 3.x instalado.

### 2. Instalação de Dependências

Instale as bibliotecas necessárias usando o arquivo `requirements.txt`:

```bash
pip install -r requirements.txt