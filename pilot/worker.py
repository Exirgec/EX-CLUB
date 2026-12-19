"""Sandbox only; no public writes or command execution."""
from urllib.parse import urlsplit
from workers import WorkerEntrypoint, Response

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlsplit(str(request.url)).path
        if request.method != "GET":
            return Response.json({"status":"HOLD_PERMISSION"}, status=405)
        if path == "/health":
            return Response.json({"service":"EX PILOT","mode":"sandbox","status":"HOLD","execution_enabled":False})
        if path == "/storage":
            try:
                row = await self.env.EX_BOX.prepare("SELECT COUNT(*) AS n FROM receipts WHERE job_key=?").bind("storage-probe-v1").first("n")
                if row != 1:
                    raise ValueError("Probe absent")
                return Response.json({"storage":"D1","status":"VERIFIED"})
            except Exception:
                return Response.json({"status":"HOLD_RECEIPT"}, status=503)
        if path == "/ready":
            return Response.json({"status":"HOLD_REGISTRY"}, status=503)
        return Response.json({"status":"NOT_FOUND"}, status=404)
