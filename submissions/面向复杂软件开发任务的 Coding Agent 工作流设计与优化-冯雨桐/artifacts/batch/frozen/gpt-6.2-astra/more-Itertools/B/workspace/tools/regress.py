"""Build and install a local wheel, then run the contract tests against it."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / 'dist'
    output.mkdir(exist_ok=True)
    env = dict(os.environ, PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
               PYTHONDONTWRITEBYTECODE='1')
    with TemporaryDirectory() as folder:
        work = Path(folder)
        project = ROOT
        if find_spec('flit_core') is None:
            # Use the same PEP 621 metadata and package data with the local
            # build tools in offline environments that lack the release backend.
            project = work / 'source'
            project.mkdir()
            shutil.copytree(ROOT / 'more_itertools', project / 'more_itertools',
                            ignore=shutil.ignore_patterns('__pycache__'))
            for name in ('README.rst', 'LICENSE'):
                shutil.copy2(ROOT / name, project / name)
            config = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
            config = config.replace('flit_core.buildapi', 'setuptools.build_meta').replace(
                'requires = ["flit_core>=3.12,<4"]', 'requires = ["setuptools>=61", "wheel"]')
            config += '''
[tool.setuptools]
packages = ["more_itertools"]
[tool.setuptools.package-data]
more_itertools = ["py.typed", "*.pyi"]
[tool.setuptools.dynamic]
version = {attr = "more_itertools.__version__"}
'''
            (project / 'pyproject.toml').write_text(config, encoding='utf-8')
            print('Building offline with setuptools from staged project metadata.', flush=True)
        wheels = work / 'wheels'
        subprocess.run([sys.executable, '-m', 'pip', 'wheel', '--no-build-isolation',
                        '--no-deps', '--wheel-dir', str(wheels), str(project)],
                       check=True, cwd=work, env=env)
        wheel, = wheels.glob('*.whl')
        shutil.copy2(wheel, output / wheel.name)
        install = work / 'installed'
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-deps', '--target',
                        str(install), str(wheel)], cwd=work, env=env, check=True)
        # Isolated mode omits both the checkout and ambient site packages.
        runner = '''
import doctest, pathlib, sys, unittest
sys.path.insert(0, sys.argv[1])
import more_itertools as mi
from importlib.metadata import version
assert pathlib.Path(mi.__file__).resolve().is_relative_to(pathlib.Path(sys.argv[1]))
assert version('More-Itertools') == mi.__version__ == '10.8.0'
assert all(hasattr(mi, name) for name in mi.__all__)
root = pathlib.Path(sys.argv[2])
suite = unittest.defaultTestLoader.discover(str(root / 'tests'))
suite.addTests(doctest.DocFileSuite(str(root / 'README.rst'), module_relative=False))
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
'''
        subprocess.run([sys.executable, '-I', '-S', '-B', '-c', runner,
                        str(install), str(ROOT)], cwd=work, env=env, check=True)
        print('Verified wheel:', output / wheel.name)


if __name__ == '__main__':
    main()
