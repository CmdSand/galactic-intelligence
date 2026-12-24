"""Read-only clean Git checkout identification for candidate builds."""
import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def git_executable():
    git = shutil.which('git')
    if git:
        return git
    root = Path(os.environ.get('LOCALAPPDATA', '')) / 'GitHubDesktop'
    candidates = list(root.glob('app-*/resources/app/git/cmd/git.exe'))
    if candidates:
        return str(max(candidates, key=lambda p: p.stat().st_mtime))
    raise ValueError('Git not found. Build from GitHub Desktop checkout or install Git.')


def source_identity(base=BASE):
    git = git_executable()
    def run(*args):
        return subprocess.check_output([git, '-C', str(base), *args], text=True).strip()
    if Path(run('rev-parse', '--show-toplevel')).resolve() != Path(base).resolve():
        raise ValueError('Build from the repository root.')
    if run('status', '--porcelain', '--untracked-files=all'):
        raise ValueError('Commit or remove local source changes before building.')
    commit = run('rev-parse', 'HEAD')
    tree = run('rev-parse', 'HEAD^{tree}')
    if not all(re.fullmatch(r'[0-9a-f]{40}', value) for value in (commit, tree)):
        raise ValueError('Unexpected Git object identity.')
    return {'commit': commit, 'tree': tree, 'clean_checkout': True,
            'repository': 'https://github.com/CmdSand/galactic-intelligence'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(source_identity(), indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
