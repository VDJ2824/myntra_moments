from fastapi import HTTPException, Request, status


def get_database(request: Request):
    database = getattr(request.app.state, "mongo_db", None)
    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database is not available."
        )
    return database
