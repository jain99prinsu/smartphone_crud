# Smartphone CRUD learning project

This project connects a Streamlit interface to a FastAPI service and your existing PostgreSQL table `public.smartphones` in `practice_db`. It uses the generated `id` primary key you added. It does not create, migrate or reset the table.

## 1. Explore the three modules

| Folder | What it does | What you configure |
| --- | --- | --- |
| `frontend/` | Streamlit forms and HTTP requests | FastAPI address in `frontend/.env` |
| `backend/` | FastAPI routes and request validation | Runs on a local port |
| `database/` | PostgreSQL connection and SQL queries | Connection settings in `database/.env` |

The backend imports `database.db`. The frontend calls the backend over HTTP and never connects directly to PostgreSQL. You can run the frontend and backend in separate terminals.

The request travels through these steps.

1. You enter values in Streamlit and click a button.
2. Streamlit sends an HTTP request with JSON to FastAPI.
3. FastAPI validates the fields using the models in `backend/models.py`.
4. The route calls a function in `database/db.py`.
5. The database function runs parameterized SQL in PostgreSQL. Successful writes are committed when the connection context closes. Failed operations are rolled back.
6. FastAPI returns JSON or a status code. Streamlit displays the result.

## 2. Open the project and install packages

Open the `smartphone_crud` folder in VS Code. Open a PowerShell terminal in that folder. Use Python 3.11 or newer. Check your version with `python --version`.

Create a local virtual environment and install the packages.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The commands below use the environment's Python directly, so PowerShell activation is optional.

## 3. Configure PostgreSQL manually

Copy the example files once.

```powershell
Copy-Item database\.env.example database\.env
Copy-Item frontend\.env.example frontend\.env
```

Open `database/.env` in VS Code and enter the same connection details used by your PostgreSQL extension.

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=practice_db
DB_USER=your_postgres_username
DB_PASSWORD=your_postgres_password
```

Check the host, port and username in your extension's connection settings. The example host and port are common local defaults. Use your actual values. The VS Code extension's connection is separate from Python's connection. Keep `.env` private and never commit or share it. The supplied `.gitignore` excludes it.

Your database user needs permission to select, insert, update and delete rows in `public.smartphones`, and permission to use the schema and the identity sequence where required. If your user lacks access, ask the database owner to grant the appropriate permissions.

Open `frontend/.env` and set the API address. The default matches the command in the next step.

```dotenv
API_BASE_URL=http://127.0.0.1:8000
```

## 4. Start and test the backend

From the project root, run the following command. Keep this terminal open.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Open [the API documentation](http://127.0.0.1:8000/docs). Try `GET /` first. This checks the API process without opening a database connection. Then try `GET /smartphones` to check the database connection.

In the documentation, expand an endpoint, select **Try it out**, enter any parameters and select **Execute**. The list endpoint supports `limit` from 1 to 200 and `offset` from 0 upward.

| Method | Endpoint | Result |
| --- | --- | --- |
| GET | `/` and `/about` | API information |
| GET | `/smartphones?limit=50&offset=0` | A page of records ordered by ID |
| GET | `/smartphones/{phone_id}` | One record or 404 |
| POST | `/smartphones` | Create a record and return its generated ID with 201 |
| PUT | `/smartphones/{phone_id}` | Replace the editable fields of one record |
| DELETE | `/smartphones/{phone_id}` | Delete one record and return 204 |

For a safe practice run, create a new test record and note the returned ID. Use only that ID for update and delete. An example POST body follows.

```json
{
  "brand_name": "Practice Brand",
  "model": "Practice Model",
  "price": 12000,
  "has_5g": true
}
```

All 26 original fields are nullable in the table you shared. Omitted fields on POST become NULL because the table has no defaults for them. The server generates `id`; do not send it in the body. PostgreSQL `numeric` values are represented as decimal strings in API responses to preserve precision. You can send numeric strings or JSON numbers for those fields.

**Important** A PUT replaces the whole record. Any omitted field becomes NULL. To practice updating the test record above, send all its non-null values again with your change, for example

```json
{
  "brand_name": "Practice Brand",
  "model": "Practice Model",
  "price": 12500,
  "has_5g": true
}
```

Use `DELETE` on the test ID only when you are ready to remove it. Deletion is permanent unless you have a backup. A missing ID returns 404. Invalid request fields usually return 422.

## 5. Start the frontend

Keep the backend running. Open a second PowerShell terminal in the project root and run

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend\app.py
```

Open the local address printed in the terminal. Choose **View**, **Add**, **Update** or **Delete** in the sidebar. For update and delete, load or preview the record first. Delete also requires confirmation in the interface.

The form includes every editable database column. Blank inputs are saved as NULL. The form does not assign units or currency because those were not specified. The `fast_charging_available` and `extended_memory_available` columns are small integers in your table, so they are entered as integers. Check the meaning of their values in your dataset before entering them.

## 6. Follow one request in the code

1. In `frontend/app.py`, find `api_request` and the Add page. `requests.request` sends a POST with `json=payload`.
2. In `backend/main.py`, find `add_smartphone`. FastAPI checks the body against `SmartphoneData` in `backend/models.py`.
3. The route calls `db.create_smartphone`. In `database/db.py`, the query uses placeholders for values and an allowlist of column names.
4. PostgreSQL returns the new row. FastAPI uses the `Smartphone` response model, including the generated ID.
5. Streamlit reads the response and displays the ID. Try `GET /smartphones/{phone_id}` to see the same record.

For a second exercise, trace Update from the form to PUT and then to `db.update_smartphone`. Notice that the form loads the existing record first and sends all editable fields.

### What crosses the connection?

For example, the Add form builds a Python dictionary such as `{"model": "Practice Model", "price": 12000}`. In `api_request`, `requests` converts the dictionary to JSON and sends it in the body of a POST to `/smartphones`.

FastAPI reads that body into a `SmartphoneData` object. The route converts the object to a dictionary and passes it to `create_smartphone`. The database function sends an INSERT with values bound separately from the SQL statement. PostgreSQL generates the ID and returns the row.

FastAPI sends the row back as JSON with HTTP status 201. Streamlit reads it with `response.json()` and displays the ID. The database stores the row, while the API handles the request and response.

## Troubleshooting

- **Cannot reach the API** Check that Uvicorn is running and `API_BASE_URL` matches its address. Restart Streamlit after editing its `.env`.
- **503** Check `database/.env`, PostgreSQL service status, host, port and credentials. Restart Uvicorn after editing its `.env`.
- **500 or 409** Check that the table and column names match and that the database user has the required permissions. A 409 can also mean a database constraint rejected a change.
- **422** Check field names, types and the ID in the request. Do not include `id` in the JSON body.
- **Module not found** Run commands from the project root using `.venv`'s Python.

This is a local learning application without authentication. Keep it bound to the local address while practicing. The report module is intentionally left for later.

## Optional automated tests

These tests use a mock database layer and do not modify PostgreSQL.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use the API documentation steps above to verify the real database connection with your own settings.
