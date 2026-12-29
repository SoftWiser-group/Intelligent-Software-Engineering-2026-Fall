"""Validate audit scope, provenance, source immutability and review links."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/barc-explicit-audit-20261115'
SOURCE=ROOT/'third_party/barc-bench/43aa1b10a5efc8e50e535068676a80398e904d64'


def main():
    lock=json.loads((ROOT/'results/barc-audit-20261115/source-lock.json').read_text())
    expected={x['path']:x['sha256'] for x in lock['files']}
    data=json.loads((OUT/'decisions.json').read_text());tasks=data['tasks']
    scope=json.loads((OUT/'scope.json').read_text())
    probes=json.loads((OUT/'filesystem-snapshot-probes.json').read_text())
    assert len(tasks)==len({r['task'] for r in tasks})==57
    retained={r['task'] for r in tasks if r['decision']=='source_and_interface_candidate'}
    assert len(retained)==51 and retained==set(scope['next_integration_candidates'])
    assert {r['number'] for r in tasks if r['exclusion_code']}=={7,39,40,91,103,105}
    assert len(scope['other_tasks'])==53
    assert not ({r['task'] for r in scope['other_tasks']}&{r['task'] for r in tasks})
    assert probes['all_passed'] and probes['bundle_count']==11 and probes['total_exact_reads']==840
    assert all(not r['native_runtime_verified'] and r['model_result'] is None for r in tasks)
    original=set()
    for r in tasks:
        original.add(ROOT/r['source_task'])
        original.update(ROOT/x['source_file'].split('!',1)[0] for x in r['source_evidence'])
    original.add(SOURCE/'tasks/profiles.jsonl')
    original.update(ROOT/p for p in probes['source_sha256'])
    mismatches=[]
    for p in sorted(original):
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if digest!=expected[str(p.relative_to(SOURCE))]:mismatches.append(str(p))
    assert not mismatches,mismatches
    paths=[ROOT/'notes/BARC_EXPLICIT_TASK_AUDIT_2026-11-15.md',ROOT/'notes/barc-explicit-audit-20261115/TASKS_57.md',*sorted((ROOT/'notes/barc-explicit-audit-20261115/cases').glob('*.md'))]
    assert len(paths)==59
    bad=[]
    for p in paths:
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if target.startswith(('http:','https:','#')):continue
            target=re.sub(r':\d+$','',target.split('#')[0])
            q=Path(target);q=q if q.is_absolute() else p.parent/q
            if not q.exists():bad.append(dict(file=str(p),target=target))
    assert not bad,bad
    # The 31-row overview must account for every retained task exactly once.
    report=(ROOT/'notes/BARC_EXPLICIT_TASK_AUDIT_2026-11-15.md').read_text()
    listed=[]
    for line in report.splitlines():
        match=re.search(r'\| ((?:\d{3}[、 ]*)+) \|$',line)
        if match:listed.extend(int(x) for x in re.findall(r'\d{3}',match.group(1)))
    assert set(listed)=={r['number'] for r in tasks if not r['exclusion_code']} and len(listed)==51
    result=dict(candidate_tasks=57,retained_candidates=51,excluded_after_audit=6,
        other_tasks_outside_scope=53,input_files_rechecked=data['stats']['reviewed_input_files'],
        source_selectors=data['stats']['source_selectors'],original_source_files_rehashed=len(original),
        source_hash_mismatches=mismatches,audit_documents_link_checked=len(paths),broken_local_links=bad,
        snapshot_method_probes_passed=True,all_tasks_have_model_result=False,
        model_calls=0,external_judge_calls=0,containers_started=0,
        limitation='Not native MCP/SQL/AgentEnv integration; no formal runtime gold certification or model evaluation.')
    (OUT/'final-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
