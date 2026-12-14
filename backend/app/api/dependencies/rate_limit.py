from fastapi import HTTPException, Request, status


def get_client_identifier(request: Request) -> str:
    if request.client is None or not request.client.host:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Client identification is unavailable.",
        )

    return request.client.host