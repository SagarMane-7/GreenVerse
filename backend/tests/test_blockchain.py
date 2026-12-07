from routers import blockchain

def test_unconfigured_chain(client,monkeypatch):
    monkeypatch.delenv('CARBON_CONTRACT_ADDRESS',raising=False)
    assert client.get('/api/blockchain/transactions/0x'+'1'*64).status_code==503

def test_receipt_required_and_persisted(client,monkeypatch):
    from services.store import database
    address='0x'+'a'*40;hash='0x'+'1'*64
    monkeypatch.setenv('CARBON_CONTRACT_ADDRESS',address)
    monkeypatch.setenv('CHAIN_ID','11155111');monkeypatch.setenv('BLOCKCHAIN_CONFIRMATIONS','2')
    responses={'eth_chainId':hex(11155111),'eth_getTransactionByHash':{'to':address},'eth_getTransactionReceipt':None,
               'eth_getBlockByNumber':{'hash':'0xblock','timestamp':hex(1700000000)},'eth_blockNumber':hex(11)}
    async def rpc(method,params): return responses[method]
    monkeypatch.setattr(blockchain,'rpc',rpc)
    path='/api/blockchain/transactions/'+hash
    assert client.get(path).json()['transaction']['status']=='pending'
    responses['eth_getTransactionReceipt']={'blockNumber':hex(10),'blockHash':'0xblock','status':'0x1'}
    result=client.get(path).json()['transaction']
    assert result['status']=='confirmed'
    assert result['block']==10 and result['block_timestamp'].endswith('+00:00')
    assert result['eligible_for_credit_issuance'] is False
    with database() as conn:
        assert conn.execute('SELECT COUNT(*) FROM mrv_receipts').fetchone()[0]==1
    responses['eth_getTransactionReceipt']['status']='0x0'
    assert client.get(path).json()['transaction']['status']=='failed'
    responses['eth_getBlockByNumber']['hash']='0xreorg'
    assert client.get(path).json()['transaction']['status']=='pending'
    responses['eth_chainId']='0x1'
    assert client.get(path).status_code==503
