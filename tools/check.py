"""Read-only comparison against the selected TOPST main-core configuration."""
from pathlib import Path
import argparse
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def settings(text):
    """Only read simple assignments, without running BitBake or expanding the RHS."""
    entries = {}
    for line in text.replace("\\\n", " ").splitlines():
        match = re.fullmatch(r'\s*(\w+)\s*(?:\?\?=|\?=|\+=|=)\s*"([^"]*)"\s*', line)
        if match:
            key, value = match.groups()
            entries.setdefault(key, []).extend(value.split())
    return entries


def audit(workspace=None):
    config = ROOT / 'config'
    selected = settings((config / 'maincore.conf.example').read_text())
    layers = (config / 'layers.txt').read_text().splitlines()
    refs = dict(line.split() for line in (config / 'layer-revisions.txt').read_text().splitlines())
    errors = []
    for key, expected in [('MACHINE', 'tcc8050-main'), ('DISTRO', 'poky-topst-systemd'),
                          ('PACKAGE_CLASSES', 'package_rpm')]:
        if selected.get(key) != [expected]:
            errors.append('Unexpected ' + key)
    if 'opencv' not in selected.get('CORE_IMAGE_EXTRA_INSTALL', []):
        errors.append('OpenCV selection missing')
    if len(set(layers)) != 11 or len(layers) != 11:
        errors.append('Expected 11 distinct layers')
    if {x.split('/')[0] for x in layers} != set(refs):
        errors.append('Layer/revision mismatch')
    if any(not re.fullmatch('[0-9a-f]{40}', ref) for ref in refs.values()):
        errors.append('Invalid source revision')
    if workspace is None:
        return errors

    yocto = workspace / 'yocto'
    conf = workspace / 'build-main' / 'conf'
    local = settings((conf / 'local.conf').read_text())
    for key, values in selected.items():
        if local.get(key) != values:
            errors.append('Local selection differs for ' + key)
    bblayers = settings((conf / 'bblayers.conf').read_text())
    if bblayers.get('BBLAYERS') != [str(yocto / layer) for layer in layers]:
        errors.append('Check the layer paths and order in bblayers.conf')
    for layer in layers:
        if not (yocto / layer / 'conf/layer.conf').is_file():
            errors.append('Missing layer configuration for ' + layer)
    for name, want in refs.items():
        proc = subprocess.run(['git', '-C', str(yocto / name), 'rev-parse', 'HEAD'],
                              capture_output=True, text=True, check=False)
        if proc.returncode or proc.stdout.strip() != want:
            errors.append('Different or missing revision for ' + name)
    return errors


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--workspace', type=Path, help='TOPST root containing yocto/ and build-main/')
    cli.add_argument('--archive', type=Path, help='An existing build export to list without extracting')
    args = cli.parse_args()
    issues = audit(args.workspace.resolve() if args.workspace else None)
    if args.archive:
        import tarfile
        from collections import Counter
        counts = Counter()
        with tarfile.open(args.archive, 'r|*') as stream:
            for entry in stream:
                if not entry.isfile():
                    continue
                path = entry.name.lstrip('./')
                if not path.startswith('build-main/tmp/deploy/'):
                    continue
                for suffix in ('.rpm', '.cpio', '.manifest'):
                    if path.endswith(suffix):
                        counts[suffix] += 1
                if '/sdk/' in path and 'aarch64' in path and path.endswith('.sh'):
                    counts['sdk'] += 1
        for kind in ('.rpm', '.cpio', '.manifest', 'sdk'):
            print(kind, counts[kind])
            if counts[kind] == 0:
                issues.append('Missing export category ' + kind)
    if issues:
        sys.exit('\n'.join(issues))
    print('PASS', 'workspace and reference' if args.workspace else 'reference data only')
