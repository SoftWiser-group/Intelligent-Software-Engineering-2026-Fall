"""Verify a saved demo directory from raw observations/logs; no subprocesses."""
from pathlib import Path
import argparse, hashlib, json

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    args=parser.parse_args(); root=args.directory
    def read(path):return json.loads(path.read_text())
    inputs=read(root/'inputs.json'); summary=read(root/'summary.json'); rows=read(root/'results.json')
    assert len(rows)==len(inputs['cases'])==summary['cases']==7
    assert summary['process_executions']==28 and summary['metadata']==inputs['metadata']
    assert inputs['metadata']['model_api_calls']==0 and inputs['metadata']['controlled_fixture']
    assert hashlib.sha256((Path(__file__).parent/'demo.py').read_bytes()).hexdigest()==inputs['metadata']['script_sha256']
    for name,digest in inputs['fixture_hashes'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
    by_id={r['id']:r for r in rows}
    expected={c['id']:c['exit'] for c in inputs['cases']}
    for row in rows:
        assert set(row['arms'])=={'native','baseline','patched','bypass'}
        native=row['arms']['native'];patched=row['arms']['patched']
        assert native['exit']==expected[row['id']]
        assert patched['exit']==native['exit'] and patched['observation']==native['observation']
        for arm,r in row['arms'].items():
            area=root/'runs'/row['id']/arm
            assert read(area/'observation.json')==r['observation']
            assert r['observation']['exit']==r['exit']
            assert len((area/'stdout.txt').read_bytes())==r['stdout_bytes']
            assert len((area/'stderr.txt').read_bytes())==r['stderr_bytes']
            assert r['exit_matches']==(r['exit']==native['exit'])
            assert r['argv_matches']==(r['observation']['args']==native['observation']['args'])
            assert r['strict_match']==(r['exit']==native['exit'] and r['observation']==native['observation'])
            if r['rewrite'] is not None:
                assert r['rewrite']==read(area/'rewrite.json') and r['rewrite']['exit'] in (0,1)
    for case,exits in [('false_failure',[0,1,0]),('false_success',[1,0,1]),('cwd_import',[0,2,0])]:
        r=by_id[case]['arms']; arms=['native','baseline','patched']
        assert [r[a]['exit'] for a in arms]==exits
        origins=[r[a]['observation']['origin'] for a in arms]
        assert origins==(['A','A','A'] if case=='cwd_import' else ['A','B','A'])
    r=by_id['cwd_import']['arms']
    assert len({r[a]['observation']['executable'] for a in ('native','baseline','patched')})==1
    assert summary['patched_strict_matches']==7 and summary['all_checks_passed']
    print(json.dumps({'verified':True,'platform':summary['metadata']['platform'],
        'cases':7,'process_executions':28,'patched_strict_matches':7,
        'false_success_and_failure_reproduced':True,'same_interpreter_import_regression_reproduced':True,
        'raw_observations_and_log_sizes_checked':True},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
