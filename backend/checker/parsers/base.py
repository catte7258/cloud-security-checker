from abc import ABC, abstractmethod
from typing import List, Dict, Any


class ConfigItem:
    def __init__(self, key: str, value: Any, line: int = 0):
        self.key = key
        self.value = value
        self.line = line

    def to_dict(self) -> Dict:
        return {'key': self.key, 'value': self.value, 'line': self.line}


class ParseResult:
    def __init__(self, device_type: str, config_items: List[ConfigItem]):
        self.device_type = device_type
        self.config_items = config_items

    def to_dict(self) -> Dict:
        return {
            'device_type': self.device_type,
            'config_items': [item.to_dict() for item in self.config_items],
        }

    def get(self, key: str, default=None) -> Any:
        for item in self.config_items:
            if item.key == key:
                return item.value
        return default


class BaseParser(ABC):
    @abstractmethod
    def parse(self, text: str) -> ParseResult:
        pass

    def _lines(self, text: str) -> List[str]:
        return text.splitlines()
