"""Structured future-run attempt records; does not alter model inputs/results."""
from datetime import datetime, timezone
import functools
import json
from pathlib import Path
import threading
import uuid

_lock=threading.Lock()
context=threading.local()

def event(path, **fields):
    record={'timestamp_utc':datetime.now(timezone.utc).isoformat(), **fields}
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with _lock, path.open('a',encoding='utf-8',newline='\n') as stream:
        stream.write(json.dumps(record)+'\n')

def instrument_model(model_class, path, max_attempts):
    original_query=model_class.query
    original_attempt=model_class._query

    @functools.wraps(original_query)
    def query(self,*args,**kwargs):
        context.query_id=uuid.uuid4().hex
        context.attempt=0
        return original_query(self,*args,**kwargs)

    @functools.wraps(original_attempt)
    def attempt(self,*args,**kwargs):
        context.attempt=getattr(context,'attempt',0)+1
        fields={'operation':'model_request','query_id':getattr(context,'query_id',None),
                'instance_id':getattr(context,'instance_id',None),'attempt':context.attempt,
                'max_attempts':max_attempts,'retry_number':context.attempt-1,
                'model':self.config.model_name}
        event(path,**fields,status='started')
        try:
            response=original_attempt(self,*args,**kwargs)
        except BaseException as exc:
            event(path,**fields,status='failed',exception_type=type(exc).__name__)
            raise
        event(path,**fields,status='succeeded')
        return response

    model_class.query=query
    model_class._query=attempt

    def restore():
        model_class.query=original_query
        model_class._query=original_attempt
    return restore
