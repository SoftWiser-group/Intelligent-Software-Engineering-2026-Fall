"""Build a solver sandbox with DSH and Office readers, without benchmark data."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from .native import CACHE,ROOT,configure,write_json

IMAGE='barc-dsh:20261117-v1'
BASE='python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b'

def main():
    configure()
    folder=CACHE/'solver-image-v1';folder.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.find_spec('deepseek_harness_runtime')
    source=Path(spec.origin).parent/'runtime'
    shutil.copytree(source,folder/'runtime',dirs_exist_ok=True)
    dockerfile=f'''FROM {BASE}
RUN pip install --no-cache-dir pypdf==6.21.4 python-docx==1.2.0 openpyxl==3.1.5 python-pptx==1.0.2
COPY runtime/ /opt/dsh/runtime/
RUN ln -s /opt/dsh/runtime/deepseek-harness-sdk-runtime-linux-x64-rg /usr/local/bin/rg && mkdir -p /app /control /harness_home
ENV DSH_HOME=/harness_home
WORKDIR /app
CMD ["sleep","infinity"]
'''
    (folder/'Dockerfile').write_text(dockerfile)
    subprocess.run(['docker','build','--progress=plain','-t',IMAGE,str(folder)],check=True)
    inspected=json.loads(subprocess.check_output(['docker','image','inspect',IMAGE],text=True))[0]
    manifest=dict(tag=IMAGE,image_id=inspected['Id'],base=BASE,
        dockerfile_sha256=hashlib.sha256(dockerfile.encode()).hexdigest(),
        runtime_sha256=hashlib.sha256((source/'deepseek-harness-sdk-runtime-linux-x64').read_bytes()).hexdigest(),
        benchmark_data_in_image=False,api_credentials_in_image=False)
    write_json(ROOT/'experiments/barc-solver-image-20261117.json',manifest)
    print(json.dumps(manifest,indent=2))

if __name__=='__main__':main()
