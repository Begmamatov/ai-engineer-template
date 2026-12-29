"""Compare committed OpenAPI JSON and Flyway migrations with the Git baseline."""
import json
import os
from pathlib import Path
import subprocess
import sys

CONTRACT = 'contracts/openapi.json'
MIGRATIONS = 'backend/src/main/resources/db/migration'
METHODS = {'get','put','post','delete','patch','head','options','trace'}


def compatible(old, new):
    errors = []
    def check(before, after, path, request=False):
        if not isinstance(before, dict) or not isinstance(after, dict):
            if before != after:
                errors.append(path)
            return
        for key in ('type','format','$ref'):
            if before.get(key) != after.get(key):
                errors.append(path + '/' + key)
        a, b = [set(x.get('required', [])) for x in (before, after)]
        if (b-a if request else a-b):
            errors.append(path + '/required')
        if 'enum' in before and 'enum' in after:
            a,b = set(before['enum']),set(after['enum'])
            if (a-b if request else b-a):
                errors.append(path + '/enum')
        for k,v in before.get('properties',{}).items():
            check(v,after.get('properties',{}).get(k),path+'/'+k,request)
        if 'items' in before:
            check(before['items'],after.get('items'),path+'[]',request)

    for path, item in old.get('paths',{}).items():
        for method in METHODS.intersection(item):
            name = method.upper()+' '+path
            a = item[method]
            b = new.get('paths',{}).get(path,{}).get(method)
            if not b:
                errors.append(name)
                continue
            if a.get('operationId') != b.get('operationId'):
                errors.append(name+' operationId')
            params = {(p.get('in'),p.get('name')) for p in a.get('parameters',[]) if p.get('required')}
            for p in b.get('parameters',[]):
                if p.get('required') and (p.get('in'),p.get('name')) not in params:
                    errors.append(name+' required parameter')
            req = b.get('requestBody',{})
            if req.get('required') and not a.get('requestBody',{}).get('required'):
                errors.append(name+' required body')
            for media, part in a.get('requestBody',{}).get('content',{}).items():
                check(part.get('schema',{}),req.get('content',{}).get(media,{}).get('schema'),name+' request',True)
            for status, response in a.get('responses',{}).items():
                updated = b.get('responses',{}).get(status)
                if updated is None:
                    errors.append(name+' '+status)
                    continue
                for media,part in response.get('content',{}).items():
                    check(part.get('schema',{}),updated.get('content',{}).get(media,{}).get('schema'),name+' '+status)
    for name, schema in old.get('components',{}).get('schemas',{}).items():
        if schema != new.get('components',{}).get('schemas',{}).get(name):
            errors.append('Review changed shared schema: '+name)
    return sorted(errors)


def baseline(ref):
    def git(*args):
        return subprocess.check_output(['git',*args])
    sha = git('rev-parse','--verify','--end-of-options',ref+'^{commit}').decode().strip()
    names = git('ls-tree','-r','--name-only','-z',sha,'--',CONTRACT,MIGRATIONS).decode().split('\0')
    errors = []
    for name in filter(None,names):
        if name != CONTRACT and not name.endswith('.sql'):
            continue
        previous = git('show',sha+':'+name)
        if not Path(name).is_file():
            errors.append('Removed '+name)
        elif name == CONTRACT:
            errors.extend(compatible(json.loads(previous),json.loads(Path(name).read_text())))
        elif previous != Path(name).read_bytes():
            errors.append('Published migration changed: '+name)
    return errors


if __name__ == '__main__':
    ref = sys.argv[1] if len(sys.argv)>1 else os.environ.get('BASE_SHA')
    if not ref or ref == '0'*40:
        print('No previous revision for this first push')
    else:
        problems = baseline(ref)
        if problems:
            sys.exit('COMPAT-01\n'+'\n'.join(problems))
        print('PASS compatibility')
