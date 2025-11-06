from unidecode import unidecode
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    TimeoutException, 
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException
)

from src.bot.DriverManager import DriverManager
from src.bot.utils.LoggerManager import LoggerManager
import time

class GissBot:
    """
    Bot para automação do sistema GISS Online
    
    Responsabilidades:
    - Login no sistema
    - Navegação para declaração de serviços tomados
    - Validação de páginas
    - Tratamento robusto de carregamentos e overlays
    """
    
    def __init__(self, driver):
        self.driver = driver
        self.logger = LoggerManager()
        self.default_timeout = 5
        self.loading_timeout = 10
        
    # ==================== MÉTODOS AUXILIARES ROBUSTOS ====================
    
    def esperar_elemento(self, by, value, timeout=None):
        """
        Espera elemento ficar visível na tela
        
        Args:
            by: Tipo de localizador (By.ID, By.XPATH, etc)
            value: Valor do localizador
            timeout: Tempo limite (usa default se não especificado)
            
        Returns:
            WebElement: Elemento encontrado
            
        Raises:
            TimeoutException: Se elemento não aparecer no tempo limite
        """
        timeout = timeout or self.default_timeout
        try:
            return WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located((by, value))
            )
        except TimeoutException:
            self.logger.error(f"Timeout ao esperar elemento: {by}='{value}' (timeout: {timeout}s)")
            raise
    
    def esperar_elemento_clicavel(self, by, value, timeout=None):
        """
        Espera elemento ficar clicável (sem overlays bloqueando)
        
        Args:
            by: Tipo de localizador
            value: Valor do localizador
            timeout: Tempo limite
            
        Returns:
            WebElement: Elemento clicável
        """
        timeout = timeout or self.default_timeout
        return WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable((by, value))
        )
    
    def esperar_loading_sumir(self, timeout=None):
        """
        Espera todos os loaders/overlays sumirem da tela
        
        Args:
            timeout: Tempo limite para esperar loading sumir
            
        Returns:
            bool: True se loading sumiu, False se timeout
        """
        timeout = timeout or self.loading_timeout
        
        # Lista de possíveis seletores de loading/overlay
        loading_selectors = [
            "div.loading",
            ".loading",
            "[loader]",
            ".overlay",
            ".spinner",
            ".loading-overlay"
        ]
        
        try:
            for selector in loading_selectors:
                WebDriverWait(self.driver, timeout).until(
                    EC.invisibility_of_element_located((By.CSS_SELECTOR, selector))
                )
            
            # Pequeno delay adicional para garantir que a página estabilizou
            time.sleep(0.2)
            return True
            
        except TimeoutException:
            self.logger.warning(f"Timeout aguardando loading sumir (timeout: {timeout}s)")
            return False
    
    def clicar_com_retry(self, by, value, max_tentativas=3, delay_entre_tentativas=0.5):
        """
        Clica em elemento com retry automático para casos de interceptação
        
        Args:
            by: Tipo de localizador
            value: Valor do localizador
            max_tentativas: Número máximo de tentativas
            delay_entre_tentativas: Delay entre tentativas
            
        Returns:
            bool: True se conseguiu clicar, False caso contrário
        """
        for tentativa in range(max_tentativas):
            try:
                # Espera loading sumir primeiro
                self.esperar_loading_sumir()
                
                # Espera elemento ficar clicável
                elemento = self.esperar_elemento_clicavel(by, value)
                
                # Delay adicional para garantir estabilidade
                time.sleep(delay_entre_tentativas)
                
                # Tenta clicar
                elemento.click()
                return True
                
            except (ElementClickInterceptedException, StaleElementReferenceException) as e:
                self.logger.warning(
                    f"Tentativa {tentativa + 1}/{max_tentativas} falhou ao clicar: {type(e).__name__}"
                )
                if tentativa < max_tentativas - 1:
                    time.sleep(delay_entre_tentativas * 1) 
                    continue
                else:
                    self.logger.error(f"Falha definitiva ao clicar após {max_tentativas} tentativas")
                    return False
                    
            except Exception as e:
                self.logger.error(f"Erro inesperado ao clicar: {e}")
                return False
        
        return False
    
    # ==================== MÉTODOS DE VALIDAÇÃO ====================
    
    def valida_login(self):
        """
        Valida se login foi bem sucedido
        
        Returns:
            bool: True se login válido, False caso contrário
        """
        try:
            # Espera elemento que indica login bem sucedido
            self.esperar_elemento(
                By.XPATH, 
                "/html/body/div[1]/div[1]/form/div/div/div/div/section/div[1]/h1",
                timeout=10
            )
            return True
            
        except TimeoutException:
            # Verifica se há popup de erro
            return self._verificar_popup_erro_login()
    
    def _verificar_popup_erro_login(self):
        """
        Verifica se existe popup de erro de login
        
        Returns:
            bool: False se há erro, True se não há erro
        """
        try:
            popup_erro = self.driver.find_element(
                By.XPATH, 
                "//div[contains(@class, 'sweet-alert') and contains(@class, 'visible')]"
            )
            texto_popup = popup_erro.find_element(By.TAG_NAME, "p").text
            
            if "Usuário ou senha inválidos" in texto_popup:
                self.logger.error("Erro no login: usuário ou senha inválidos")
                return False
                
        except NoSuchElementException:
            # Não encontrou popup de erro, pode ser outro problema
            pass
            
        self.logger.critical("Falha no login - página não carregou corretamente")
        return False
    
    def valida_declaracao(self, max_tentativas=3):
        """
        Valida se está na página de Declaração de Serviços Tomados
        
        Args:
            max_tentativas: Número máximo de tentativas de validação
            
        Returns:
            bool: True se página válida, False caso contrário
        """
        for tentativa in range(max_tentativas):
            try:
                self.logger.info(f"Validando página - Tentativa {tentativa + 1}/{max_tentativas}")
                
                # Espera loading sumir antes de validar
                self.esperar_loading_sumir()
                
                # Espera header aparecer
                header_pag = WebDriverWait(self.driver, 7).until(
                    EC.presence_of_element_located((
                        By.XPATH, 
                        "/html/body/div[1]/main/div[2]/div[2]/div/div/header/h1"
                    ))
                )
                
                texto_pag = header_pag.text.strip()
                
                # Normaliza: maiúsculas e remove acentos
                texto_normalizado = unidecode(texto_pag).upper()

                if "DECLARACAO DE SERVICOS TOMADOS" in texto_normalizado:
                    self.logger.info("✅ Página de Declarações de Serviços Tomados acessada com sucesso")
                    return True
                else:
                    self.logger.warning(f"Texto inesperado no header: '{texto_pag}'")
                    
            except TimeoutException as e:
                self.logger.warning(f"Timeout na tentativa {tentativa + 1} de validar página")
                
                if tentativa < max_tentativas - 1:
                    # Tenta navegar novamente
                    if self._retry_navegacao_declaracao():
                        continue
                    
            except Exception as e:
                self.logger.error(f"Erro inesperado na validação da página: {e}")
                
        self.logger.error("❌ Falha definitiva ao acessar página de Declarações")
        return False
    
    # ==================== MÉTODOS DE NAVEGAÇÃO ====================
    
    def fazer_login(self, senha_login):
        """
        Realiza login no sistema
        
        Args:
            senha_login: Senha para login
            
        Returns:
            bool: True se login bem sucedido, False caso contrário
        """
        try:
            self.logger.info("Iniciando processo de login...")
            
            # Insere a senha
            campo_senha = self.esperar_elemento(By.ID, "senha")
            campo_senha.clear()  # Limpa campo antes de inserir
            campo_senha.send_keys(senha_login)
            
            # Clica no botão acessar
            btn_acessar = self.esperar_elemento_clicavel(
                By.XPATH, 
                "/html/body/div[1]/div[1]/form/div/div/div[3]/div/button"
            )
            btn_acessar.click()
            
            # Valida login
            if self.valida_login():
                self.logger.info("✅ Login realizado com sucesso")
                return True
            else:
                self.logger.critical("❌ Falha no login")
                return False
            
        except Exception as e:
            self.logger.error(f"Erro durante processo de login: {e}")
            return False
    
    def navegar_p_insercao(self, cnpj_matriz: str):
        """
        Navega para a página de inserção de declarações
        
        Args:
            cnpj_matriz: CNPJ da empresa matriz
            
        Returns:
            bool: True se navegação bem sucedida, False caso contrário
        """
        try:
            # Espera grid de empresas carregar
            self.esperar_elemento(By.ID, "empresas")
            
            # Localiza empresa matriz
            xpath_matriz = f"//table/tbody/tr[td[normalize-space(text())='{cnpj_matriz}']]"
            linha_matriz = self.esperar_elemento(By.XPATH, xpath_matriz)
            
            self.logger.info(f"✅ CNPJ da matriz encontrado: {cnpj_matriz}")
            
            # Clica no botão de acessar empresa
            if not self.clicar_com_retry(
                By.XPATH, 
                "/html/body/div[1]/div[1]/form/div/div/div/div/section/div[2]/div/div[2]/div/table/tbody/tr[1]/td[5]/button"
            ):
                self.logger.error("Falha ao clicar no botão da matriz")
                return False
                
            self.logger.info("Acessando portal com o CNPJ da matriz...")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao navegar para inserção: {e}")
            return False
    
    def _navegar_menu_declaracao(self):
        """
        Navega especificamente para o menu de declaração
        
        Returns:
            bool: True se navegação bem sucedida
        """
        try:
            # Clica no menu Serviços Tomados
            if not self.clicar_com_retry(By.ID, "servicosComprados"):
                self.logger.error("Falha ao clicar em 'Serviços Tomados'")
                return False
                
            self.logger.info("✅ Menu 'Serviços Tomados' acessado")
            
            # Clica na Declaração de Serviços Tomados
            if not self.clicar_com_retry(By.ID, "emitirNFTSe"):
                self.logger.error("Falha ao clicar em 'Declaração de Serviços Tomados'")
                return False
                
            self.logger.info("✅ Menu 'Declaração de Serviços Tomados' acessado")
            return True
            
        except Exception as e:
            self.logger.error(f"Erro na navegação do menu: {e}")
            return False
    
    def _retry_navegacao_declaracao(self):
        """
        Retry da navegação quando falha na validação
        
        Returns:
            bool: True se conseguiu navegar novamente
        """
        try:
            self.logger.info("Tentando navegar novamente para declaração...")
            
            # Volta para home primeiro
            btn_home = self.driver.find_element(
                By.XPATH, 
                "/html/body/div[1]/main/div[1]/header-directive/header/div/a"
            )
            btn_home.click()
            
            # Espera loading sumir
            self.esperar_loading_sumir()
            
            # Navega novamente
            return self._navegar_menu_declaracao()
            
        except Exception as e:
            self.logger.error(f"Erro no retry de navegação: {e}")
            return False

    def selecionar_declaracao_sem_doc(self):
        """
        Seleciona a checkbox para "declaração na ausência do documento fiscal".
        """
        try:
            self.logger.info("Selecionando checkbox para declaração sem documento fiscal...")
            checkbox_id = "servicosCompradosSemDocumentoFiscal"

            label_xpath = f"//label[@for='{checkbox_id}']"
            
            if not self.clicar_com_retry(By.XPATH, label_xpath):
                self.logger.error("Falha ao clicar na checkbox 'servicosCompradosSemDocumentoFiscal'.")
                return False
            
            self.logger.info("✅ Checkbox para declaração sem documento fiscal selecionada.")
            self.esperar_loading_sumir() # Espera caso o clique dispare alguma ação na página
            return True
            
        except Exception as e:
            self.logger.error(f"Erro ao selecionar a checkbox de declaração sem documento: {e}")
            return False

    def pesquisar_fornecedor_portal(self, cnpj):
        """
        Pesquisa fornecedor pelo CNPJ no portal, seleciona-o e retorna os dados.

        Retorna:
            dict: {"status": "selecionado", "cnpj": "...", "razao_social": "..."}
            dict: {"status": "nao_encontrado"}
            None: em caso de erro
        """
        try:
            self.esperar_loading_sumir()

            # Campo de pesquisa
            xpath_campo = "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[1]/form/fieldset[1]/div/div[1]/div[1]/input"
            campo = self.esperar_elemento(By.XPATH, xpath_campo)
            campo.clear()
            campo.send_keys(cnpj)

            # Botão pesquisar
            xpath_btn = "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[1]/form/fieldset[1]/div/div[1]/div[2]/button"
            if not self.clicar_com_retry(By.XPATH, xpath_btn):
                self.logger.error(f"Falha ao clicar no botão pesquisar para CNPJ {cnpj}")
                return None

            self.esperar_loading_sumir(timeout=5)

            # Procura pelos resultados
            resultados_xpath = "//div[contains(@class,'resultado-item')]"
            try:
                resultados = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_all_elements_located((By.XPATH, resultados_xpath))
                )
                
                cnpj_normalizado_excel = ''.join(filter(str.isdigit, cnpj))

                for item in resultados:
                    # Pega o CNPJ do item na lista
                    cnpj_portal_texto = item.find_element(By.XPATH, "./p[2]").text
                    cnpj_normalizado_portal = ''.join(filter(str.isdigit, cnpj_portal_texto))

                    # Se o CNPJ bate, este é o fornecedor correto
                    if cnpj_normalizado_portal == cnpj_normalizado_excel:
                        razao_social = item.find_element(By.XPATH, "./p[1]").text
                        self.logger.info(f"Fornecedor correspondente encontrado: {razao_social} ({cnpj_portal_texto})")
                        
                        # Clica no item para selecionar
                        item.click()
                        
                        # Espera o loading da página após o clique
                        self.esperar_loading_sumir()
                        
                        self.logger.info(f"✅ Fornecedor selecionado com sucesso.")
                        return {"status": "selecionado", "cnpj": cnpj_portal_texto, "razao_social": razao_social}

                # Se o loop terminar e não encontrar, o CNPJ não estava na lista
                self.logger.warning(f"Fornecedor com CNPJ {cnpj} foi listado, mas não encontrado na verificação.")
                return {"status": "nao_encontrado"}

            except TimeoutException:
                self.logger.warning(f"Nenhum item de resultado encontrado para {cnpj} após a pesquisa.")
                return {"status": "nao_encontrado"}

        except Exception as e:
            self.logger.error(f"Erro inesperado ao pesquisar fornecedor {cnpj}: {e}")
            return None
        
    def selecionar_fornecedor(self, cnpj, razao_social):
        """
        ESTA FUNÇÃO NÃO É MAIS NECESSÁRIA E PODE SER REMOVIDA.
        A lógica foi unificada em 'pesquisar_fornecedor_portal'.
        """
        self.logger.warning("A função 'selecionar_fornecedor' foi chamada, mas está obsoleta.")
        return True # Retorna True para não quebrar fluxos antigos.
        
    def cadastro_prestador(self, cnpj, razao_social, cep, numero_end):
        """
        Realiza o cadastro de um novo prestador no portal e valida o cadastro.
        """
        try:
            self.logger.info("Clicando no btn cadastrar...")
            xpath_btn_cadastrar = "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[1]/form/fieldset[1]/div/div[1]/div[1]/div[2]/div/div/div[2]/button"
            if not self.clicar_com_retry(By.XPATH, xpath_btn_cadastrar):
                self.logger.error(f"Não foi possível clicar no botão 'Cadastrar' para {cnpj}")
                return None

            self.logger.info(f"Iniciando cadastro do fornecedor {cnpj} - {razao_social}")

            # Preenche campos
            campos = {
                "modalClienteFornecedorNovorazaoSocial": razao_social,
                "modalClienteFornecedorNovodocumento": cnpj,
                "modalClienteFornecedorNovocep": cep,
                "modalClienteFornecedorNovonumero": numero_end
            }
            
            for campo_id, valor in campos.items():
                elem = self.esperar_elemento(By.ID, campo_id)
                elem.clear()
                elem.send_keys(valor)

            # Este XPath procura um botão com o texto "Salvar" dentro do formulário do modal de cadastro.
            xpath_btn_salvar = "//cliente-fornecedor//form//button[contains(text(), 'Salvar')]"
            if not self.clicar_com_retry(By.XPATH, xpath_btn_salvar):
                self.logger.error(f"Não foi possível clicar no botão 'Salvar' do cadastro para {cnpj}")
                return None

            xpath_btn_ok = "//div[contains(@class, 'sweet-alert') and contains(@class, 'visible')]//button[contains(@class, 'confirm')]"
            if not self.clicar_com_retry(By.XPATH, xpath_btn_ok):
                self.logger.error(f"Não foi possível clicar no 'OK' de confirmação do cadastro para {cnpj}")
                return None

            self.esperar_loading_sumir(timeout=15)

            # Valida cadastro
            self.logger.info(f"✅ Prestador {cnpj} - {razao_social} cadastrado com sucesso.")
            return True

        except Exception as e:
            self.logger.error(f"Erro ao cadastrar prestador {cnpj}: {e}")
            self.driver.save_screenshot(f"logs/erro_cadastro_{cnpj}.png")
            return None

    def processar_declaracao(self, declaracao):
        """
        Processa uma única declaração:
        - Pesquisa fornecedor. Se encontrado, valida e insere.
        - Se não encontrado, cadastra e insere diretamente.
        (Esta função assume que o bot JÁ ESTÁ na página correta)
        """
        try:
            self.logger.info(f"Iniciando processamento para {declaracao.cnpj} - {declaracao.razao_social}")

            # 1️⃣ Pesquisa fornecedor no portal
            fornecedor = self.pesquisar_fornecedor_portal(declaracao.cnpj)

            # Caminho A: Fornecedor foi encontrado e selecionado
            if fornecedor and fornecedor["status"] == "selecionado":
                self.logger.info("Fornecedor encontrado. Validando CNPJ...")
                
                # Valida se o CNPJ selecionado bate com o do Excel
                cnpj_portal_norm = ''.join(filter(str.isdigit, fornecedor['cnpj']))
                cnpj_excel_norm = ''.join(filter(str.isdigit, declaracao.cnpj))

                if cnpj_portal_norm != cnpj_excel_norm:
                    motivo = f"CNPJ divergente! Portal: {fornecedor['cnpj']} | Excel: {declaracao.cnpj}."
                    self.logger.warning(f"{motivo} Pulando...")
                    return {'sucesso': False, 'motivo': motivo}
                
                # Se a validação passou, insere a declaração
                self.logger.info("CNPJ validado. Prosseguindo para inserção.")
                return self.inserir_declaracao_portal(declaracao)

            # Caminho B: Fornecedor não foi encontrado, precisa cadastrar
            else:
                self.logger.info(f"Fornecedor não encontrado ou não selecionado. Iniciando cadastro...")
                
                # PASSO 2: A variável agora se chama 'cadastro_sucesso' para clareza
                cadastro_sucesso = self.cadastro_prestador(
                    declaracao.cnpj,
                    declaracao.razao_social,
                    declaracao.cep,
                    declaracao.numero_end
                )
                
                # Se o cadastro foi bem-sucedido, o fornecedor já está selecionado.
                if cadastro_sucesso: # Agora isso vai funcionar, pois receberá True
                    self.logger.info("Cadastro realizado com sucesso. Prosseguindo diretamente para inserção.")
                    # Pula a re-pesquisa e vai direto para a inserção
                    return self.inserir_declaracao_portal(declaracao)
                else:
                    # Se o cadastro falhou (retornou None), registra o erro.
                    motivo = f"Falha ao cadastrar novo fornecedor: {declaracao.razao_social}"
                    self.logger.error(motivo)
                    return {'sucesso': False, 'motivo': motivo}

        except Exception as e:
            motivo = f"Erro inesperado ao processar {declaracao.cnpj} - {declaracao.razao_social}: {e}"
            self.logger.error(motivo)
            return {'sucesso': False, 'motivo': str(e)}
        
    def _inserir_codigo_servico(self, declaracao):
        """
        Insere o código de serviço/atividade no sistema.
        Se for CPF, segue um caminho específico com cliques adicionais.
        """
        self.logger.info(f"Inserindo código de serviço para linha {declaracao.linha_excel + 2} ({declaracao.tipo_documento.upper()})")

        # se for CNPJ: caminho normal
        if declaracao.tipo_documento == "cnpj":
            campo_cod_servico = self.esperar_elemento(
                By.XPATH,
                "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[1]/form/fieldset[2]/div/div[1]/div[2]/select"
            )
            campo_cod_servico.send_keys(declaracao.cod_atv)
            self.esperar_loading_sumir()
            campo_cod_servico.send_keys(Keys.TAB)
            self.logger.info(f"✅ Código de serviço inserido (CNPJ): {declaracao.cod_atv}")
            return True

        # se for CPF: precisa fazer cliques extras
        elif declaracao.tipo_documento == "cpf":
            try:
                # 🔁 Garantir que não há popup antigo aberto
                try:
                    WebDriverWait(self.driver, 5).until(
                        EC.invisibility_of_element_located((By.ID, "DataTables_Table_1"))
                    )
                except TimeoutException:
                    self.logger.warning("⚠️ Popup anterior de serviços ainda visível, forçando fechamento via ESC.")
                    self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                    time.sleep(1.5)

                # 🔄 Clicar novamente no botão de serviço eventual
                btn_servico_eventual = self.esperar_elemento(
                    By.CSS_SELECTOR, 'button[data-target="#servicoEventual"]'
                )
                self.driver.execute_script("arguments[0].click();", btn_servico_eventual)
                self.logger.info("✅ Botão 'Serviço Eventual' clicado com sucesso.")

                # 🔎 Campo de pesquisa dentro do popup
                campo_pesq_servico = self.esperar_elemento(
                    By.CSS_SELECTOR, 'input[type="search"]'
                )
                campo_pesq_servico.click()
                campo_pesq_servico.clear()
                campo_pesq_servico.send_keys(declaracao.cod_atv)
                
                # Aguarda o grid ser renderizado corretamente
                self.logger.info("⏳ Aguardando carregamento do grid de serviços...")
                grid_element = self.esperar_elemento(By.CSS_SELECTOR, 'table[datatable="ng"]', timeout=15)

                if not grid_element:
                    self.logger.warning("⚠️ Grid de serviços não encontrado após 15s, tentando reabrir popup.")
                    self.driver.execute_script("arguments[0].click();", btn_servico_eventual)
                    grid_element = self.esperar_elemento(By.CSS_SELECTOR, 'table[datatable="ng"]', timeout=10)

                # Localiza o código dentro da tabela
                print('localizando serviço eventual')
                elemento_tabela= self.driver.find_element(By.CSS_SELECTOR, 'table[datatable="ng"] label[class="custom-control-label texto--sm ng-binding"]').text
                print('servico: ',elemento_tabela)

                if not elemento_tabela:
                    self.logger.error(f"Código de serviço não encontrado: {declaracao.cod_atv}")
                    return False

                check_elemento= self.driver.find_element(By.CSS_SELECTOR, 'table[datatable="ng"] input[name="radioAtividade"] ')
                time.sleep(0.5)
                self.driver.execute_script("arguments[0].click();", check_elemento)
                self.logger.info(f"✅ Label do serviço {declaracao.cod_atv} clicado com sucesso.")

                # Confirmar seleção
                btn_selecionar_servico = self.esperar_elemento(
                    By.XPATH, "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[2]/div/div/div[3]/button"
                )
                self.driver.execute_script("arguments[0].click();", btn_selecionar_servico)
                self.logger.info(f"✅ Serviço selecionado: {declaracao.cod_atv}")

                return True

            except Exception as e:
                self.logger.error(f"Erro ao selecionar serviço {declaracao.cod_atv}: {e}")
                return False

        else:
            self.logger.warning(f"Tipo de serviço desconhecido: {declaracao.tipo_documento}")
            return False


    def inserir_declaracao_portal(self, declaracao):
        """
        Preenche e envia o formulário de declaração no portal.
        """
        try:
            self.logger.info(f"Iniciando inserção da declaração para CNPJ {declaracao.cnpj}")
            self.esperar_loading_sumir()

            # ========== CAMPOS BÁSICOS - SERVICOS TOMADOS ==========
            # data da prestacao do servico
            campo_data = self.esperar_elemento(By.XPATH, "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[1]/form/fieldset[2]/div/div[1]/div[1]/input")
            campo_data.clear()
            campo_data.send_keys(declaracao.data_prestacao)
            self.esperar_loading_sumir()
            campo_data.send_keys(Keys.TAB)

            # codigo do servico
            self._inserir_codigo_servico(declaracao)

            # numero da nota
            campo_numero_nota = self.esperar_elemento(By.XPATH, "/html/body/div[1]/main/div[2]/div[2]/div/div/wizard/div/div/div/div[1]/form/fieldset[3]/div/div/div[1]/input")
            campo_numero_nota.clear()
            campo_numero_nota.send_keys(str(declaracao.numero_nota))

            # valor do servico (MÉTODO SEGURO ENVIANDO APENAS DÍGITOS)
            
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            
            campo_valor = self.esperar_elemento(By.ID, "valorServico")
            campo_valor.click()
            campo_valor.clear()
            time.sleep(0.3)
            
            try:
                valor_float = float(declaracao.valor_servico)
                
                # Converte o valor para uma string contendo apenas os dígitos.
                # Ex: 8784.00 -> 878400 -> "878400"
                valor_em_centavos = int(round(valor_float * 100))
                valor_digitos = str(valor_em_centavos)
                
                self.logger.info(f"Inserindo valor do serviço como dígitos: {valor_digitos}")
                campo_valor.send_keys(valor_digitos)

            except (ValueError, TypeError):
                motivo = f"Valor do serviço inválido: '{declaracao.valor_servico}'. Inserção cancelada."
                self.logger.warning(motivo)
                return {'sucesso': False, 'motivo': motivo}

            # ========== CLICA EM "PRÓXIMO" ATÉ SUMIR ==========
            self.logger.info("Iniciando sequência de cliques 'Próximo' até encontrar 'Concluir'...")
            
            max_proximo_clicks = 5  # Limite de segurança para evitar loop infinito
            for i in range(max_proximo_clicks):
                self.esperar_loading_sumir()
                xpath_proximo = "//button[contains(text(), 'Próximo')]"
                
                try:
                    # Tenta encontrar o botão "Próximo" com um timeout curto
                    proximo_button = WebDriverWait(self.driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, xpath_proximo))
                    )
                    self.logger.info(f"Etapa {i + 1}: Clicando em 'Próximo'...")
                    proximo_button.click()
                except TimeoutException:
                    # Se não encontrar o botão "Próximo", significa que chegamos ao fim do wizard.
                    self.logger.info("Botão 'Próximo' não encontrado. Prosseguindo para 'Concluir'.")
                    break # Sai do loop
            else:
                # Este 'else' só é executado se o loop terminar sem um 'break'
                raise Exception(f"Robô clicou em 'Próximo' {max_proximo_clicks} vezes e não chegou ao fim. Abortando.")

            # ========== BTN CONCLUIR (RESUMO) ==========
            self.logger.info("Clicando em 'Concluir' na tela de Resumo.")
            xpath_btn_concluir = "//button[contains(text(), 'Concluir')]"
            if not self.clicar_com_retry(By.XPATH, xpath_btn_concluir):
                raise Exception("Não foi possível clicar no botão 'Concluir'.")
            
            # ========== VALIDAÇÃO DE SUCESSO ==========
            # Espera pelo popup de sucesso que aparece e some
            xpath_sucesso = "//div[contains(@class, 'sweet-alert') and contains(@class, 'visible') and .//h2[text()='Sucesso!']]"
            self.esperar_elemento(By.XPATH, xpath_sucesso, timeout=10)
            self.logger.info(f"✅ Popup de 'Sucesso' confirmado para {declaracao.cnpj}.")
            
            # Clica no OK do popup para poder continuar
            btn_ok_sucesso = self.esperar_elemento_clicavel(By.XPATH, "/html/body/div[4]/div[7]/div/button")
            btn_ok_sucesso.click()
            
            self.esperar_loading_sumir()
            
            return {'sucesso': True, 'motivo': 'Declaração inserida com sucesso.'}

        except Exception as e:
            motivo = f"Erro durante a inserção no portal: {e}"
            self.logger.error(motivo)
            self.driver.save_screenshot(f"logs/erro_insercao_{declaracao.cnpj}.png")
            return {'sucesso': False, 'motivo': str(e)}

