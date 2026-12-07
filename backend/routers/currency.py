from fastapi import APIRouter, Depends, HTTPException
from routers.auth import get_current_user
from services.currency import CurrencyService
router=APIRouter()

@router.get('/{target}')
async def rate(target: str,user=Depends(get_current_user)):
    try: return await CurrencyService().rate(target.upper())
    except ValueError: raise HTTPException(422, {'code':'INVALID_CURRENCY','message':'Supported currencies: USD, INR, EUR, GBP.'})
