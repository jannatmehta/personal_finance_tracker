from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from flask import abort


from werkzeug.security import generate_password_hash, check_password_hash
from flask import render_template, request, redirect, url_for, session, flash



app = Flask(__name__)
app.secret_key= 'Abhinnat@2025'

# Configure SQLite database URI
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finance.db'

# Disable track modifications for better performance
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Define your database models here
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    transactions = db.relationship('Transaction', backref='user', lazy=True)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    transactions = db.relationship('Transaction', backref='category', lazy=True)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@app.route('/')
def index():
    return "Database setup complete! Flask app is running."
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        if User.query.filter_by(username=username).first():
            flash('Username already exists.')
            return redirect(url_for('register'))

        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if not user or not check_password_hash(user.password, password):
            flash('Invalid username or password.')
            return redirect(url_for('login'))
        session['user_id'] = user.id
        flash('Logged in successfully!')
        return redirect(url_for('dashboard'))
    return render_template('login.html')
from flask import abort

@app.route('/transactions/edit/<int:txn_id>', methods=['GET', 'POST'])
def edit_transaction(txn_id):
    if 'user_id' not in session:
        flash('Please log in to edit transactions.')
        return redirect(url_for('login'))

    txn = Transaction.query.get_or_404(txn_id)

    # Check if transaction belongs to current user
    if txn.user_id != session['user_id']:
        abort(403)

    categories = Category.query.all()

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                flash('Amount must be positive.')
                return redirect(request.url)

            date_str = request.form['date']
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            description = request.form['description']
            category_id = int(request.form['category'])

            txn.amount = amount
            txn.date = date
            txn.description = description
            txn.category_id = category_id

            db.session.commit()
            flash('Transaction updated successfully!')
            return redirect(url_for('transactions'))

        except ValueError:
            flash('Invalid input. Please check your form.')
            return redirect(request.url)

    return render_template('edit_transaction.html', transaction=txn, categories=categories)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logged out successfully.')
    return redirect(url_for('login'))
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Please log in to access the dashboard.')
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    return render_template('dashboard.html', user=user)


@app.route('/transactions', methods=['GET', 'POST'])
def transactions():
    if 'user_id' not in session:
        flash('Please log in to view transactions.')
        return redirect(url_for('login'))

    categories = Category.query.all()

    if request.method == 'POST':
        amount = float(request.form['amount'])
        date_str = request.form['date']
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
        description = request.form['description']
        category_id = int(request.form['category'])
        user_id = session['user_id']

        new_transaction = Transaction(amount=amount, date=date, description=description,
                                      category_id=category_id, user_id=user_id)
        db.session.add(new_transaction)
        db.session.commit()
        flash('Transaction added successfully!')
        return redirect(url_for('transactions'))

    user_transactions = Transaction.query.filter_by(user_id=session['user_id']).order_by(Transaction.date.desc()).all()
    return render_template('transactions.html', transactions=user_transactions, categories=categories)
@app.route('/transactions/delete/<int:txn_id>', methods=['POST'])
def delete_transaction(txn_id):
    if 'user_id' not in session:
        flash('Please log in to delete transactions.')
        return redirect(url_for('login'))

    txn = Transaction.query.get_or_404(txn_id)

    if txn.user_id != session['user_id']:
        abort(403)

    db.session.delete(txn)
    db.session.commit()
    flash('Transaction deleted successfully!')
    return redirect(url_for('transactions'))






if __name__ == '__main__':
    with app.app_context():
        categories = ['Food', 'Transport', 'Salary', 'Entertainment']
        for c in categories:
            if not Category.query.filter_by(name=c).first():
                db.session.add(Category(name=c))
        db.session.commit()

    app.run(debug=True)





