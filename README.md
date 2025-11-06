# 🧾 RPA GISS ONLINE

Automação desenvolvida em Python para inserção de notas dentro do sistema Giss Online

## 🚀 Funcionalidades

- 🔍 Extração inteligente dos dados das planilhas dos fornecedores
- 📊 Inserção dos dados extraídos dentro da plataforma
- ⚙️ Cadastro dos fornecedores não cadastrados na plataforma

## 🧱 Estrutura do Projeto

- Na pasta `rpa_giss/data` são colocados todos os arquivos que serão lidos pelo Python para que seja feito a inserção dos dados.
- Na pasta `rpa_giss/docs` devem estar todos os documentos importantes para o projeto.
- Na pasta `rpa_giss/logs` serão alocados todos os logs de execução do RPA.

- Na pasta `rpa_giss/src/bot` estão todos os arquivos importantes para a 
execução do RPA. Neles estão as configurações das ações do RPA no portal da Giss, manipulação das planilhas e configuração do driver do Google Chrome. 
- Na pasta `rpa_giss/src/bot/utils` estão os arquivos de logging do RPA e monitoramento de erros. Todas as configurações do Logger e dos erros estão nele.
- O arquivo `rpa_giss/main.py` é o orquestrador da execução do RPA, ele que controla a ordem de execução de cada script, classe e função do RPA.


## ⚙️ Instalação

1. Clone o repositório:
   ```bash
   git clone https://github.com/murilo-hyper/rpa_giss_public.git
   cd rpa_giss_public
2. Crie e ative o ambiene virtual
    ```bash
    python -m venv venv
    .\venv\Scripts\activate       # Windows
    source venv/bin/activate     # Linux/macOS
3. Instale as dependências
    ```bash
    pip install -r requirements.txt

## 📌 Tecnologias
- Python 3.12.10
- Pandas
- Selenium Webdriver
- Unicode
- Time

---
> ### *Desenvolvido por [Murilo Oliveira](https://github.com/murilo-hyper)*