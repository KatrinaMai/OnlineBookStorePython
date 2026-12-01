from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import query_db, execute_db, init_db

app = Flask(__name__)

# Required for Flask sessions and flash messages.
app.config["SECRET_KEY"] = "online-bookstore"

# Makes login status and cart count available to every HTML page
@app.context_processor
def inject_global():
    return {
        "logged_in": "customer_id" in session,
        "current_username": session.get("username"),
        "current_name": session.get("name"),
        # For the HTML file, distinguish between user and admin.
        "current_user_type": session.get("user_type"),
        "cart_count": len(session.get("cart", []))
    }


@app.route("/")
def index():
    allBooks = query_db("SELECT * FROM Book")
    return render_template("index.html", books=allBooks)


@app.route("/cart")
def cart():
    cart_item = session.get("cart", [])
    return render_template("cart.html", cart=cart_item)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# Display the login page and processes login submissions.
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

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
        
    return render_template("login.html")

# Displays the create-account page and processes registration.
@app.route("/create-account", methods=["GET", "POST"])
def create_account():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        first_name = request.form["firstName"].strip()
        last_name = request.form["lastName"].strip()

        if not username or not password or not first_name or not last_name:
            return render_template("create_account.html")

        if password != confirm_password:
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

        return redirect(url_for("login"))

    return render_template("create_account.html")

# Displays the logged-in user's account page.
@app.route("/account")
def account():

    # If the user is not logged in, ask them to login
    if "customer_id" not in session:
        return redirect(url_for("login"))

    if session.get("user_type") != "customer":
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

# Displays the admin page.
@app.route("/admin")
def admin_dashboard():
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
            Sale.bookID,
            Book.title,
            Sale.customerID,
            Customer.username,
            Sale.saleDate,
            Sale.quantity,
            Sale.totalPrice
        FROM Sale
        JOIN Book
            ON Sale.bookID = Book.bookID
        JOIN Customer
            ON Sale.customerID = Customer.customerID
        ORDER BY Sale.saleDate DESC
        """
        )
    all_rentals = query_db(

        # <th>Status</th>
        #         <th>Book ID</th>
        #         <th>Title</th>
        #         <th>Customer ID</th>
        #         <th>Username</th>
        #         <th>Rent Date</th>
        #         <th>Due Date</th>
        #         <th>Quantity</th>
        #         <th>Total Price</th>

        """
        SELECT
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

# displays an editable catalogue for admin
@app.route('/admin/catalog')
def admin_catalog():
    if "customer_id" not in session:
            return redirect(url_for("login"))
    
    # Prevent normal customers from accessing the admin page.
    if session.get("user_type") != "admin":
        return redirect(url_for("account"))

    all_books = query_db("SELECT * FROM Book")
    
    return render_template(
        'catalog.html',
        books=all_books
    )

@app.route('/account/catalog')
def account_catalog():
    if "customer_id" not in session:
            return redirect(url_for("login"))
    
    if session.get("user_type") != "customer":
        return redirect(url_for("admin_catalog"))

    all_books = query_db("SELECT * FROM Book")
    
    return render_template(
        'catalog.html',
        books=all_books
    )

# display book details
@app.route('/book/<int:book_id>')
def book_info(book_id):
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

if __name__ == "__main__":
    app.run(debug=True, port=5000)