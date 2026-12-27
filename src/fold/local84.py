"""Read a user-selected pair once. No model, history, workspace search or writes."""
from pathlib import Path

import files84
import verify72


def _pair(root, names):
    """Keep both verified handles open until both files have been read."""
    with verify72.bound_folder(root):
        paths = [root / name for name in names]
        identities = [verify72._identity(p) for p in paths]
        if identities[0][:2] == identities[1][:2]:
            raise ValueError('Expected distinct inputs')
        with (verify72.bound_input(paths[0], identities[0]) as left,
              verify72.bound_input(paths[1], identities[1]) as right):
            return (verify72.read_exact(left, identities[0]),
                    verify72.read_exact(right, identities[1]))


def result(root: Path, message, *, available):
    """The desktop bridge supplies the verified reader, never the request."""
    return files84.result(message, available=available, read_pair=lambda names: _pair(root, names))


def check_format(root: Path, message, *, available, ticket):
    return files84.check_format(message, workspace=root, ticket=ticket, available=available,
                                read_pair=lambda names: _pair(root, names))
