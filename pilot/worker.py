"""Cloudflare sandbox adapter. No public command execution or registry claims."""
from urllib.parse import urlsplit
from workers import WorkerEntrypoint, Response
from source_lock import SourceLock

class UnavailableReceipt:
    def put(self, key, event):
        raise RuntimeError("Durable receipt binding not configured")

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlsplit(str(request.url)).path
        if request.method != "GET":
            return Response.json({"status":"HOLD_PERMISSION"}, status=405)
        if path == "/health":
            return Response.json({"service":"EX PILOT","mode":"sandbox","status":"HOLD","execution_enabled":False})
        if path == "/ready":
            result = SourceLock(lambda tenant, topic: None, UnavailableReceipt()).answer("sandbox","active_domains")
            return Response.json(result, status=503)
        return Response.json({"status":"NOT_FOUND"}, status=404)
