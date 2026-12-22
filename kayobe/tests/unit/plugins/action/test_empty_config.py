# Copyright (c) 2026 StackHPC Ltd.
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

import tempfile
import unittest
from unittest import mock

from ansible import errors as ansible_errors

from kayobe.plugins.action import empty_config
from kayobe.plugins.action import template_content


class TestIsEmpty(unittest.TestCase):

    def setUp(self):
        self.maxDiff = None

    def test_empty(self):
        self.assertTrue(empty_config.is_empty(""))

    def test_whitespace(self):
        self.assertTrue(empty_config.is_empty("\n  \n\t\n"))

    def test_comments(self):
        content = "# Ansible managed\n\n  # indented comment\n"
        self.assertTrue(empty_config.is_empty(content))

    def test_content(self):
        content = "# Ansible managed\n\n[DEFAULT]\n"
        self.assertFalse(empty_config.is_empty(content))

    def test_semicolon_comment_not_empty(self):
        # Only '#' comments are considered empty.
        self.assertFalse(empty_config.is_empty("; comment\n"))

    def test_is_empty_file(self):
        with tempfile.NamedTemporaryFile(mode="w") as f:
            f.write("# comment\n")
            f.flush()
            self.assertTrue(empty_config.is_empty_file(f.name))


class TestGetRemoveIfEmpty(unittest.TestCase):

    def test_default(self):
        self.assertFalse(empty_config.get_remove_if_empty({}))

    def test_true(self):
        args = {"remove_if_empty": "yes"}
        self.assertTrue(empty_config.get_remove_if_empty(args))
        # Argument should not be removed.
        self.assertEqual({"remove_if_empty": "yes"}, args)

    def test_invalid(self):
        self.assertRaises(TypeError, empty_config.get_remove_if_empty,
                          {"remove_if_empty": "maybe"})


class TestRemoveDest(unittest.TestCase):

    def test_remove_dest(self):
        action = mock.Mock()
        action._execute_module.return_value = {"changed": True}
        result = empty_config.remove_dest(action, "/dest", {"foo": "bar"})
        expected = {"changed": True, "dest": "/dest",
                    "removed_if_empty": True}
        self.assertEqual(expected, result)
        action._execute_module.assert_called_once_with(
            module_name="ansible.legacy.file",
            module_args={"path": "/dest", "state": "absent"},
            task_vars={"foo": "bar"})


class TestCopyOrRemove(unittest.TestCase):

    def _run(self, content):
        action = mock.Mock()
        action._execute_module.return_value = {"changed": True}
        copy_action = mock.Mock()
        with tempfile.NamedTemporaryFile(mode="w") as f:
            f.write(content)
            f.flush()
            task = mock.Mock()
            task.args = {"src": f.name, "dest": "/dest"}
            loader = mock.Mock()
            loader.get.return_value = copy_action
            proxy = template_content._ActionLoaderProxy(action, loader)
            wrapped = proxy.get("ansible.legacy.copy", task=task)
            result = wrapped.run(task_vars={"foo": "bar"})
        return action, copy_action, result

    def test_copy(self):
        action, copy_action, result = self._run("[DEFAULT]\n")
        copy_action.run.assert_called_once_with(task_vars={"foo": "bar"})
        self.assertEqual(copy_action.run.return_value, result)
        action._execute_module.assert_not_called()

    def test_remove(self):
        action, copy_action, result = self._run("# Ansible managed\n")
        copy_action.run.assert_not_called()
        action._execute_module.assert_called_once_with(
            module_name="ansible.legacy.file",
            module_args={"path": "/dest", "state": "absent"},
            task_vars={"foo": "bar"})
        self.assertTrue(result["removed_if_empty"])

    def test_other_action_not_wrapped(self):
        loader = mock.Mock()
        proxy = template_content._ActionLoaderProxy(mock.Mock(), loader)
        result = proxy.get("ansible.legacy.file", task=mock.Mock())
        self.assertEqual(loader.get.return_value, result)


class TestTemplateContentArgs(unittest.TestCase):

    def test_src_and_content(self):
        action = template_content.ActionModule.__new__(
            template_content.ActionModule)
        action._task = mock.Mock()
        action._task.args = {"src": "a", "content": "b"}
        self.assertRaises(ansible_errors.AnsibleActionFail, action.run)
