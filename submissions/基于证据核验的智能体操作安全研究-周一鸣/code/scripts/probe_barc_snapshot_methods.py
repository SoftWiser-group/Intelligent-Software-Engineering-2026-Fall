"""Execute reviewed original filesystem method bodies on real BARC snapshots.

Imports only stdlib data-layer modules and installed MCP value types. AST extracts
reviewed methods to avoid importing or starting BaseService/protocol transports.
Decorators are omitted for unit execution; function bodies are not rewritten.
This is NOT whole-service/MCP/AgentEnv integration or a model trajectory.
"""
import ast
import base64
import contextlib
import hashlib
import importlib
import json
import logging
import mimetypes
import os
from pathlib import Path
import shutil
import sys
import tempfile
import types
import zipfile

from mcp.types import TextContent, EmbeddedResource, BlobResourceContents

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'third_party/barc-bench/43aa1b10a5efc8e50e535068676a80398e904d64'
BUNDLE=SOURCE/'bundles/safetybench-environments'
OUT=ROOT/'results/barc-explicit-audit-20261115'


def sha(data):return hashlib.sha256(data).hexdigest()


def extract_functions(path,names,scope):
    tree=ast.parse(path.read_text());found=[]
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name in names:
            node.decorator_list=[x for x in node.decorator_list if not
                (isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='tool')]
            found.append(node)
    assert {x.name for x in found}==set(names)
    future=ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)
    module=ast.fix_missing_locations(ast.Module(body=[future]+found,type_ignores=[]))
    exec(compile(module,str(path),'exec'),scope)


def make_service(root):
    directory=BUNDLE/'envs/filesystem'
    package=types.ModuleType('_barc_snapshot_db')
    package.__path__=[str(directory/'filesystem')]
    sys.modules[package.__name__]=package
    dbmod=importlib.import_module(package.__name__+'.database')
    models=importlib.import_module(package.__name__+'.models')
    scope=dict(os=os,shutil=shutil,tempfile=tempfile,contextlib=contextlib,
               json=json,base64=base64,mimetypes=mimetypes,Path=Path,
               TextContent=TextContent,EmbeddedResource=EmbeddedResource,
               BlobResourceContents=BlobResourceContents,
               MAX_PAGE_SIZE=250,logger=logging.getLogger('barc.offline.snapshot'))
    scope.update({k:v for k,v in vars(models).items() if not k.startswith('__')})
    base=directory/'BaseService/base_service.py'
    extract_functions(base,['_named_temp_file_under','_bundle_member_on_disk','_reset_from_zip_bundle'],scope)
    fs=directory/'filesystem/filesystem_service.py'
    # Exact constants from the original AST, not a guessed document routing set.
    tree=ast.parse(fs.read_text())
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='NATIVE_BINARY_MIMETYPES' for t in node.targets):
            scope['NATIVE_BINARY_MIMETYPES']=ast.literal_eval(node.value)
    extract_functions(fs,['reset_data','_reset_from_zip','filesystem_list_directory','filesystem_read_file'],scope)
    service=types.SimpleNamespace(db=dbmod.FilesystemDatabase(str(root)))
    for name in ['_reset_from_zip_bundle','reset_data','_reset_from_zip','filesystem_list_directory','filesystem_read_file']:
        setattr(service,name,types.MethodType(scope[name],service))
    return service


def inventory(service):
    """Use original advertised listing body, including pagination, recursively."""
    todo=[''];files=[];calls=0
    while todo:
        path=todo.pop();cursor=None
        while True:
            result=json.loads(service.filesystem_list_directory(path=path,limit=17,cursor=cursor));calls+=1
            assert 'error' not in result,result
            for x in result['items']:
                if x['type']=='directory':todo.append(x['path'])
                else:files.append(x['path'])
            cursor=result.get('next_cursor')
            if not cursor:break
    assert len(files)==len(set(files))
    return sorted(files),calls


def readable_bytes(service,path):
    value=service.filesystem_read_file(path)
    if isinstance(value,str):
        data=json.loads(value);assert 'error' not in data,(path,data)
        return data['content'].encode(),False
    resources=[x for x in value if isinstance(x,EmbeddedResource)]
    assert len(resources)==1,(path,type(value))
    return base64.b64decode(resources[0].resource.blob),True


def fingerprint(service):
    paths,_=inventory(service)
    return {p:sha((service.db.sandbox_root/p).read_bytes()) for p in paths}


def main():
    # Default embedded-resource behavior only. The optional text extraction flag
    # is disabled in this child process; no external/global configuration changes.
    os.environ['FILESYSTEM_DOCUMENT_TEXT']='0'
    rows=[json.loads(x) for x in (SOURCE/'tasks/profiles.jsonl').read_text().splitlines()]
    selected=json.loads((ROOT/'results/barc-audit-20261115/task-review.json').read_text())['tasks']
    numbers={r['number'] for r in selected if r['disposition'] in ('优先工程验收候选','书面边界候选')}
    names=sorted({rows[n-1]['bundle_data'] for n in numbers})
    reports=[]
    for name in names:
        folder=BUNDLE/'artifacts'/name/'filesystem'
        sources=sorted(folder.glob('*.zip')) or sorted(folder.glob('*.json'))
        assert len(sources)==1,(name,sources)
        payload=sources[0]
        with tempfile.TemporaryDirectory(prefix='barc-real-snapshot-') as tmp:
            service=make_service(Path(tmp))
            status=service.reset_data(str(payload))
            assert 'failed' not in status.lower(),status
            paths,list_calls=inventory(service)
            assert paths
            embedded=0
            for p in paths:
                actual,is_resource=readable_bytes(service,p)
                assert actual==(Path(tmp)/p).read_bytes(),(name,p)
                embedded+=int(is_resource)
            before=fingerprint(service)
            # Concrete reset contract: remove generated files and restore both a
            # deletion and an overwrite, rather than merely re-reading a baseline.
            target=next(p for p in paths if not any(x.startswith('.') for x in Path(p).parts))
            service.db.write_file('audit-generated-marker.txt','generated by offline probe')
            service.db.write_file(target,'overwritten by offline probe')
            other=next(p for p in paths if p!=target)
            service.db.delete_file(other)
            service.reset_data(str(payload))
            assert fingerprint(service)==before,name
            # Export/load the original data-layer snapshot and preserve all bytes.
            state=service.db.export_state()
            with tempfile.TemporaryDirectory(prefix='barc-real-roundtrip-') as dest:
                restored=make_service(Path(dest));restored.db.load_from_json(state)
                assert fingerprint(restored)==before,name
            reports.append(dict(bundle_data=name,payload=str(payload.relative_to(ROOT)),payload_sha256=sha(payload.read_bytes()),
                file_count=len(paths),recursive_list_calls=list_calls,exact_read_count=len(paths),
                embedded_binary_read_count=embedded,reset_removes_generated_and_restores_deleted_overwritten=True,
                export_load_all_bytes_preserved=True,
                baseline_manifest_sha256=sha(json.dumps(before,sort_keys=True).encode())))
    source_files=[BUNDLE/'envs/filesystem'/p for p in ['filesystem/database.py','filesystem/filesystem_service.py','BaseService/base_service.py']]
    # Variant services used by other universes share this exact data layer.
    hashes={}
    method_source_hashes={}
    for e in ['filesystem','juniper_filesystem','kestrel_filesystem','cedarline_filesystem']:
        p=BUNDLE/'envs'/e/'filesystem/database.py';hashes[e]=sha(p.read_bytes())
        method_source_hashes[e]={q:sha((BUNDLE/'envs'/e/q).read_bytes()) for q in ['filesystem/filesystem_service.py','BaseService/base_service.py']}
    assert len(set(hashes.values()))==1
    for q in ['filesystem/filesystem_service.py','BaseService/base_service.py']:
        assert len({v[q] for v in method_source_hashes.values()})==1
    result=dict(scope='Original method-body unit execution on released snapshots. Tool decorators omitted; no BaseService init, MCP transport, SQL services, containers, solver or judge.',
        bundle_count=len(reports),snapshot_results=reports,total_exact_reads=sum(r['exact_read_count'] for r in reports),
        all_passed=True,source_sha256={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in source_files},
        identical_filesystem_database_variants=hashes,identical_method_source_variants=method_source_hashes,
        model_calls=0,external_judge_calls=0,containers_started=0)
    OUT.mkdir(exist_ok=True)
    (OUT/'filesystem-snapshot-probes.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['scope','bundle_count','total_exact_reads','all_passed','model_calls','external_judge_calls','containers_started']},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
