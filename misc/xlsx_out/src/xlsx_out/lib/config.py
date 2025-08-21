from typing import *

import os
import yaml
import logging
from functools import reduce

logger = logging.getLogger(__name__)

class Config:
    DEFAULT_CONF_PATH = os.path.join(os.path.dirname(__file__), '../etc/config.yml')

    def __new__(cls, path: str = DEFAULT_CONF_PATH):
        if not hasattr(cls, 'instance'):
            cls.instance = super(Config, cls).__new__(cls)
            cls.instance.load(path)
        return cls.instance

    def load(self, path: str = DEFAULT_CONF_PATH):
        with open(path, "r") as f:
            self._data = yaml.safe_load(f)

    def get(self, key: str):
        if "." not in key:
            return self._data.get(key, None)
        else:
            keys = key.split(".")
            return reduce(lambda data, key: data[key], keys, self._data)
