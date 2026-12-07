"""Private Supabase originals/derivatives; local files are dev storage or a cache."""
import copy
import os
import mimetypes
from pathlib import Path
from urllib.parse import quote
import httpx
from fastapi import HTTPException
from services.persistence import backend_name


def settings():
    url=os.getenv('SUPABASE_URL','').rstrip('/')
    key=os.getenv('SUPABASE_SERVICE_KEY','')
    bucket=os.getenv('SUPABASE_EVIDENCE_BUCKET','greenverse-evidence')
    if not url or not key:
        raise HTTPException(503, {'code':'STORAGE_NOT_CONFIGURED','message':'Private evidence storage is not configured.'})
    return url,key,bucket


def paths(value):
    if isinstance(value,dict):
        for k,v in value.items():
            if (k.endswith('_path') or k=='path') and isinstance(v,str) and Path(v).is_file(): yield v
            elif isinstance(v,(dict,list)): yield from paths(v)
    elif isinstance(value,list):
        for item in value: yield from paths(item)


from concurrent.futures import ThreadPoolExecutor, as_completed

def persist_assets(audit, owner):
    if backend_name() != 'supabase':
        audit['storage_status']='LOCAL_DEVELOPMENT'
        return
    url,key,bucket=settings()
    objects={}
    
    def upload_file(path, client):
        object_key=f'{owner}/{audit["audit_id"]}/{Path(path).name}'
        with open(path,'rb') as original:
            response=client.post(f'{url}/storage/v1/object/{quote(bucket)}/{quote(object_key)}',
                headers={'apikey':key,'Authorization':f'Bearer {key}','Content-Type':mimetypes.guess_type(path)[0] or 'application/octet-stream','x-upsert':'false'},
                content=original.read())
        response.raise_for_status()
        return path, object_key

    try:
        with httpx.Client(timeout=45) as client:
            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = {executor.submit(upload_file, path, client): path for path in set(paths(audit))}
                for future in as_completed(futures):
                    path, object_key = future.result()
                    objects[path] = object_key
    except httpx.HTTPStatusError as e:
        if e.response.status_code in (401, 403):
            raise HTTPException(503, {'code':'STORAGE_UNAUTHORIZED','message':'Private evidence storage authentication failed.'})
        raise HTTPException(503, {'code':'STORAGE_UPLOAD_FAILED','message':'Evidence could not be persisted to private storage.'})
    except Exception:
        raise HTTPException(503, {'code':'STORAGE_UPLOAD_FAILED','message':'Evidence could not be persisted to private storage.'})
    audit['storage_objects']=objects
    audit['storage_status']='SUPABASE_PRIVATE'


def hydrate_assets(audit, root):
    """Called only after ownership/reviewer authorization, including for PDFs."""
    objects=audit.get('storage_objects',{})
    if not objects: return audit
    url,key,bucket=settings()
    copies={}
    root=Path(root).resolve()
    
    def download_file(old, object_key, client):
        target=root/Path(old).name
        if not target.is_relative_to(root): raise ValueError('Invalid evidence path')
        response=client.get(f'{url}/storage/v1/object/authenticated/{quote(bucket)}/{quote(object_key)}',headers={'apikey':key,'Authorization':f'Bearer {key}'})
        response.raise_for_status()
        target.write_bytes(response.content)
        return old, str(target)

    try:
        with httpx.Client(timeout=45) as client:
            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = {executor.submit(download_file, old, object_key, client): old for old, object_key in objects.items()}
                for future in as_completed(futures):
                    old, target_str = future.result()
                    copies[old] = target_str
    except httpx.HTTPStatusError as e:
        if e.response.status_code in (401, 403):
            raise HTTPException(503, {'code':'STORAGE_UNAUTHORIZED','message':'Private evidence storage authentication failed.'})
        raise HTTPException(503, {'code':'STORAGE_UNAVAILABLE','message':'Private evidence storage is unavailable.'})
    except Exception:
        raise HTTPException(503, {'code':'STORAGE_UNAVAILABLE','message':'Private evidence storage is unavailable.'})
    
    def replace(value):
        if isinstance(value,dict): return {k:replace(v) for k,v in value.items()}
        if isinstance(value,list): return [replace(v) for v in value]
        return copies.get(value,value) if isinstance(value,str) else value
    return replace(copy.deepcopy(audit))
