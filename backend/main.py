from fastapi import FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse
import psycopg

from backend.models import Smartphone, SmartphoneData
from database import db

app = FastAPI(title="Smartphone CRUD API", version="1.0.0")


@app.exception_handler(db.DatabaseConfigurationError)
def configuration_error(request: Request, exc: db.DatabaseConfigurationError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(psycopg.Error)
def database_error(request: Request, exc: psycopg.Error):
    # Do not return connection details or raw SQL errors to the client.
    if isinstance(exc, psycopg.IntegrityError):
        return JSONResponse(status_code=409, content={"detail": "Database constraint prevented this change."})
    if isinstance(exc, psycopg.DataError):
        return JSONResponse(status_code=400, content={"detail": "A value is outside the database's allowed range or type."})
    if isinstance(exc, psycopg.OperationalError):
        return JSONResponse(status_code=503, content={"detail": "Cannot connect to PostgreSQL. Check database settings and server status."})
    return JSONResponse(status_code=500, content={"detail": "Database operation failed. Check the table and database permissions."})


@app.get("/")
def hello():
    return {"message": "Smartphone Management System"}


@app.get("/about")
def about():
    return {"message": "Manage smartphones in practice_db using this API."}


@app.get("/smartphones", response_model=list[Smartphone])
def view_smartphones(
    limit: int = Query(50, ge=1, le=200, description="Maximum rows to return"),
    offset: int = Query(0, ge=0, description="Number of rows to skip"),
):
    return db.list_smartphones(limit, offset)


@app.get("/smartphones/{phone_id}", response_model=Smartphone)
def view_smartphone(phone_id: int = Path(..., ge=1, description="Smartphone ID")):
    phone = db.get_smartphone(phone_id)
    if phone is None:
        raise HTTPException(status_code=404, detail="Smartphone not found.")
    return phone


@app.post("/smartphones", response_model=Smartphone, status_code=201)
def add_smartphone(phone: SmartphoneData):
    return db.create_smartphone(phone.model_dump(exclude_unset=True))


@app.put("/smartphones/{phone_id}", response_model=Smartphone)
def edit_smartphone(phone: SmartphoneData, phone_id: int = Path(..., ge=1)):
    # PUT replaces the entire record. Omitted fields become NULL.
    updated = db.update_smartphone(phone_id, phone.model_dump())
    if updated is None:
        raise HTTPException(status_code=404, detail="Smartphone not found.")
    return updated


@app.delete("/smartphones/{phone_id}", status_code=204)
def remove_smartphone(phone_id: int = Path(..., ge=1)):
    deleted = db.delete_smartphone(phone_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Smartphone not found.")
    return Response(status_code=204)
