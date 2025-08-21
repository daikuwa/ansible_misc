import io
import os
import time
import sys
from difflib import *

import logging
import traceback

from openpyxl import load_workbook, Workbook
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.dimensions import ColumnDimension, DimensionHolder

sys.path.append(os.path.dirname(__file__))

from utils import *
from config import Config

class XlsxDumper():
    def __init__(self, task_results, out_file_path):
        self._results = task_results
        self.out_file = out_file_path

        self.__config = Config()
        self.__max_column_width = self.__config.get('max_column_width')
        self.__types_table = self.__config.get('action_types')

        self._wb = Workbook()
        # self._ws = self._wb.active
        self._file_path_table = dict()
        self._command_shell_table = list()
        self._file_changed_tasks_table = list()
        self._sysctl_table = list()
        self._systemd_table = list()
        self._other_table = list()
        self.__categorize()


    def dump(self):
        self.__create_file_path_sheet()
        self.__create_commands_sheet()
        self.__create_sysctl_sheet()
        self.__create_systemd_sheet()
        self.__create_file_changed_tasks_sheet()
        self.__create_others_sheet()

        # look and feel
        self._adjust_column_width()
        # remove 1st default worksheet
        _ws = self._wb.get_sheet_by_name('Sheet')
        self._wb.remove(_ws)
        # save
        self._wb.save(self.out_file)


    def __categorize(self):
        for i in self._results:
            self.__create_file_path_table(i)
            if i.action in self.__types_table.get('commands'):
                self._command_shell_table.append(i)
            elif i.action in self.__types_table.get('files'):
                self._file_changed_tasks_table.append(i)
            elif i.action in self.__types_table.get('sysctl'):
                self._sysctl_table.append(i)
            elif i.action in self.__types_table.get('systemd'):
                self._systemd_table.append(i)
            else:
                self._other_table.append(i)


    def __create_file_path_table(self, result):
        if not result.path:
            return
        _list = self._file_path_table.get(result.path)
        if _list:
            _list.append(result)
        else:
            _l = list()
            _l.append(result)
            self._file_path_table[result.path] = _l


    def __create_file_path_sheet(self):
        _ws = self._wb.create_sheet(title='file path')
        _headers = ['Path', 'Task Name', 'Diff', 'Before', 'After']
        _ws.append(_headers)
        _prev_path = ''
        for k, v in self._file_path_table.items():
            for i in v:
                _row = []
                if _prev_path == k:
                    _row.append('')
                else:
                    _row.append(k)
                    _prev_path = k
                _row.append(i.name)
                _row.append(self._diff_unified(i.diff))
                _row.append(self._diff_before(i.diff))
                _row.append(self._diff_after(i.diff))
                _ws.append(_row)


    def __get_diff(self, diff_dict):
        _before = None
        _after = None
        _udiff = None
        _tmp_before = ''
        _tmp_after = ''

        if not diff_dict:
            return 'N/A', 'N/A', 'N/A'
        for i in diff_dict:
            if not i:
                return 'N/A', 'N/A', 'N/A'
            if i.get('before') is not None:
                if not isinstance(i.get('before'), str):
                    _tmp_before += str(i.get('before')) + '\n'
                else:
                    _before = i.get('before')
            if i.get('after') is not None:
                if not isinstance(i.get('after'), str):
                    _tmp_after += str(i.get('after')) + '\n'
                else:
                    _after = i.get('after')
            if (_before is not None) and (_after is not None):
                _udiff = "'\n"+"\n".join(unified_diff(_before.split('\n'), _after.split('\n')))  # NOQA
                break

        if _udiff is None:
            if (_tmp_before is not None) and (_tmp_after is not None):
                _before = _tmp_before
                _after = _tmp_after
                _udiff = "'\n"+"\n".join(unified_diff(_before.split('\n'), _after.split('\n')))  # NOQA

        return _before, _after, _udiff


    def _diff_unified(self, diff):
        return str(self.__get_diff(diff)[2])

    def _diff_before(self, diff):
        return str(self.__get_diff(diff)[0])

    def _diff_after(self, diff):
        return str(self.__get_diff(diff)[1])


    def __create_commands_sheet(self):
        _ws = self._wb.create_sheet(title='commands executions')
        _headers = ['Task Name', 'Changed' ,'Result', 'Commands', 'Stdout', 'Stderror']
        _ws.append(_headers)

        for i in self._command_shell_table:
            _row = []
            _row.append(i.name)
            _row.append(i.changed)
            _row.append(i.exec_result)
            _row.append(i.raw_command)
            _row.append(i.stdout)
            _row.append(i.stderr)
            _ws.append(_row)


    def __create_sysctl_sheet(self):
        _ws = self._wb.create_sheet(title='sysctl')
        _headers = ['Task Name', 'Changed', 'Result', 'Sysctl Name', 'Sysctl Value', 'Sysctl File']
        _ws.append(_headers)

        for i in self._sysctl_table:
            _row = []
            _row.append(i.name)
            _row.append(i.changed)
            _row.append(i.exec_result)
            _row.append(i.sysctl_name)
            _row.append(i.sysctl_value)
            _row.append(i.sysctl_file)
            _ws.append(_row)


    def __create_systemd_sheet(self):
        _ws = self._wb.create_sheet(title='systemd related')
        _headers = ['Task Name', 'Changed', 'Result', 'Systemd.service Name', 'Systemd Values']
        _ws.append(_headers)

        for i in self._systemd_table:
            _row = []
            _row.append(i.name)
            _row.append(i.changed)
            _row.append(i.exec_result)
            _row.append(i.systemd_name)
            _row.append(i.systemd_values)
            _ws.append(_row)


    def __create_file_changed_tasks_sheet(self):
        _ws = self._wb.create_sheet(title='File Related Tasks')
        _headers = ['Task Name', 'Changed', 'Result', 'Action','File Path', 'Before', 'After', 'Diff', 'Module Params']
        _ws.append(_headers)

        for i in self._file_changed_tasks_table:
            _row = []
            _row.append(i.name)
            _row.append(i.changed)
            _row.append(i.exec_result)
            _row.append(i.action)
            _row.append(str(i.path))
            _row.append(self._diff_before(i.diff))
            _row.append(self._diff_after(i.diff))
            _row.append(self._diff_unified(i.diff))
            _row.append(i.module_args)
            _ws.append(_row)


    def __create_others_sheet(self):
        _ws = self._wb.create_sheet(title='Other')
        _headers = ['Task Name', 'Changed', 'Result', 'Action', 'Diff', 'Before', 'After' ,'Result Summary']
        _ws.append(_headers)

        for i in self._other_table:
            _row = []
            _row.append(i.name)
            _row.append(i.changed)
            _row.append(i.exec_result)
            _row.append(i.action)
            _row.append(self._diff_unified(i.diff))
            _row.append(self._diff_before(i.diff))
            _row.append(self._diff_after(i.diff))
            _row.append(i.raw_summary)
            _ws.append(_row)

    # look and Feel
    def _adjust_column_width(self):
        for _sheet_name in self._wb.sheetnames:
            _max_holder = dict()
            _sheet = self._wb[_sheet_name]
            for _row in range(_sheet.min_row, _sheet.max_row + 1):
                for _cell in _sheet[_row]:
                    _cell.alignment = Alignment(wrapText=True, vertical='top')
                    _max_width = _max_holder.get(_cell.column)
                    if not _max_width:
                        _max_holder[_cell.column] = len(str(_cell.value))
                    else:
                        if len(str(_cell.value)) > _max_width:
                            _max_holder[_cell.column] = len(str(_cell.value))

            dim_holder = DimensionHolder(worksheet=_sheet)
            for _k, _v in _max_holder.items():
                if _v*1.10 < self.__max_column_width:
                    dim_holder[get_column_letter(_k)] = \
                        ColumnDimension(_sheet, min=_k, max=_k, width=_v*1.10)
                else:
                    dim_holder[get_column_letter(_k)] = \
                        ColumnDimension(_sheet, min=_k, max=_k, width=self.__max_column_width)

            _sheet.column_dimensions = dim_holder
