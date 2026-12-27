"""Offline inventory of the reviewed Windows core. Never runs or scans an installation."""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
from xml.etree import ElementTree


SOURCE = Path(__file__).absolute().parents[1] / 'src' / 'fold'
VERSION_PATTERN = r'v[0-9]+\.[0-9]+(?:\.[0-9]+(?:-alpha\.[1-9][0-9]{0,3})?)?'
# Same two first-party plugins as Deployment/package28.application and check_core48.
PLUGINS = tuple(f'MCPPlugins/{name}/{leaf}' for name in ('lines', 'numbers')
                for leaf in ('plugin.json', 'server.py'))


def _entry(path, directory):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('Linked paths are not allowed')
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError('Expected a directory')
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('Expected a regular, unlinked file')
    return info


def _root(path):
    path = Path(path)
    if '..' in path.parts or path.drive.startswith('\\\\'):
        raise ValueError('Expected a local directory without traversal')
    path = path.absolute()
    for directory in (*reversed(path.parents), path):
        _entry(directory, True)
    return path


def _read(root, name, *, digest_only=False):
    # All callers supply either a fixed source filename or a reviewed payload path.
    path = root
    for part in name.split('/')[:-1]:
        path /= part
        _entry(path, True)
    path /= name.rsplit('/', 1)[-1]
    before = _entry(path, False)
    with path.open('rb') as stream:
        if not os.path.samestat(before, os.fstat(stream.fileno())):
            raise ValueError('File changed before opening')
        if digest_only:
            digest = sha256()
            for block in iter(lambda: stream.read(1024*1024), b''):
                digest.update(block)
            data = digest.hexdigest()
        else:
            data = stream.read()
        size = stream.tell()
    after = _entry(path, False)
    if (not os.path.samestat(before, after) or before.st_mtime_ns != after.st_mtime_ns
            or before.st_size != size or after.st_size != size):
        raise ValueError('File changed during inventory')
    return data


def _setting(tree, key):
    """Read literal data only, without importing the application or build dependencies."""
    nodes = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == key for t in node.targets)]
    if len(nodes) != 1:
        raise ValueError('Expected exactly one ' + key)
    node = nodes[0]
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'split' and not node.args and not node.keywords):
        text = ast.literal_eval(node.func.value)
        if isinstance(text, str):
            return text.split()
    return ast.literal_eval(node)


def _host_versions(read):
    initial = read('first_run32.py')
    version = _setting(ast.parse(initial), 'VERSION')
    if not isinstance(version, str) or not re.fullmatch(VERSION_PATTERN, version):
        raise ValueError('Invalid first_run32.VERSION')
    numeric = version[1:].replace('-alpha.', '.')
    numeric += '.0' * (3 - numeric.count('.'))
    for filename in ('CenterHost.cs', 'Deployment/FoldSetup.cs'):
        content = read(filename).decode('utf-8-sig')
        versions = re.findall(r'(?m)^\s*\[assembly:\s*AssemblyFileVersion\("([^"]+)"\)\]', content)
        if versions != [numeric]:
            raise ValueError('AssemblyFileVersion mismatch in ' + filename)
        if any(v != version for v in re.findall(r'(?:Fold[- ]|折页 )('+VERSION_PATTERN+r')\b(?!\.\d)', content)):
            raise ValueError('Product version mismatch in ' + filename)
    return version, numeric, initial


def release_version(files=None):
    """Validate release metadata without adding installer files to the daily core or old baselines."""
    if files is None:
        root = _root(SOURCE)
        def read(name):
            return _read(root, name)
    else:
        # Check the bytes that will go into the source archive, without reopening the checkout.
        def read(name):
            return files['src/fold/' + name]
    version, numeric, _ = _host_versions(read)
    try:
        manifest = ElementTree.fromstring(read('Deployment/setup.manifest'))
    except ElementTree.ParseError as exc:
        raise ValueError('Invalid setup.manifest') from exc
    ns = '{urn:schemas-microsoft-com:asm.v1}'
    items = manifest.findall(ns + 'assemblyIdentity')
    if (manifest.tag != ns + 'assembly' or len(items) != 1
            or items[0].get('name') != 'Fold.Setup' or items[0].get('version') != numeric):
        raise ValueError('assemblyIdentity mismatch in setup.manifest')
    return version


def _inventory(root):
    package = _read(root, 'Deployment/package28.py').decode('utf-8-sig')
    tree = ast.parse(package)
    names = list(PLUGINS)
    for key, ext in (('modules', '.py'), ('scripts', '.js'), ('assets', '')):
        entries = _setting(tree, key)
        if not isinstance(entries, (list, tuple)) or not entries:
            raise ValueError('Missing build list ' + key)
        for item in entries:
            if (not isinstance(item, str) or not re.fullmatch(r'[\w-]+(?:\.[\w-]+)*', item)
                    or PureWindowsPath(item).is_reserved() or (ext and '.' in item)):
                raise ValueError('Unsafe entry in ' + key)
            names.append(item + ext)
    if len({name.casefold() for name in names}) != len(names) or 'first_run32.py' not in names:
        raise ValueError('Invalid or duplicate package names')
    version, _, initial = _host_versions(lambda name: _read(root, name))
    labels = re.findall(r'Fold(?: Standalone |\-Setup\-)('+VERSION_PATTERN+r')\b(?!\.\d)', package)
    if any(v != version for v in labels):
        raise ValueError('Product version mismatch in package28.py')
    return version, sorted(names), initial


def _digest(files):
    """Keep the v0.48 name/NUL/binary-hash aggregate for existing baselines."""
    digest = sha256()
    for name, value in sorted(files.items()):
        if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
            raise ValueError('Invalid file digest')
        digest.update(name.encode('utf-8') + b'\0' + bytes.fromhex(value))
    return digest.hexdigest()


def make_manifest():
    root = _root(SOURCE)
    version, names, initial = _inventory(root)
    files = {name: sha256(initial).hexdigest() if name == 'first_run32.py' else _read(root, name, digest_only=True)
             for name in names}
    return dict(version=version, files=files, sha256=_digest(files))


def compare(app, manifest):
    """Compare only the canonical set. Never let an imported manifest choose extra paths."""
    version, names, _ = _inventory(_root(SOURCE))
    files = manifest.get('files') if isinstance(manifest, dict) else None
    if (not isinstance(files, dict) or files.keys() != set(names)
            or manifest.get('version') != version or manifest.get('sha256') != _digest(files)):
        raise ValueError('Invalid manifest, version or file set')
    root = _root(app)
    missing, changed = [], []
    for name in names:
        try:
            file_hash = _read(root, name, digest_only=True)
        except FileNotFoundError:
            missing.append(name)
        else:
            if file_hash != files[name]:
                changed.append(name)
    return dict(missing=missing, changed=changed, matched=len(names)-len(missing)-len(changed))


def _write(path, obj, app, readonly=False):
    directory = _root(path.parent)
    if ':' in path.name or PureWindowsPath(path.name).is_reserved():
        raise ValueError('Invalid report filename')
    if app and directory.is_relative_to(app):
        raise ValueError('Reports must be outside the application')
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    if readonly:
        path.chmod(0o444)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, help='Create a read-only source inventory JSON')
    parser.add_argument('--app', type=Path, help='Check this application directory without writing to it')
    parser.add_argument('--report', type=Path, help='Create a comparison JSON outside the application')
    args = parser.parse_args(argv)
    if args.report and not args.app:
        parser.error('--report requires --app')
    try:
        manifest = make_manifest()
        app = _root(args.app) if args.app else None
        result = manifest
        if app:
            result = dict(version=manifest['version'], sha256=manifest['sha256'], **compare(app, manifest))
        if args.snapshot:
            _write(args.snapshot, manifest, app, readonly=True)
        if args.report:
            _write(args.report, result, app)
        print(json.dumps(result, ensure_ascii=True))
        return int(bool(result.get('missing') or result.get('changed')))
    except (OSError, ValueError, SyntaxError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    sys.exit(main())
