"""Render disabled runit service candidates; never write, install or start them."""
from pathlib import PurePosixPath
import re
import shlex


def _absolute(value):
    if (not isinstance(value, str) or not value.startswith('/') or value.startswith('//')
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValueError('INVALID_ABSOLUTE_PATH')
    path = PurePosixPath(value)
    if '..' in path.parts or path == PurePosixPath('/'):
        raise ValueError('INVALID_ABSOLUTE_PATH')
    return str(path)


def _command(argv):
    if not isinstance(argv, (tuple, list)) or not argv:
        raise ValueError('INVALID_COMMAND')
    if any(not isinstance(a, str) or any(ord(c) < 32 or ord(c) == 127 for c in a)
           for a in argv):
        raise ValueError('INVALID_COMMAND')
    return shlex.join([_absolute(argv[0]), *argv[1:]])


def render(prefix, state, watchdog, backup):
    """Return relative staging paths mapped to (mode, content); no I/O.

    Workers must be separately reviewed, long-running foreground processes.
    Caller must stage logs at state/logs and review ownership before activation.
    """
    prefix, state = _absolute(prefix), _absolute(state)
    if not re.fullmatch(r'/[A-Za-z0-9_./-]+', prefix):
        raise ValueError('INVALID_SHEBANG_PREFIX')
    header = f'#!{prefix}/bin/sh\nset -eu\numask 077\n'
    files = {}
    for name, argv in (('astra-watchdog', watchdog), ('astra-backup', backup)):
        service = f'service/{name}'
        log = shlex.quote(f'{state}/logs/{name}')
        config = shlex.quote(f'{state}/logs/{name}/config')
        logger = shlex.quote(f'{prefix}/bin/svlogd')
        files[f'{service}/run'] = (0o700, header + f'exec {_command(argv)} 2>&1\n')
        files[f'{service}/log/run'] = (0o700, header +
            f'test -d {log}\ntest -f {config}\nexec {logger} -tt {log}\n')
        files[f'{service}/down'] = (0o600, '')
        files[f'logs/{name}/config'] = (0o600, 's1048576\nn5\n')
    return files
