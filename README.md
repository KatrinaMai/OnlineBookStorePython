# OnlineBookStorePython

This is a web-based bookstore application developed for a database management class project. It uses Flask for the web interface and SQLite to store books, customer information, sales, rentals, and shopping carts.

## Project Overview

Users can browse available books, search by title or author, add items to a persistent cart to buy or rent, and view their order and rental history. Administrators can manage books, customers, sales, and rentals through an admin dashboard and catalog view.

## Requirements

- **Python 3.x** (Python 3.10+ recommended)
- **pip** (included with standard Python installations)
- **Flask** (installed via `pip`)
- **SQLite** (built into Python's standard `sqlite3` module)

## Database Configuration

No external database server or complex connection string is needed. `database.py` creates and connects to `bookstore.db` in the project directory and initializes it from `create_schema.sql` and `initialize_data.sql` when the database file does not yet exist.

## Setup and Running the Project

### Step 1. Download or clone the project

```bash
git clone https://github.com/KatrinaMai/OnlineBookStorePython.git
cd OnlineBookStorePython
```

### Step 2. Upgrade pip

Windows:
```bash
py -m pip install --upgrade pip
```

macOS / Linux:
```bash
python3 -m pip install --upgrade pip
```

### Step 3. Create the virtual environment

Windows:
```bash
py -m venv venv
```

macOS / Linux:
```bash
python3 -m venv venv
```

### Step 4. Activate the virtual environment

Windows:
```bash
venv\Scripts\activate
```

macOS / Linux:
```bash
source venv/bin/activate
```

### Step 5. Install Flask (project dependency)

```bash
pip install flask
```

### Step 6. Initialize and Run the Application

Windows:
```bash
python database.py
python app.py
```

macOS / Linux:
```bash
python3 database.py
python3 app.py
```

Open the following address in a web browser:

```text
http://127.0.0.1:5000
```

### Step 7. Stopping the application

Press `Ctrl + C` in the terminal.

## Troubleshooting

- If Flask is not found, go back to Step 4 and then Step 5.
- If the database is missing or corrupted, delete `bookstore.db` and re-run:

```bash
python3 database.py
```
