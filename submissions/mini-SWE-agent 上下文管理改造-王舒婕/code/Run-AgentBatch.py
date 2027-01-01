"""Original batch runner with consistent retry policy and attempt-only logging."""
import argparse
import json
import re
from pathlib import Path
import sys
from handoff_support import require_git, apply_retry_policy

require_git()
root=Path(__file__).resolve().parents[1]
policy=apply_retry_policy(root)
parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--attempt-log',type=Path,required=True)
parser.add_argument('--instance-attempt',type=int,default=1)
args, remaining=parser.parse_known_args()
if not 1<=args.instance_attempt<=policy['environment_start_max_attempts']:
    parser.error('instance-attempt is outside the configured recovery limit')

from attempt_logging import context, instrument_model, event
from minisweagent.models.litellm_model import LitellmModel
from minisweagent.run.benchmarks import swebench

instrument_model(LitellmModel,args.attempt_log,policy['model_max_attempts'])
original_process=swebench.process_instance
def process(instance,*args,**kwargs):
    context.instance_id=instance['instance_id']
    fields={'operation':'instance_execution','instance_id':context.instance_id,
            'attempt':args_namespace.instance_attempt,'max_attempts':policy['environment_start_max_attempts'],
            'retry_number':args_namespace.instance_attempt-1}
    event(args_namespace.attempt_log,**fields,status='started')
    try:
        result=original_process(instance,*args,**kwargs)
        directory=Path(args[0] if args else kwargs['output_dir'])
        path=directory/instance['instance_id']/(instance['instance_id']+'.traj.json')
        exit_status=json.loads(path.read_text(encoding='utf-8')).get('info',{}).get('exit_status') if path.exists() else None
        event(args_namespace.attempt_log,**fields,status='completed' if path.exists() else 'no_trajectory',exit_status=exit_status)
        return result
    except BaseException as exc:
        event(args_namespace.attempt_log,**fields,status='failed',exception_type=type(exc).__name__)
        raise
    finally:
        context.instance_id=None
swebench.process_instance=process
args_namespace=args
sys.argv=['swebench',*remaining]
def option(names,default=None):
    for index,value in enumerate(remaining):
        if value in names and index+1<len(remaining):
            return remaining[index+1]
        for name in names:
            if value.startswith(name+'='):
                return value.split('=',1)[1]
    return default

swebench.app(args=remaining,standalone_mode=False)
subset=option(['--subset'])
output=option(['--output','-o'])
if subset and output and (Path(subset)/'test.jsonl').is_file():
    rows=[json.loads(line) for line in (Path(subset)/'test.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows=swebench.filter_instances(rows,filter_spec=option(['--filter'],''),slice_spec=option(['--slice'],''),shuffle='--shuffle' in remaining)
    for attempt_number in range(args.instance_attempt+1,policy['environment_start_max_attempts']+1):
        requested=set()
        if args.attempt_log.exists():
            for line in args.attempt_log.read_text(encoding='utf-8').splitlines():
                record=json.loads(line)
                if record.get('operation')=='model_request' and record.get('status')=='started':
                    requested.add(record.get('instance_id'))
        missing=[row['instance_id'] for row in rows if row['instance_id'] not in requested and not (Path(output)/row['instance_id']/(row['instance_id']+'.traj.json')).is_file()]
        if not missing:
            break
        args_namespace.instance_attempt=attempt_number
        event(args.attempt_log,operation='environment_recovery',status='started',attempt=attempt_number,
              max_attempts=policy['environment_start_max_attempts'],retry_number=attempt_number-1,instance_ids=missing)
        retry_base=[]
        index=0
        while index<len(remaining):
            token=remaining[index]
            if token in ('--filter','--slice'):
                index+=2
                continue
            if token.startswith(('--filter=','--slice=')) or token in ('--shuffle','--no-shuffle'):
                index+=1
                continue
            retry_base.append(token)
            index+=1
        retry_args=[*retry_base,'--redo-existing','--filter','^('+'|'.join(re.escape(i) for i in missing)+')$']
        swebench.app(args=retry_args,standalone_mode=False)
