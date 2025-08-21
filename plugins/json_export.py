import os
import json
from datetime import *
from distutils.util import strtobool

from ansible.parsing.ajson import AnsibleJSONEncoder
from ansible.plugins.callback.default import CallbackModule as Base

DOCUMENTATION = '''
    name: json_export
    type: stdout
    short_description: Also export results into a JSON file if specified.
    version_added: historical
    description:
        - Export results into a JSON file (specified at JSON_EXPORT_PATH).
        - Envionment variables
          - JSON_EXPORT_PATH (path)
          - JSON_EXPORT_RAW (bool. append raw result and raw task_fields)
          - JSON_EXPORT_CHANGED_ONLY(bool. omit non-changed results)
    extends_documentation_fragment:
      - default_callback
    requirements:
      - set as stdout in configuration
'''

class CallbackModule(Base):

    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = 'stdout'
    CALLBACK_NAME = 'json_export'

    def __init__(self):
        super(CallbackModule, self).__init__()
        self._results = []
        self._servers = {}
        _default_output_path="/tmp/results_" + datetime.now().strftime("%Y%m%d_%H%M%S") +".json"
        self._output_to = os.getenv('JSON_EXPORT_PATH', _default_output_path)
        self._append_raw = strtobool(os.getenv('JSON_EXPORT_RAW', 'False'))
        self._changed_only = strtobool(os.getenv('JSON_EXPORT_CHANGED_ONLY', 'True'))

    def v2_playbook_on_task_start(self, task, is_conditional):
        super(CallbackModule, self).v2_playbook_on_task_start(task, is_conditional)
        self._results.append({ 'name': task.get_name(), 'items': [] })

    def v2_runner_on_ok(self, result):
        super(CallbackModule, self).v2_runner_on_ok(result)
        self._append_result('ok', result)

    def v2_runner_on_failed(self, result, ignore_errors=False):
        super(CallbackModule, self).v2_runner_on_failed(result)
        self._append_result('failed', result)

    def v2_runner_on_skipped(self, result):
        super(CallbackModule, self).v2_runner_on_skipped(result)
        self._append_result('skipped', result)

    def v2_runner_on_unreachable(self, result):
        super(CallbackModule, self).v2_runner_on_unreachable(result)
        self._append_result('unreachable', result)

    def _append_result(self, result_type, result):
        if self._changed_only and not result.is_changed():
            return
        _ret = {}

        last_result = self._results[-1]['items']
        host_name = result._host.get_name()

        raw_result = result._result
        task_fields = result._task_fields

        summary = self._get_summary(result, task_fields)

        _ret = {
            'host_name': host_name,
            'type': result_type,
            'result_summary': summary
        }

        if self._append_raw:
            _ret['raw_result'] = raw_result
            _ret['raw_task_fields'] = task_fields

        last_result.append(_ret)

        self._servers[host_name] = True

    def _get_summary(self, result, task_fields):
        ret = {}

        summary_attrs = [ "changed", "start", "end", "stdout", "stdout_lines", \
                          "stderr", "stderr_lines", "name"]

        _result = result._result

        for key in summary_attrs:
            if key in _result:
                ret[key] = _result.get(key)

        action = self._get_action(task_fields)
        ret['action'] = action

        if result.is_changed():
            action_affects = _result.get('invocation')
            ret['action_affects'] = action_affects

            if _result.get('diff'):
                ret['diff'] = _result.get('diff')
        return ret

    def _get_action(self, task_fields):
        _action = task_fields.get('action')
        if _action:
            return _action.split('.')[-1]
        return None

    # def _get_action_affects(self, action, results):
    #     ret = {}
    #     if action == 'lineinfile' or action == 'blockinfile':
    #         ret['path'] = self.dig(results, ['invocation','module_args', 'path'])
    #         return ret
    #     elif action == 'command' or action == 'shell' :
    #         ret['raw_params'] = self.dig(results, ['invocation','module_args', '_raw_params'])
    #     elif action == '':
    #         pass

    def _dig(self, obj, *keys, error=False):
        keys = list(keys)
        if isinstance(keys[0], list):
            return dig(obj, *keys[0], error=error)

        if isinstance(obj, dict) and keys[0] in obj or \
           isinstance(obj, list) and keys[0] < len(obj):
            if len(keys) == 1:
                return obj[keys[0]]
            return dig(obj[keys[0]], *keys[1:], error=error)

        if hasattr(obj, keys[0]):
            if len(keys) == 1:
                return getattr(obj, keys[0])
            return dig(getattr(obj, keys[0]), *keys[1:], error=error)

        if error:
            raise KeyError(keys[0])

        return None

    def v2_playbook_on_stats(self, stats):
        super(CallbackModule, self).v2_playbook_on_stats(stats)
        if self._output_to:
            with open(self._output_to, "w") as f:
                json.dump({
                    'results': self._results,
                    'host_names': list(self._servers.keys())
                }, f, cls=AnsibleJSONEncoder, indent=2, ensure_ascii=False, sort_keys=True)
