import logging
import os
from datetime import datetime

class LoggerManager:
    def __init__(self, log_name="rpa_giss.log"):
        # caminho da pasta logs
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        logs_dir = os.path.join(root_dir, "logs")
        os.makedirs(logs_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        log_name_with_timestamp = f"{os.path.splitext(log_name)[0]}_{timestamp}.log"
        self.log_path = os.path.join(logs_dir, log_name_with_timestamp)
        
        #config logging
        logging.basicConfig(
            filename=self.log_path,
            filemode='a',
            format='%(asctime)s - %(levelname)s - %(message)s',
            level=logging.INFO,
            encoding='utf-8'
        )
        self.logger = logging.getLogger()
        
    def info(self, message):
        print(f"[INFO ❗] {message}")
        self.logger.info(message)
        
    def warning(self, message):
        print(f"[WARNING ⚠️] {message}")
        self.logger.warning(message)
        
    def error(self, message):
        print(f"[ERROR ❌] {message}")
        self.logger.error(message)
        
    def critical(self, message):
        print(f"[CRITICAL ⛔] {message}")
        self.logger.error(message)