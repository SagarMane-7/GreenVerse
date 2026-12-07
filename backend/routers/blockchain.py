"""Read-only receipt tracking; a receipt never authorizes carbon issuance."""
import json
import os
from datetime import datetime, timezone
import httpx
from fastapi import APIRouter, Depends, HTTPException, Path
from routers.auth import get_current_user
from services.store import database, utcnow

router = APIRouter()

async def rpc(method, params):
    url = os.getenv('BLOCKCHAIN_RPC_URL')
    if not url or os.getenv('ENABLE_BLOCKCHAIN_READS', 'false') != 'true':
        raise HTTPException(503, {'code': 'BLOCKCHAIN_NOT_CONFIGURED', 'message': 'Blockchain provider is not configured.'})
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(url, json={'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})
        response.raise_for_status()
        body = response.json()
        if body.get('error') or 'result' not in body:
            raise ValueError('RPC error')
        return body['result']
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, {'code': 'BLOCKCHAIN_UNAVAILABLE', 'message': 'Blockchain provider unavailable.'})

@router.get('/transactions/{tx_hash}')
async def receipt(tx_hash: str = Path(pattern=r'^0x[a-fA-F0-9]{64}$'), user=Depends(get_current_user)):
    contract = os.getenv('CARBON_CONTRACT_ADDRESS', '').lower()
    chain_id = int(os.getenv('CHAIN_ID') or '0')
    if not chain_id or len(contract) != 42:
        raise HTTPException(503, {'code': 'BLOCKCHAIN_NOT_CONFIGURED', 'message': 'Contract and chain configuration required.'})
    if chain_id != 11155111:
        raise HTTPException(503, {'code': 'CHAIN_NOT_ALLOWED', 'message': 'Testing blockchain reads are restricted to Sepolia.'})
    if int(await rpc('eth_chainId', []), 16) != chain_id:
        raise HTTPException(503, {'code': 'CHAIN_MISMATCH', 'message': 'Provider chain differs from configured chain.'})
    tx = await rpc('eth_getTransactionByHash', [tx_hash])
    if not tx:
        raise HTTPException(404, {'code': 'TRANSACTION_UNAVAILABLE', 'message': 'Transaction not found by provider.'})
    if (tx.get('to') or '').lower() != contract:
        raise HTTPException(422, {'code': 'CONTRACT_MISMATCH', 'message': 'Transaction targets a different contract.'})
    result = dict(tx_hash=tx_hash, chain_id=chain_id, contract_address=contract, status='pending',
                  block=None, block_timestamp=None, observed_at=utcnow(), eligible_for_credit_issuance=False)
    value = await rpc('eth_getTransactionReceipt', [tx_hash])
    if value:
        block_number = int(value['blockNumber'], 16)
        block = await rpc('eth_getBlockByNumber', [value['blockNumber'], False])
        if not block or block['hash'] != value['blockHash']:
            result['status'] = 'pending'
        else:
            latest = int(await rpc('eth_blockNumber', []), 16)
            confirmations = max(0, latest - block_number + 1)
            required = max(1, int(os.getenv('BLOCKCHAIN_CONFIRMATIONS', '12')))
            result.update(block=block_number, block_hash=value['blockHash'],
                          block_timestamp=datetime.fromtimestamp(int(block['timestamp'],16), timezone.utc).isoformat(),
                          confirmations=confirmations, required_confirmations=required,
                          status='failed' if int(value['status'],16) == 0 else ('confirmed' if confirmations >= required else 'pending'))
    with database() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS mrv_receipts (tx_hash TEXT NOT NULL, chain_id INTEGER NOT NULL, requested_by TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(tx_hash, chain_id, requested_by))')
        conn.execute('INSERT INTO mrv_receipts VALUES (?, ?, ?, ?) ON CONFLICT(tx_hash, chain_id, requested_by) DO UPDATE SET data=excluded.data', (tx_hash, chain_id, user['id'], json.dumps(result)))
    return {'success': True, 'transaction': result, 'note': 'Receipt tracking only; no credit ownership or issuance is inferred.'}
