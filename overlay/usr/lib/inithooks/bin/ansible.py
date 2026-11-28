#!/usr/bin/python3
# Copyright (c) 2010 Alon Swartz <alon@turnkeylinux.org>
# Added ssh keygen using same password. 2013 John Carver <dude4linux@gmail.com>
#
"""Set account password and generate ssh key

Arguments:
    username      username of account to set password for

Options:
    -p --pass=    if not provided, will ask interactively
"""

import sys
import getopt
import subprocess
from subprocess import PIPE
import signal
import os
import pwd
import tempfile
import hashlib
import shutil
from pathlib import Path
import bcrypt

from libinithooks.dialog_wrapper import Dialog
from mysqlconf import MySQL


def fatal(s):
    print("Error:", s, file=sys.stderr)
    sys.exit(1)


def usage(s=None):
    if s:
        print("Error:", s, file=sys.stderr)
    print(f"Syntax: {sys.argv[0]} <username> [options]", file=sys.stderr)
    print(__doc__, file=sys.stderr)
    sys.exit(1)


def main():
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        opts, args = getopt.gnu_getopt(sys.argv[1:], "hp:", ['help', 'pass='])
    except getopt.GetoptError as e:
        usage(e)

    if len(args) != 1:
        usage()

    username = args[0]
    password = ""
    for opt, val in opts:
        if opt in ('-h', '--help'):
            usage()
        elif opt in ('-p', '--pass'):
            password = val

    if not password:
        d = Dialog('TurnKey Linux - First boot configuration')
        password = d.get_password(
            f"{username.capitalize()} Password",
            f"Please enter new password for the {username} user account. This password"
            " will also be used for the Sempahore 'admin' user.")

    command = ["chpasswd"]
    input = ":".join([username, password])

    salt = bcrypt.gensalt()
    hashpass = bcrypt.hashpw(password.encode('utf8'), salt).decode('utf8')

    m = MySQL()
    m.execute('UPDATE semaphore.user SET password=%s WHERE id=1;', (hashpass,))

    p = subprocess.Popen(command, stdin=PIPE, shell=False)
    p.stdin.write(input.encode())
    p.stdin.close()
    err = p.wait()
    if err:
        fatal(err)

    # Headless provisioning may already have generated a key. Create the
    # replacement separately so ssh-keygen never blocks on an overwrite
    # prompt and an unsuccessful generation leaves the previous key intact.
    user = pwd.getpwnam(username)
    ssh_dir = Path(user.pw_dir) / '.ssh'
    ssh_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chown(ssh_dir, user.pw_uid, user.pw_gid)
    key = ssh_dir / 'id_rsa'
    previous = Path('/run/turnkey-ansible-previous.pub')
    old_public = key.with_suffix('.pub')
    managed = Path('/var/lib/turnkey-ansible/key.sha256')
    with tempfile.TemporaryDirectory(prefix='.turnkey-key-', dir=ssh_dir) as temp:
        os.chown(temp, user.pw_uid, user.pw_gid)
        new_key = Path(temp) / 'id_rsa'
        try:
            result = subprocess.run(['runuser', '-u', username, '--', 'ssh-keygen', '-q',
                                     '-b', '4096', '-t', 'rsa', '-f', str(new_key),
                                     '-N', password], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, check=False)
        except OSError:
            fatal('Unable to start SSH key generation')
        if result.returncode:
            fatal('Unable to generate the Ansible SSH key')
        old_hash = hashlib.sha256(old_public.read_bytes()).hexdigest() if old_public.exists() else None
        was_managed = managed.exists() and managed.read_text().strip() == old_hash
        if key.exists() and not was_managed:
            # Preserve an existing key supplied by the administrator.
            fd, backup_name = tempfile.mkstemp(prefix='id_rsa.turnkey-backup-', dir=ssh_dir)
            os.close(fd)
            backup = Path(backup_name)
            shutil.copy2(key, backup)
            if old_public.exists():
                shutil.copy2(old_public, str(backup) + '.pub')
        if was_managed:
            previous.write_text(old_public.read_text())
            previous.chmod(0o600)
        else:
            previous.unlink(missing_ok=True)
        os.replace(new_key, key)
        os.replace(new_key.with_suffix('.pub'), old_public)
        managed.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        managed.write_text(hashlib.sha256(old_public.read_bytes()).hexdigest() + '\n')
        managed.chmod(0o600)


if __name__ == "__main__":
    main()
