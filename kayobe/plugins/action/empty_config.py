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

"""Helpers for action plugins supporting the remove_if_empty argument.

When remove_if_empty is true, a configuration file whose generated content is
empty, or contains only blank lines and '#' comments, is not written. Any
existing file at the destination is removed instead. This avoids generating
files that would override a more useful default, for example a Kolla Ansible
provided configuration file.
"""

from ansible.module_utils.parsing.convert_bool import boolean


ARG = "remove_if_empty"


def get_remove_if_empty(args):
    """Return the value of the remove_if_empty argument in args."""
    return boolean(args.get(ARG, False), strict=True)


def is_empty(content):
    """Return whether content is empty or contains only '#' comments."""
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return False
    return True


def is_empty_file(path):
    """Return whether the local file at path is empty or only comments."""
    with open(path, "r") as f:
        return is_empty(f.read())


def remove_dest(action, dest, task_vars):
    """Ensure that dest is absent on the target host.

    :param action: The ActionBase instance to execute the module with.
    :param dest: Path to the file to remove.
    :param task_vars: Task variables.
    :returns: The result of the file module.
    """
    result = action._execute_module(
        module_name="ansible.legacy.file",
        module_args={"path": dest, "state": "absent"},
        task_vars=task_vars)
    result["dest"] = dest
    result["removed_if_empty"] = True
    return result
