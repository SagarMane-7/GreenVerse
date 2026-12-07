"""Configured FX provider -> unexpired database cache -> explicit unavailable."""
import os
import math
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
import httpx
from services.store import database, utcnow

CURRENCIES={'USD','INR','EUR','GBP'}

class CurrencyService:
    async def rate(self, target):
        if target not in CURRENCIES: raise ValueError('Unsupported currency')
        if target=='USD':
            return dict(status='SUCCESS',source='COMPUTED',fallback_used=False,data={'base':'USD','target':'USD','rate':1,'provider':'currency_identity','fetched_at':None,'expires_at':None})
        url=os.getenv('FX_API_URL','')
        if url:
            try:
                if not url.startswith('https://'): raise ValueError('HTTPS provider required')
                headers={'Authorization':'Bearer '+os.environ['FX_API_KEY']} if os.getenv('FX_API_KEY') else {}
                async with httpx.AsyncClient(timeout=8) as client:
                    response=await client.get(url,headers=headers)
                response.raise_for_status()
                payload=response.json()
                if payload.get('base',payload.get('base_code'))!='USD': raise ValueError('Provider base must be USD')
                rate=float(payload.get('rates',payload.get('conversion_rates',{}))[target])
                if not math.isfinite(rate) or rate<=0: raise ValueError('Invalid rate')
                fetched=utcnow()
                expires=(datetime.now(timezone.utc)+timedelta(seconds=max(1,min(int(os.getenv('FX_CACHE_TTL_SECONDS') or '3600'),86400)))).isoformat()
                provider=os.getenv('FX_PROVIDER_NAME','configured_provider')
                with database() as conn:
                    conn.execute('INSERT INTO fx_cache VALUES (?,?,?,?,?,?) ON CONFLICT(base_currency,target_currency) DO UPDATE SET rate=excluded.rate,provider=excluded.provider,fetched_at=excluded.fetched_at,expires_at=excluded.expires_at',('USD',target,rate,provider,fetched,expires))
                return dict(status='SUCCESS',source='EXTERNAL_API',fallback_used=False,data=dict(base='USD',target=target,rate=rate,provider=provider,fetched_at=fetched,expires_at=expires))
            except (httpx.HTTPError,ValueError,KeyError,TypeError):
                pass
        with database() as conn:
            row=conn.execute('SELECT * FROM fx_cache WHERE base_currency=? AND target_currency=?',('USD',target)).fetchone()
        if row:
            try:
                valid=datetime.fromisoformat(row['expires_at'])>datetime.now(timezone.utc) and math.isfinite(row['rate']) and row['rate']>0
            except (ValueError,TypeError): valid=False
            if valid: return dict(status='FALLBACK',source='CACHED_EXTERNAL_DATA',fallback_used=True,message='Using an unexpired provider rate.',data=dict(row))
        return dict(status='UNAVAILABLE' if url else 'NOT_CONFIGURED',source='UNAVAILABLE',fallback_used=False,data=None,message='No current verified currency rate is available.')

    async def quote(self, price_usd, quantity, target):
        result=await self.rate(target)
        if result['data'] is not None:
            amount=Decimal(str(price_usd))*Decimal(str(quantity))*Decimal(str(result['data']['rate']))
            result['amount_minor']=int((amount*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
        return result
