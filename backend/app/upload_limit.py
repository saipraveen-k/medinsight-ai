from fastapi import HTTPException
from starlette.formparsers import MultiPartParser
from starlette.types import ASGIApp, Message, Receive, Scope, Send

FORM_OVERHEAD = 64 * 1024  # room for the form fields around the file


class UploadLimit:
    """Stops reading a request once it is larger than any allowed file.

    Uploads are parsed before a route runs, and the parser moves large files to a temporary file on disk.
    With the size capped here, it can keep every file in memory instead.
    """

    def __init__(self, app: ASGIApp, max_file_mb: int):
        self.app, self.max_file_mb = app, max_file_mb
        self.max_bytes = max_file_mb * 1024 * 1024 + FORM_OVERHEAD
        MultiPartParser.spool_max_size = self.max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        seen = 0

        async def limited() -> Message:
            nonlocal seen
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > self.max_bytes:
                raise HTTPException(413, f"This file is larger than {self.max_file_mb} MB.")
            return message

        await self.app(scope, limited, send)
