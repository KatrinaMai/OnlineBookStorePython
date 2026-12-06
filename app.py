from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import query_db, execute_db, init_db
import sqlite3

app = Flask(__name__)

# Required for Flask sessions and flash messages.
app.config["SECRET_KEY"] = "online-bookstore"

# Makes login status and cart count available to every HTML page
@app.context_processor
def inject_global():
    """
    This method makes global variables (login status, username, name, user type, 
    and cart count) available to every rendered template
    """

    cart_count = 0

    if "customer_id" in session:
        result = query_db(
            """
            SELECT COUNT(*) AS count
            FROM Cart
            WHERE customerID = ?
            """,
            (session["customer_id"],),
            one=True
        )

        if result["count"]:
            cart_count = result["count"]

    return {
        "logged_in": "customer_id" in session,
        "current_username": session.get("username"),
        "current_name": session.get("name"),
        # For the HTML file, distinguish between user and admin.
        "current_user_type": session.get("user_type"),
        "cart_count": cart_count
    }


@app.route("/")
def index():
    """
    This method displays the home page, listing all available books.
    Allows to search books by book title and its author
    """

    search_query = request.args.get("q", "").strip()

    if search_query:
        search_pattern = f"%{search_query}%"
        allBooks = query_db(
            """
            SELECT *
            FROM Book
            WHERE LOWER(title) LIKE LOWER(?)
                OR LOWER(author) LIKE LOWER(?)
            ORDER BY title
            """,
            (search_pattern, search_pattern)
        )
    else:
        allBooks = query_db("SELECT * FROM Book ORDER BY title")

    return render_template("index.html", books=allBooks)


@app.route("/logout")
def logout():
    """
    This method logs the user out by clearing the session,
    and redirecting to the home page.
    """

    session.clear()
    return redirect(url_for("index"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """
    This method handles login process via GET and POST methods.
    Shows a warning when the username or password is incorrect.
    Redirects admin to the admin dashboard, and customer to their account page.
    """

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        
        customer = query_db(
            """
            SELECT * 
            FROM Customer 
            WHERE username = ?
            """,
            (username,), one=True
        )

        if customer and customer["password"] == password:
            # store the user's information in the session
            session["customer_id"] = customer["customerID"]
            session["username"] = customer["username"]
            session["name"] = customer["firstName"]
            session["user_type"] = customer["type"]

            if customer["type"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("account"))
        flash("Incorrect username or password.")
        
    return render_template("login.html")


@app.route("/create-account", methods=["GET", "POST"])
def create_account():
    """
    This method handles sign in account process.
    Validate form data, check for duplicate usernames, 
    warns users when the username is already used.
    and inserts the new user.
    """

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        first_name = request.form.get("firstName", "").strip()
        last_name = request.form.get("lastName", "").strip()


        if not username or not password or not first_name or not last_name:
            flash("Please fill in all required fields.")
            return render_template("create_account.html")

        if password != confirm_password:
            flash("Passwords do not match. Please try again.")
            return render_template("create_account.html")

        existing_customer = query_db(
            """
            SELECT customerID 
            FROM Customer 
            WHERE username = ?
            """,
            (username,), one=True
        )

        if existing_customer:
            flash(
                "This username is already being used. "
                "Please choose another username."
            )
            return render_template("create_account.html")

        # Insert a new customer into the database
        execute_db(
            """
            INSERT INTO Customer
            (username, password, firstName, lastName, type)
            VALUES (?, ?, ?, ?, ?)
            """,
            (username, password, first_name, last_name, "customer")
        )

        flash("Account created successfully. Please log in.")
        return redirect(url_for("login"))

    return render_template("create_account.html")


@app.route("/account")
def account():
    """
    This method displays the logged-in customer's dashboard.
    Redirects unauthenticated users to login, and amin users to admin dashboard.
    """

    # If the user is not logged in, ask them to login
    if "customer_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))

    if session.get("user_type") != "customer":
        flash("Access denied. This page is for customer accounts only.", "error")
        return redirect(url_for("admin_dashboard"))

    # Retrieve the current user's information.
    customer = query_db(
        """
        SELECT *
        FROM Customer
        WHERE customerID = ?
        """,
        (session["customer_id"],), one=True
    )

    # Retrieve the current user's rental record
    rentals = query_db(
        """
        SELECT
            Rental.*,
            Book.*
        FROM Rental
        JOIN Book ON Rental.bookID = Book.bookID
        WHERE Rental.customerID = ?
        ORDER BY Rental.rentDate DESC
        """,
        (session["customer_id"],)
    )

    books = query_db(
        """
        SELECT
            Sale.*,
            Book.*
        FROM Sale
        JOIN Book ON Sale.bookID = Book.bookID
        WHERE Sale.customerID = ?
        ORDER BY Sale.saleDate DESC
        """,
        (session["customer_id"],)
    )

    if customer is None:
        session.clear()
        return redirect(url_for("login"))

    return render_template(
        "account.html",
        customer=customer,
        books=books,
        rentals=rentals
    )

@app.route("/admin")
def admin_dashboard():
    """
    This method displays the admin dashboard containing full list of 
    Book, Customer, Rental, and Sale tables.
    """

    if "customer_id" not in session:
        return redirect(url_for("login"))

    # Prevent normal customers from accessing the admin page.
    if session.get("user_type") != "admin":
        return redirect(url_for("account"))

    # Load information that the administrator can view.
    all_books = query_db("SELECT * FROM Book")
    all_customers = query_db("SELECT * FROM Customer")
    all_sales = query_db(
        """
        SELECT
            Sale.saleID,
            Sale.bookID,
            Book.title,
            Sale.customerID,
            Customer.username,
            Sale.saleDate,
            Sale.quantity,
            Sale.totalPrice
        FROM Sale
        JOIN Book ON Sale.bookID = Book.bookID
        JOIN Customer ON Sale.customerID = Customer.customerID
        ORDER BY Sale.saleDate DESC
        """
        )
    all_rentals = query_db(
        """
        SELECT
            Rental.rentalID,
            Rental.status,
            Rental.bookID,
            Book.title,
            Rental.customerID,
            Customer.username,
            Rental.rentDate,
            Rental.dueDate,
            Rental.quantity,
            Rental.totalPrice
        FROM Rental
        JOIN Book
            ON Rental.bookID = Book.bookID
        JOIN Customer
            ON Rental.customerID = Customer.customerID
        ORDER BY Rental.dueDate
        """
    )

    return render_template(
        "admin.html",
        books=all_books,
        customers=all_customers,
        sales=all_sales,
        rentals=all_rentals
    )

@app.route('/admin/catalog')
def admin_catalog():
    """
    This method displays an editable catalogue for admin
    """

    if "customer_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    
    # Prevent normal customers from accessing the admin page.
    if session.get("user_type") != "admin":
        flash("Access denied. This page is for admin account only.", "error")
        return redirect(url_for("account"))

    all_books = query_db("SELECT * FROM Book")
    
    return render_template(
        'catalog.html',
        books=all_books
    )

@app.route('/account/catalog')
def account_catalog():
    """
    This method displays the catalog view for regular customers
    """

    if "customer_id" not in session:
        return redirect(url_for("login"))
    
    if session.get("user_type") != "customer":
        return redirect(url_for("admin_catalog"))

    all_books = query_db("SELECT * FROM Book")
    
    return render_template(
        'catalog.html',
        books=all_books
    )


@app.route('/book/<int:book_id>')
def book_info(book_id):
    """
    This method displays detailed information for a single book specified by its ID.
    """
    
    book = query_db(
        """
        SELECT *
        FROM Book
        WHERE bookID = ?
        """,
        (book_id,), one=True
    )

    return render_template(
        'book.html', 
        book=book
    )


ADMIN_EDIT_FIELDS = {
    "book": (
        "Book",
        "bookID",
        ["title", "author", "publisher", "year",
         "quantity", "sale_price", "rent_price"]
    ),

    "customer": (
        "Customer",
        "customerID",
        ["username", "password", "firstName",
         "lastName", "type"]
    ),

    "sale": (
        "Sale",
        "saleID",
        ["customerID", "bookID", "saleDate",
         "quantity", "totalPrice"]
    ),

    "rental": (
        "Rental",
        "rentalID",
        ["customerID", "bookID", "rentDate",
         "dueDate", "status", "quantity",
         "totalPrice"]
    )
}


def admin_only():
    """
    This method verifies current user.
    It redirects response to the login or account page if unauthorized,
    or return None if the user is an admin
    """

    if "customer_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))

    if session.get("user_type") != "admin":
        flash("Access denied. This page is for admin account only.", "error")
        return redirect(url_for("account"))

    return None


@app.route(
    "/admin/<record_type>/<int:record_id>/edit",
    methods=["GET", "POST"]
)
def admin_edit(record_type, record_id):
    """
    This method allows admin to edit"""

    denied = admin_only()
    if denied:
        return denied

    if record_type not in ADMIN_EDIT_FIELDS:
        return redirect(url_for("admin_dashboard"))

    table, id_column, fields = ADMIN_EDIT_FIELDS[record_type]

    if request.method == "POST":

        values = [
            request.form.get(field, "").strip()
            for field in fields
        ]

        if any(value == "" for value in values):
            flash("Every field is required.")
        else:
            assignments = ", ".join(
                f"{field} = ?" for field in fields
            )

            try:
                execute_db(
                    f"""
                    UPDATE {table}
                    SET {assignments}
                    WHERE {id_column} = ?
                    """,
                    (*values, record_id)
                )
                return redirect(url_for("admin_dashboard"))

            except sqlite3.IntegrityError:
                flash("Invalid related ID or database update.")

    
    record = query_db(
        f"""
        SELECT *
        FROM {table}
        WHERE {id_column} = ?
        """,
        (record_id,),
        one=True
    )

    if record is None:
        return redirect(url_for("admin_dashboard"))

    return render_template(
        "admin.html",
        books=query_db("SELECT * FROM Book"),
        customers=query_db("SELECT * FROM Customer"),
        sales=query_db("""
            SELECT Sale.saleID, Sale.bookID, Book.title,
                   Sale.customerID, Customer.username,
                   Sale.saleDate, Sale.quantity,
                   Sale.totalPrice
            FROM Sale
            JOIN Book ON Sale.bookID = Book.bookID
            JOIN Customer ON Sale.customerID = Customer.customerID
        """),
        rentals=query_db("""
            SELECT Rental.rentalID, Rental.status,
                   Rental.bookID, Book.title,
                   Rental.customerID, Customer.username,
                   Rental.rentDate, Rental.dueDate,
                   Rental.quantity, Rental.totalPrice
            FROM Rental
            JOIN Book ON Rental.bookID = Book.bookID
            JOIN Customer ON Rental.customerID = Customer.customerID
        """),
        edit_record=record,
        edit_type=record_type,
        edit_id=record_id
    )


@app.post("/admin/<record_type>/<int:record_id>/delete")
def admin_delete(record_type, record_id):
    """
    This method allows administrators to delete a specific record 
    by type and ID.
    """

    denied = admin_only()
    if denied:
        return denied

    if record_type not in ADMIN_EDIT_FIELDS:
        return redirect(url_for("admin_dashboard"))

    table, id_column, fields = ADMIN_EDIT_FIELDS[record_type]

    try:
        execute_db(
            f"""
            DELETE FROM {table}
            WHERE {id_column} = ?
            """,
            (record_id,)
        )

    except sqlite3.IntegrityError:
        flash(
            "Cannot deleted."
        )

    return redirect(url_for("admin_dashboard"))

@app.route("/admin/books/add", methods=["POST"])
def admin_add_book():
    """
    This method handles add feature (add a new book to the inventory by
    an administrator). Validates inputs before inserting into the database.
    """

    # Make sure only administrators can add books
    denied = admin_only()
    if denied:
        return denied

    try:
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        publisher = request.form.get("publisher", "").strip()

        year = int(request.form.get("year"))
        quantity = int(request.form.get("quantity"))

        sale_price = float(request.form.get("sale_price"))
        rent_price = float(request.form.get("rent_price"))

        if not title or not author or not publisher:
            flash("Title, author, and publisher are required.")
            return redirect(url_for("admin_dashboard"))

        if year < 0 or quantity < 0:
            flash("Year and quantity cannot be negative.")
            return redirect(url_for("admin_dashboard"))

        if sale_price < 0 or rent_price < 0:
            flash("Prices cannot be negative.")
            return redirect(url_for("admin_dashboard"))

        # bookID is excluded because SQLite generates it automatically
        execute_db(
            """
            INSERT INTO Book (title, author, publisher, year, quantity, sale_price, rent_price)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (title, author, publisher, year, quantity, sale_price, rent_price )
        )

    except (TypeError, ValueError):
        flash("Please enter valid numbers for year, quantity, and prices.")

    except sqlite3.IntegrityError as error:
        flash(f"Could not add book: {error}")

    return redirect(url_for("admin_dashboard"))

# 
@app.route("/cart")
def cart():
    """
    Display the shopping cart contents and calculate total 
    estimated price for the current user.
    """

    # cart_item = session.get("cart", [])

    # If the user is not logged in, ask them to login
    if "customer_id" not in session:
        return redirect(url_for("login"))

    # Retrieve the current user's information.
    customer = query_db(
        """
        SELECT *
        FROM Customer
        WHERE customerID = ?
        """,
        (session["customer_id"],), one=True
    )

    if customer is None:
            session.clear()
            return redirect(url_for("login"))

    # Retrieve the current user's cart items
    cart_items = query_db(
        """
        SELECT 
            Cart.*, 
            Book.title,
            Book.sale_price,
            Book.rent_price
        FROM Cart
        JOIN Book ON Cart.bookID = Book.bookID
        WHERE Cart.customerID = ?
        """,
        (session["customer_id"],)
    )

    cart_price = 0

    for item in cart_items:
        if item["transactionType"] == "buy":
            cart_price += item["sale_price"] * item["quantity"]
        elif item["transactionType"] == "rent":
            cart_price += item["rent_price"] * item["quantity"]

    return render_template(
        "cart.html",
        customer=customer,
        cart_items=cart_items,
        cart_price=cart_price
    )

@app.route("/book/<int:book_id>/cart", methods=["POST"])
def cart_add(book_id):
    """
    Add a book (either to buy or rent) into the user's cart with a specified quantity,
    ensuring it does not exceed available stock.
    """

    if "customer_id" not in session:
        return redirect(url_for("login"))

    quantity = request.form.get("quantity", "").strip()
    transaction_type = request.form.get("transactionType", "").strip()

    if (
        not quantity
        or not quantity.isdigit()
        or int(quantity) == 0
    ):
        return redirect(url_for("book_info", book_id=book_id))
    
    quantity = int(quantity)

    available = query_db(
        """
        SELECT quantity
        FROM Book
        WHERE bookID = ?
        """,
        (book_id,),
        one=True
    )

    cart_item = query_db(
        """
        SELECT *
        FROM Cart
        WHERE customerID = ?
        AND bookID = ?
        AND transactionType = ?
        """,
        (
            session["customer_id"],
            book_id,
            transaction_type
        ), one=True
    )

    if cart_item:
        new_quantity = cart_item["quantity"] + quantity

        if new_quantity > available["quantity"]:
            return redirect(url_for("book_info", book_id=book_id))

        execute_db(
            """
            UPDATE Cart
            SET quantity = ?
            WHERE itemID = ?
            """,
            (new_quantity, cart_item["itemID"])
        )
    else:
        if quantity > available["quantity"]:
            return redirect(url_for("book_info", book_id=book_id))

        execute_db(
            """
            INSERT INTO Cart
                (customerID, bookID, quantity, transactionType)
            VALUES (?, ?, ?, ?)
            """,
            (
                session["customer_id"],
                book_id,
                quantity,
                transaction_type
            )
        )

    return redirect(url_for("cart"))

@app.route("/cart/<int:cart_id>/remove", methods=["POST"])
def cart_remove(cart_id):
    """
    Remove a specific item from the user's shopping cart.
    """
    
    if "customer_id" not in session:
        return redirect(url_for("login"))

    execute_db(
        """
        DELETE FROM Cart
        WHERE itemID = ?
        AND customerID = ?
        """,
        (cart_id, session["customer_id"])
    )

    return redirect(url_for("cart"))

@app.route("/checkout", methods=["POST"])
def checkout():
    """
    Process the checkout for all items in the user's cart.
    Records purchases transactions in corresponding tables.
    Updates book stock quantities, and clear the cart.
    """

    if "customer_id" not in session:
        return redirect(url_for("login"))

    cart_items = query_db(
        """
        SELECT
            Cart.*,
            Book.sale_price,
            Book.rent_price
        FROM Cart
        JOIN Book ON Cart.bookID = Book.bookID
        WHERE Cart.customerID = ?
        """,
        (session["customer_id"],)
    )

    for item in cart_items:
        if item["transactionType"] == "buy":
            total_price = item["sale_price"] * item["quantity"]

            execute_db(
                """
                INSERT INTO Sale
                    (customerID, bookID, saleDate, quantity, totalPrice)
                VALUES (?, ?, DATE('now'), ?, ?)
                """,
                (
                    session["customer_id"],
                    item["bookID"],
                    item["quantity"],
                    total_price
                )
            )

        elif item["transactionType"] == "rent":
            total_price = item["rent_price"] * item["quantity"]

            execute_db(
                """
                INSERT INTO Rental
                    (customerID, bookID, rentDate, dueDate, status, quantity, totalPrice)
                VALUES (?, ?, DATE('now'), DATE('now', '+14 days'), 'Active', ?, ?)
                """,
                (
                    session["customer_id"],
                    item["bookID"],
                    item["quantity"],
                    total_price
                )
            )

        execute_db(
            """
            UPDATE Book
            SET quantity = quantity - ?
            WHERE bookID = ?
            """,
            (
                item["quantity"],
                item["bookID"]
            )
        )

    execute_db(
        """
        DELETE FROM Cart
        WHERE customerID = ?
        """,
        (session["customer_id"],)
    )

    return redirect(url_for("account"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)