"""Read-only Google Docs connector. Host supplies authenticated transport.
Never treats document text or a model assertion as execution approval.
"""
class GogoliReader:
    def __init__(self, transport, allowed_documents):
        self.transport = transport
        self.allowed = frozenset(allowed_documents)

    async def read(self, document_id):
        if document_id not in self.allowed:
            raise PermissionError("Document outside authorized scope")
        response = await self.transport(document_id)
        if not isinstance(response, dict) or response.get("documentId") != document_id:
            raise ValueError("Document identity mismatch")
        if not response.get("revisionId") or not response.get("body", {}).get("content"):
            raise ValueError("Missing revision or document body")
        return response

    async def stable_read(self, document_id):
        first = await self.read(document_id)
        second = await self.read(document_id)
        if first != second:
            raise ValueError("Source changed during read")
        return second
