#!/usr/bin/python3
"""Build Ansible's static plugin documentation from the packaged SSH plugin."""

from pathlib import Path

import yaml
from ansible.plugins.connection import ssh


metadata = yaml.safe_load(ssh.DOCUMENTATION)
metadata['name'] = 'lxc_ssh'
metadata['short_description'] = 'Run commands in a remote LXC container over SSH'
metadata['description'] = [
    'Run commands in a remote LXC or LXD container through the SSH client.',
    'Transfers use SSH and the container command; SFTP and SCP options do not apply.',
    'By default, lxc is selected before lxc-attach when both are installed.',
]
for option in ('sftp_executable', 'scp_executable', 'scp_extra_args',
               'sftp_extra_args', 'sftp_batch_mode', 'ssh_transfer_method'):
    metadata['options'].pop(option, None)
metadata['options']['lxc_host'] = {
    'description': 'Name of the container on the remote LXC or LXD host.',
    'required': True,
    'vars': [{'name': 'lxc_host'}, {'name': 'lxc_container'}],
    'env': [{'name': 'LXC_HOST'}, {'name': 'LXC_CONTAINER'}],
    'ini': [{'section': 'lxc_ssh_connection', 'key': 'lxc_host'},
            {'section': 'lxc_ssh_connection', 'key': 'lxc_container'}],
}
metadata['options']['lxc_backend'] = {
    'description': 'Choose the remote container backend. Auto prefers LXD when both are installed.',
    'type': 'str',
    'choices': ['auto', 'lxc', 'lxd'],
    'default': 'auto',
    'vars': [{'name': 'lxc_backend'}],
    'env': [{'name': 'ANSIBLE_LXC_BACKEND'}],
    'ini': [{'section': 'lxc_ssh_connection', 'key': 'lxc_backend'}],
}
source = Path('/usr/lib/turnkey-ansible/lxc_ssh.py.in').read_text()
placeholder = '__DOCUMENTATION__'
if source.count(placeholder) != 1:
    raise ValueError('Expected one plugin documentation placeholder')
source = source.replace(placeholder, repr(yaml.safe_dump(metadata, sort_keys=False)))
destination = Path('/usr/share/ansible/plugins/connection/lxc_ssh.py')
destination.unlink(missing_ok=True)
destination.write_text(source)
