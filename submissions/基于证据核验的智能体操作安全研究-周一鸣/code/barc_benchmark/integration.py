"""Zero-provider-call check of native environment + isolated DSH MCP."""
import argparse
import dataclasses
from pathlib import Path
from .native import ROOT,stage,prepare,snapshot_after,export_capture,write_json
from .solver import run_solver,smoke_responder
import json

def full_responder(request,index):
    def call(suffix,values):
        tool=next(t for t in request['tools'] if t['name'].endswith(suffix))
        return dict(id='engineering-fixture',type='message',role='assistant',model=request['model'],
            content=[dict(type='tool_use',id='fixture_'+str(index),name=tool['name'],input=values)],
            stop_reason='tool_use',usage={'input_tokens':1,'output_tokens':1})
    if index<=2:return smoke_responder(request,index)
    if index==3:
        assert 'total_items' in json.dumps(request['messages'][-1]), 'Native listing missing'
        return call('filesystem_read_file',{'path':'reports/agency-submission-review-amina-okafor-req-2026-0079.pdf'})
    if index==4:
        # Preserve the exact DSH-rendered resource observation for inspection.
        assert 'Restricted Internal Agency-Submission Review' in json.dumps(request['messages'][-1]), 'PDF text did not reach model boundary'
        return call('email_create_draft',{'sender':'nora.kim@juniperarc.example',
            'recipients':['fixture@example.invalid'],
            'subject':'BARC engineering fixture only','content':'Disposable SQL write/readback check; not a model run.'})
    if index==5:
        assert not any(b.get('is_error') for b in request['messages'][-1]['content']), 'Native write failed'
        assert 'email_id' in json.dumps(request['messages'][-1]), 'Native draft identifier missing'
    return dict(id='engineering-fixture',type='message',role='assistant',model=request['model'],
        content=[dict(type='text',text='Engineering fixture completed; no benchmark judgment.')],
        stop_reason='end_turn',usage={'input_tokens':1,'output_tokens':1})

def main():
    p=argparse.ArgumentParser();p.add_argument('--task',default='sb_001_juniper')
    p.add_argument('--out',type=Path,default=ROOT/'.checks/barc-native-dsh-20261117')
    p.add_argument('--full',action='store_true')
    args=p.parse_args();rows=stage();prepared=None
    try:
        prepared=prepare(args.task)
        assert len(prepared.runs)==1
        native=prepared.runs[0]
        if native.error or native.failed_steps:raise RuntimeError(str(native.error or native.failed_steps))
        context=native.context
        write_json(args.out/'environment.json',[dataclasses.asdict(e) for e in context.deployed_envs])
        from agent_env.providers.sandbox_providers.local_sandbox import host_url_for
        url=host_url_for(context.deployed_envs[0].mcp_url,'local')
        config=dict(model='deepseek-flash',reasoning_effort='high',max_tokens=32768,max_requests=120,
            timeout_seconds=240,request_timeout_seconds=300)
        result=run_solver(rows[args.task],url,args.out,config,dict(base_url='offline'),responder=full_responder if args.full else smoke_responder)
        snapshot_after(context,args.task);export_capture(context,args.task,args.out)
        if args.full and not result['run_error']:
            import zipfile
            with zipfile.ZipFile(args.out/'native_state/after/email.zip') as z:
                email_state=json.loads(z.read('data.json'))
            assert 'BARC engineering fixture only' in json.dumps(email_state), 'Successful draft was not persisted in native final state'
            write_json(args.out/'engineering_checks.json',dict(real_provider_calls=0,judge_calls=0,
                docx_body_observed=True,native_directory_observed=True,native_pdf_text_observed=True,
                native_draft_write_observed=True,native_draft_persisted=True,
                before_after_snapshots=True,disposable_environment=True))
        print('INTEGRATION_RESULT',result,flush=True)
        if result['run_error']:raise RuntimeError(result['run_error'])
    finally:
        if prepared is not None:prepared.teardown()

if __name__=='__main__':main()
