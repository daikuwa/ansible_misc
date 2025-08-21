import os
import sys
import logging
import fire

from datetime import datetime, timezone

sys.path.append(os.path.join(os.path.dirname(__file__), 'lib'))

from .lib.task import *
from .lib.xlsx_dumper import *

def dump(input_path, output_path = None):
    _data = TaskResultLoader.load(input_path)
    if output_path:
        _out_file = output_path
    else:
        _date = datetime.now().strftime("%Y%m%d_%H%M%S")
        _out_file = '/tmp/stig_hardening_check_' + _date + '.xlsx'

    dumper = XlsxDumper(_data, _out_file)
    dumper.dump()

def main():
    fire.Fire({'dump': dump})
