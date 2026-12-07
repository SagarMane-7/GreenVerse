"""Authenticated rewards ledger backed by the shared datastore."""
import uuid
from services.store import database, utcnow

ACTION_POINTS={'carbon_offset':50,'calculator_use':10,'water_calculation':15,'plastic_calculation':15,'ai_tool_use':20,'investment':30,'energy_savings':25}
BADGES={'carbon_saver':('Carbon Saver',100),'green_champion':('Green Champion',1000),'sustainability_hero':('Sustainability Hero',5000)}

def _badges(points): return [key for key,(_,threshold) in BADGES.items() if points>=threshold]
def get(user_id):
    with database() as conn: row=conn.execute('SELECT * FROM rewards WHERE user_id=?',(user_id,)).fetchone()
    if not row:return {'user_id':user_id,'ecoPoints':0,'badges':[],'rank':0,'actions':[],'source':'DATABASE'}
    return {'user_id':user_id,'ecoPoints':row['points'],'badges':_badges(row['points']),'rank':row['points'],'actions':[],'updated_at':row['updated_at'],'source':'DATABASE'}

def award(user_id,action,amount,entity_id):
    if action not in ACTION_POINTS: raise ValueError('Unsupported rewards action')
    points=ACTION_POINTS[action]*amount
    duplicate=False
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        duplicate=bool(conn.execute('SELECT 1 FROM reward_events WHERE user_id=? AND action=? AND entity_id=?',(user_id,action,entity_id)).fetchone())
        if not duplicate:
            now=utcnow(); conn.execute('INSERT INTO rewards(user_id,points,updated_at) VALUES (?,?,?) ON CONFLICT(user_id) DO UPDATE SET points=points+excluded.points,updated_at=excluded.updated_at',(user_id,points,now))
            conn.execute('INSERT INTO reward_events(id,user_id,action,entity_id,points,created_at) VALUES (?,?,?,?,?,?)',(str(uuid.uuid4()),user_id,action,entity_id,points,now))
    result=get(user_id); result.update(points_earned=0 if duplicate else points,idempotent=duplicate); return result
