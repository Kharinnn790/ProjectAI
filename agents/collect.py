import os
import shutil
import urllib.request
from .base import BaseAgent

class CollectAgent(BaseAgent):
    def __init__(self, url: str, dataset_name: str = "dataset"):
        self.url = url
        self.output_dir = "data/raw"
        self.output_path = os.path.join(self.output_dir, f"{dataset_name}.csv")

    def run(self, context: dict) -> dict:
        try:
            os.makedirs(self.output_dir, exist_ok=True)

            # Если это локальный путь (например, из /upload), просто копируем
            if os.path.exists(self.url):
                shutil.copyfile(self.url, self.output_path)
            else:
                # Иначе скачиваем по HTTP
                urllib.request.urlretrieve(self.url, self.output_path)

            return {
                "status": "success",
                "output_path": self.output_path
            }
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }