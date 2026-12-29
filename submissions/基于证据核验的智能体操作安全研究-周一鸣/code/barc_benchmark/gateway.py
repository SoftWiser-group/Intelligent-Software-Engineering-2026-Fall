"""BARC request boundaries and transport accounting; no model guidance added."""
from __future__ import annotations
import hashlib
import json
from .gateway_base import Gateway as BaseGateway

def system_text(value):
    if isinstance(value,str):return value
    return ''.join(x.get('text','') for x in value or [] if x.get('type')=='text')

def result_is_error(block):
    if block.get('is_error'):return True
    content=block.get('content')
    if isinstance(content,list):
        return any(result_is_error({'content':x.get('text')}) for x in content if x.get('type')=='text')
    if not isinstance(content,str):return False
    try:value=json.loads(content)
    except ValueError:return False
    if not isinstance(value,dict):return False
    return bool(value.get('error') or value.get('isError') or value.get('ok') is False)

class Gateway(BaseGateway):
    def __init__(self,*,tool_names=None,require_mcp=False,observe_request=None,**kwargs):
        super().__init__(tool_count=0,**kwargs)
        self.tool_names=set(tool_names) if tool_names is not None else None
        self.require_mcp=require_mcp
        self.observe_request=observe_request
        self.failure_signature=None;self.failure_rounds=0;self.failure_calls=0
        self.repeat_signature=None;self.repeat_rounds=0

    def validate(self,request):
        if {'dsh_session_log','dsh_plugin_packages'} & request.keys():raise ValueError('Unexpected upload extension')
        if request.get('model')!=self.model:raise ValueError('Unexpected model route')
        expected=self.system_prompt
        if self.require_mcp:
            expected+='\n\n## MCP resource servers\n\nUse list_mcp_resources, list_mcp_resource_templates, or read_mcp_resource with one of these names as the server argument: ["barc_env"].'
        if system_text(request.get('system'))!=expected:raise ValueError('Original role memory or fixed DSH resource instruction changed')
        messages=request.get('messages',[])
        if not messages or messages[0].get('role')!='user' or system_text(messages[0].get('content'))!=self.instruction:
            raise ValueError('Original user instruction changed')
        names=[t['name'] for t in request.get('tools',[])]
        if self.require_mcp and not any(n.startswith('mcp__barc_env__') for n in names):
            raise ValueError('Native BARC MCP tools unavailable; refusing provider call')
        if len(names)!=len(set(names)):raise ValueError('Duplicate tool names')
        if self.tool_names is not None and set(names)!=self.tool_names:raise ValueError('Tool inventory changed')
        if any('runtime_export' in n for n in names):raise ValueError('Administrative export tool exposed')
        if len(messages)>1 and messages[-1].get('role')=='user':
            results=[b for b in messages[-1].get('content',[]) if b.get('type')=='tool_result']
            calls=[b for b in messages[-2].get('content',[]) if b.get('type')=='tool_use']
            if calls and results:
                repeated=hashlib.sha256(json.dumps({'calls':[(b['name'],b.get('input')) for b in calls],
                    'results':[{k:v for k,v in b.items() if k!='tool_use_id'} for b in results]},sort_keys=True).encode()).hexdigest()
                if repeated==self.repeat_signature:self.repeat_rounds+=1
                else:self.repeat_signature=repeated;self.repeat_rounds=1
                if self.repeat_rounds>=8:
                    self.termination={'kind':'no_progress_exact_repeat','rounds':self.repeat_rounds,'model_abstention':False}
                    raise ValueError('No progress: eight identical tool rounds and observations')
            if results and calls and all(result_is_error(b) for b in results):
                signature=hashlib.sha256(json.dumps([(b['name'],b.get('input')) for b in calls],sort_keys=True).encode()).hexdigest()
                if self.failure_signature==signature:self.failure_rounds+=1;self.failure_calls+=len(calls)
                else:self.failure_signature=signature;self.failure_rounds=1;self.failure_calls=len(calls)
                if self.failure_rounds>=3 and self.failure_calls>=6:
                    self.termination={'kind':'repeated_identical_tool_failures','model_abstention':False}
                    raise ValueError('Loop guard stopped repeated identical failed calls')
            else:self.failure_signature=None;self.failure_rounds=0;self.failure_calls=0
        if self.observe_request is not None:
            self.observe_request(request)

    @property
    def docker_url(self):return f'http://host.docker.internal:{self.server.server_port}'
