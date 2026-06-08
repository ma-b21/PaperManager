from abc import ABC, abstractmethod
from typing import List, Dict

class BaseFetcher(ABC):
    @abstractmethod
    def fetch(self, year: int) -> List[Dict]:
        """返回该年份所有论文信息，如 [{title, authors, url, year}]"""
        pass
