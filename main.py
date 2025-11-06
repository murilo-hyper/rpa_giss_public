import time
from datetime import datetime, timedelta
import os

from src.bot.DriverManager import DriverManager
from src.bot.utils.LoggerManager import LoggerManager
from src.bot.rpa_giss import GissBot
from src.bot.excel_reader import ExcelReader
from src.bot.utils.ErrorDetector import ErrorDetector

def executar_rpa(logger, driver_manager, declaracoes, df, indice_inicio=0, tempo_limite=None):
    """
    Executa o RPA GISS a partir de um índice específico do Excel.
    Reinicia o Chrome quando o tempo limite expira.
    """
    driver = None
    try:
        driver = driver_manager.start_driver()
        bot = GissBot(driver)

        # 1. Login
        logger.info("📝 Iniciando processo de login...")
        if not bot.fazer_login("Senha usuário"):
            logger.error("❌ Falha no login")
            return indice_inicio  # Retorna onde parou

        # 2. Navega para empresa matriz
        logger.info("🏢 Navegando para empresa matriz...")
        if not bot.navegar_p_insercao("CNPJ da empresa Matriz"):
            logger.error("❌ Falha ao acessar empresa matriz")
            return indice_inicio

        logger.info("✅ Empresa matriz acessada com sucesso")

        # Loop de processamento das declarações
        for i in range(indice_inicio, len(declaracoes)):
            declaracao = declaracoes[i]
            
            # 🔍 Detecta modal de erro do portal
            if ErrorDetector.detectar_erro_modal(driver):
                logger.warning("⚠️ Modal de erro detectado no portal. Reiniciando Chrome e retomando execução...")
                return i  # Retorna índice atual para continuar depois

            # Checa se o tempo limite do ciclo foi atingido
            if tempo_limite and datetime.now() >= tempo_limite:
                logger.info("⏰ Tempo limite do ciclo atingido. Reiniciando Chrome...")
                return i  # Retorna índice atual para continuar depois

            logger.info(f"🔄 Preparando formulário para a declaração: {declaracao.cnpj}")
            if not bot._navegar_menu_declaracao():
                resultado = {'sucesso': False, 'motivo': 'Falha ao navegar para o formulário.'}
            elif not bot.selecionar_declaracao_sem_doc():
                resultado = {'sucesso': False, 'motivo': 'Falha ao selecionar checkbox de declaração sem doc.'}
            else:
                resultado = bot.processar_declaracao(declaracao)

            # Atualiza DataFrame e salva resultados imediatamente
            df.loc[declaracao.linha_excel, "sucesso_insercao"] = "Sim" if resultado['sucesso'] else "Não"
            df.loc[declaracao.linha_excel, "motivo_rpa"] = resultado['motivo']
            caminho_excel = r"Caminho do arquivo .xlsx"
            df.to_excel(caminho_excel, index=False)

        return len(declaracoes)  # Finalizou tudo

    except Exception as e:
        logger.error(f"❌ Erro inesperado: {e}")
        return indice_inicio

    finally:
        if driver:
            try:
                logger.info("🔄 Finalizando driver...")
                driver_manager.quit_driver()
            except Exception as e:
                logger.error(f"Erro ao finalizar driver: {e}")


def main():
    os.makedirs("logs", exist_ok=True)
    TEMPO_REINICIO_MINUTOS = 10
    logger = LoggerManager()
    logger.info(f"🚀 Iniciando RPA_GISS com reinício real do Chrome a cada {TEMPO_REINICIO_MINUTOS} minutos")

    # Leitura inicial do Excel
    caminho_excel = r"Caminho do arquivo .xlsx"
    reader = ExcelReader(caminho_excel, layout="layout1", dry_run=False)
    df, declaracoes = reader.ler()
    if "sucesso_insercao" not in df.columns:
        df["sucesso_insercao"] = "Não Processado"
        df["motivo_rpa"] = ""

    driver_manager = DriverManager()
    indice_atual = 0  # Ponto de partida

    while indice_atual < len(declaracoes):
        inicio_ciclo = datetime.now()
        tempo_limite = inicio_ciclo + timedelta(minutes=TEMPO_REINICIO_MINUTOS)
        logger.info(f"🔁 Novo ciclo iniciado às {inicio_ciclo.strftime('%H:%M:%S')}")

        # Executa RPA até atingir tempo limite ou processar todas declarações
        indice_atual = executar_rpa(logger, driver_manager, declaracoes, df, indice_atual, tempo_limite)

        fim_ciclo = datetime.now()
        duracao = fim_ciclo - inicio_ciclo
        logger.info(f"✅ Ciclo finalizado em {duracao}. Próximo reinício do Chrome em {TEMPO_REINICIO_MINUTOS} minutos.")

        # Cria novo logger para próximo ciclo
        logger = LoggerManager()
        logger.info("🔁 Iniciando novo log de ciclo após reinício do Chrome")

    logger.info("🎉 Todas as declarações processadas. RPA concluído.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⏸️ Execução interrompida pelo usuário.")
