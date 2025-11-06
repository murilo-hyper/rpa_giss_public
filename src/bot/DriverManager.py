import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from src.bot.utils.LoggerManager import LoggerManager

class DriverManager:
    def __init__(self, url="https://sjrp.giss.com.br/portal/home#/login-portal?cpf=cpfDoOperador", driver_name="chromedriver.exe"):
        self.logger = LoggerManager()
        self.url = url
        # caminho webdriver
        self.driver_path = os.path.join(os.path.expanduser("~"), "Documents", "ChromeDriver", "chromedriver-win64", driver_name)
        self.driver = None
        
    # CONFIGURACOES DO CHROME
    def start_driver(self):
        self.logger.info("Iniciando o Chrome...")
        
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_experimental_option("detach", True)
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)
        chrome_options.add_experimental_option("prefs", {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "autofill.profile_enabled": False
        })
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_argument("--disable-gcm")
        chrome_options.add_argument("--disable-background-networking")
        chrome_options.add_argument("--disable-sync")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-background-timer-throttling")
        
        service = Service(self.driver_path)
        
        try: 
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.logger.info(f"Chrome iniciado com sucesso e acessando {self.url}")
            #self.logger.info("Encerrando o Chrome em 30s...")
            self.driver.get(self.url)
        except Exception as e:
            self.logger.error(f"Falha ao iniciar o Chrome: {e}")
        
        return self.driver
    
    def quit_driver(self):
        if self.driver:
            self.logger.info("Chrome encerrando...")
            self.driver.quit()
            self.driver = None