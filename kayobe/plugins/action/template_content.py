# Copyright (c) 2025 StackHPC Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

import os
import tempfile

from ansible.module_utils.common.text.converters import to_bytes
from ansible.plugins.action.template import ActionModule as TemplateBase

from ansible import errors as ansible_errors

from kayobe.plugins.action import empty_config


class _CopyOrRemove(object):
    """Wraps a copy action, removing dest instead if src is empty."""

    def __init__(self, action, copy_action, task):
        self._action = action
        self._copy_action = copy_action
        self._task = task

    def run(self, *args, **kwargs):
        src = self._task.args.get("src")
        if src and empty_config.is_empty_file(src):
            task_vars = kwargs.get("task_vars")
            dest = self._task.args.get("dest")
            return empty_config.remove_dest(self._action, dest, task_vars)
        return self._copy_action.run(*args, **kwargs)


class _ActionLoaderProxy(object):
    """Action loader that wraps copy actions with _CopyOrRemove."""

    def __init__(self, action, action_loader):
        self._action = action
        self._action_loader = action_loader

    def get(self, name, *args, **kwargs):
        result = self._action_loader.get(name, *args, **kwargs)
        if result is not None and name.rsplit(".", 1)[-1] == "copy":
            result = _CopyOrRemove(self._action, result, kwargs["task"])
        return result

    def __getattr__(self, name):
        return getattr(self._action_loader, name)


class _SharedLoaderProxy(object):
    """Shared plugin loader proxy with a wrapped action loader."""

    def __init__(self, action, shared_loader_obj):
        self._shared_loader_obj = shared_loader_obj
        self.action_loader = _ActionLoaderProxy(
            action, shared_loader_obj.action_loader)

    def __getattr__(self, name):
        return getattr(self._shared_loader_obj, name)


class ActionModule(TemplateBase):
    """Decorates template action to support using content parameter

    Also supports the remove_if_empty parameter. If true and the templated
    output is empty or contains only comments, the destination file is
    removed rather than written.
    """

    def run(self, *args, **kwargs):
        module_args = self._task.args
        if "src" in module_args and "content" in module_args:
            raise ansible_errors.AnsibleActionFail(
                "Invalid argument: content and src are mutually exclusive."
            )
        if "content" not in module_args and "src" not in module_args:
            raise ansible_errors.AnsibleActionFail(
                "Invalid argument: You must speicfy either content or src"
            )

        remove_if_empty = empty_config.get_remove_if_empty(module_args)
        module_args.pop(empty_config.ARG, None)

        # The template action renders the template, then passes the result
        # to the copy action. Intercept the copy so that we can check the
        # rendered output.
        shared_loader_obj = self._shared_loader_obj
        if remove_if_empty:
            self._shared_loader_obj = _SharedLoaderProxy(
                self, shared_loader_obj)
        try:
            if "src" in module_args:
                return super().run(*args, **kwargs)

            with tempfile.NamedTemporaryFile() as fp:
                content = module_args.pop("content", "")
                fp.write(to_bytes(content))
                fp.flush()
                tempfile_path = os.path.join(tempfile.gettempdir(),
                                             str(fp.name))
                module_args["src"] = tempfile_path
                return super().run(*args, **kwargs)
        finally:
            self._shared_loader_obj = shared_loader_obj
