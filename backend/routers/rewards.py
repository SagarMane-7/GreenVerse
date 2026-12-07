"""Rewards endpoints backed by the shared database; no JSON file storage."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from routers.auth import get_current_user
from services.rewards_store import get, award, BADGES
from services.store import database
router=APIRouter()

class UpdateRewardsRequest(BaseModel):
    action_type:str=Field(alias='type',min_length=1,max_length=50)
    amount:int=Field(default=1,gt=0,le=1000)
    entity_id:uuid.UUID|None=None

@router.post('/update')
def update(req:UpdateRewardsRequest,user=Depends(get_current_user)):
    try: return {'success':True,'data':award(user['id'],req.action_type,req.amount,str(req.entity_id or uuid.uuid4()))}
    except ValueError as exc: raise HTTPException(422,{'code':'INVALID_REWARDS_ACTION','message':str(exc)})

@router.get('/user/{user_id}')
def user_rewards(user_id:str,user=Depends(get_current_user)):
    if user_id!=user['id']: raise HTTPException(403,{'code':'FORBIDDEN','message':'Own rewards only.'})
    return {'success':True,'data':get(user_id)}

@router.get('/leaderboard')
def leaderboard(limit:int=Query(100,ge=1,le=100),user=Depends(get_current_user)):
    with database() as conn: rows=conn.execute('SELECT user_id,points,updated_at FROM rewards ORDER BY points DESC LIMIT ?',(limit,)).fetchall()
    return {'success':True,'leaderboard':[{'user_id':r['user_id'],'ecoPoints':r['points'],'rank':i+1,'updated_at':r['updated_at']} for i,r in enumerate(rows)],'source':'DATABASE'}

@router.get('/badges')
def badges(user=Depends(get_current_user)):
    return {'success':True,'badges':[{'id':key,'name':name,'points_required':threshold} for key,(name,threshold) in BADGES.items()]}
