from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException


class ErrorDetector:
    """
    Classe utilitária para detectar modais de erro no portal GISS.
    Pode ser usada de forma estática ou instanciada.
    """

    @staticmethod
    def detectar_erro_modal(driver):
        """
        Verifica se há um modal de erro visível no portal GISS.
        Retorna True se um erro for detectado, False caso contrário.
        """
        try:
            modal = driver.find_element(By.CSS_SELECTOR, "div.sweet-alert.showSweetAlert.visible")

            titulo = modal.find_element(By.TAG_NAME, "h2").text.strip().lower()
            corpo = modal.find_element(By.TAG_NAME, "p").text.strip().lower()

            erros_conhecidos = [
                "acesso não autorizado",
                "não foi possivel atender a solicitação",
                "erro",
                "falha",
                "tente novamente",
                "sessão expirada"
            ]

            for palavra in erros_conhecidos:
                if palavra in titulo or palavra in corpo:
                    return True
            return False

        except NoSuchElementException:
            return False
