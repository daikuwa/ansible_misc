import io
import os
import sys
import time
import logging
import json

from datetime import datetime, timedelta, timezone

from dataclasses import dataclass, field, asdict, InitVar
from typing import *

sys.path.append(os.path.dirname(__file__))

from utils import *
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class TaskResult:
    host_name: str
    name: str
    action: str
    exec_result: str
    summary: dict = field(default_factory=dict)
    changed: bool = False
    end: Optional[datetime] = None
    start: Optional[datetime] = None
    stderr: Optional[str] = None
    stderr_lines: Optional[list] = None
    stdout: Optional[str] = None
    stdout_lines: Optional[list] = None
    diff: Optional[list] = None
    raw_result: Optional[dict] = None
    task_fields: Optional[dict] = None

    def __path(self):
        _ret = dig(self.summary, "action_affects", "module_args", "path")
        if _ret is None:
            _ret = dig(self.summary, "action_affects", "module_args", "dest")
        return _ret

    @property
    def path(self):
        return self.__path()

    def __raw_command(self):
        return dig(self.summary, "action_affects", "module_args", "_raw_params")

    @property
    def raw_command(self):
        return self.__raw_command()

    def __systemd_name(self):
        return dig(self.summary, "action_affects", "module_args", "name")

    def __systemd_values(self):
        return self.__str_module_args()

    def __str_module_args(self):
        _ma = dig(self.summary, "action_affects", "module_args")
        ret = ''
        if _ma is None:
            return ret
        for k, v in _ma.items():
            ret += "\"" +str(k) + "\": " + str(v) + "\n"
        return ret

    @property
    def module_args(self):
        return self.__str_module_args()

    @property
    def raw_summary(self):
        _s = self.summary
        ret = ''
        if _s is None:
            return ret
        for k, v in _s.items():
            ret += "\"" +str(k) + "\": " + str(v) + "\n"
        return ret

    @property
    def systemd_name(self):
        return self.__systemd_name()

    @property
    def systemd_values(self):
        return self.__systemd_values()

    def __sysctl_name(self):
        return dig(self.summary, "action_affects", "module_args", "name")

    def __sysctl_value(self):
        return dig(self.summary, "action_affects", "module_args", "value")

    def __sysctl_file(self):
        return dig(self.summary, "action_affects", "module_args", "sysctl_file")

    @property
    def sysctl_name(self):
        return self.__sysctl_name()

    @property
    def sysctl_value(self):
        return self.__sysctl_value()

    @property
    def sysctl_file(self):
        return self.__sysctl_file()



class TaskResultLoader:
    @classmethod
    def load(cls, json_file_path):
        _raw_results = {}
        ret = []

        with open(json_file_path, 'r') as f:
            _j = json.load(f)
            _raw_results = _j.get('results')

        for i in _raw_results:
            if not i.get('items'):
                continue
            _tr = cls.__create_task_result(i)
            if _tr:
                for i in _tr:
                    ret.append(i)
        return ret


    @classmethod
    def __create_task_result(cls, result):
        _items = result.get('items')
        ret = []

        # remove 'common meaningless prefix'
        _name = ''.join(result.get('name').split(':')[1:]).strip()

        for _item in _items:
            _raw_diff = dig(_item, ['result_summary','diff'])
            _diff = []
            if isinstance(_raw_diff, list):
                _diff = _raw_diff
            else:
                _diff.append(_raw_diff)

            _tr = TaskResult(
                host_name = _item.get("host_name"),
                name = _name,
                action = dig(_item, ['result_summary', 'action']),
                exec_result = _item.get('type'),
                summary = _item.get('result_summary'),
                changed = dig(_item, ['result_summary', 'changed']),
                end = _item.get('end'),
                start = _item.get('start'),
                stderr = dig(_item, ['result_summary', 'stderr']),
                stderr_lines = dig(_item, ['result_summary', 'stderr_lines']),
                stdout = dig(_item, ['result_summary', 'stdout']),
                stdout_lines = dig(_item, ['result_summary', 'stdout_lines']),
                diff = _diff,
                raw_result = _item.get('raw'),
                task_fields = _item.get('task_fields')
            )

            ret.append(_tr)
        return ret
