"""Single-process development rate and request-size limits."""
import os
import time
from collections import OrderedDict
from starlette.responses import JSONResponse

class RequestLimits:
    def __init__(self, app):
        self.app = app
        self.clients = OrderedDict()

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        max_bytes = int(os.getenv('MAX_UPLOAD_BYTES') or '20971520') * 2 + 1048576
        async def reject(status, code, message):
            await JSONResponse({'success': False, 'error': {'code': code, 'message': message}}, status_code=status)(scope, receive, send)
        headers = dict(scope.get('headers', []))
        try:
            if int(headers.get(b'content-length', b'0')) > max_bytes:
                return await reject(413, 'REQUEST_TOO_LARGE', 'Request exceeds upload limit.')
        except ValueError:
            return await reject(400, 'INVALID_LENGTH', 'Invalid request length.')
        key = scope.get('client', ('unknown',))[0]
        now = time.monotonic()
        count, start = self.clients.pop(key, (0, now))
        count, start = (1, now) if now - start >= 60 else (count + 1, start)
        self.clients[key] = (count, start)
        if len(self.clients) > 10000:
            self.clients.popitem(last=False)
        if count > int(os.getenv('REQUESTS_PER_MINUTE') or '120'):
            return await reject(429, 'RATE_LIMITED', 'Too many requests; retry later.')
        size = 0
        class Oversize(Exception): pass
        async def bounded_receive():
            nonlocal size
            message = await receive()
            size += len(message.get('body', b''))
            if size > max_bytes:
                raise Oversize()
            return message
        try:
            await self.app(scope, bounded_receive, send)
        except Oversize:
            await reject(413, 'REQUEST_TOO_LARGE', 'Request exceeds upload limit.')
