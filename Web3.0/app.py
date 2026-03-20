from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = "library123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# 分类
class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    books = db.relationship('Book', backref='category', lazy=True)

# 图书（新增 ISBN + 库存）
class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(50), nullable=False)
    isbn = db.Column(db.String(20))  # ISBN
    stock = db.Column(db.Integer, default=1)  # 库存
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    borrowed = db.Column(db.Boolean, default=False)

# 借阅记录（新增 借阅时间 + 归还时间）
class Borrow(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'))
    username = db.Column(db.String(80))
    borrow_time = db.Column(db.DateTime, default=datetime.now)  # 借阅时间
    return_time = db.Column(db.DateTime, nullable=True)  # 归还时间
    returned = db.Column(db.Boolean, default=False)  # 是否归还
    book = db.relationship('Book', backref='borrow_records')

# 用户
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True)
    password = db.Column(db.String(80))

# 初始化数据库
with app.app_context():
    db.create_all()
    if not Category.query.first():
        categories = ["文学", "历史", "科技", "漫画", "小说", "教育"]
        for c in categories:
            db.session.add(Category(name=c))
        db.session.commit()
    if not User.query.filter_by(username="admin").first():
        user = User(username="admin", password="123456")
        db.session.add(user)
        db.session.commit()

# 登录
@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def do_login():
    username = request.form['username']
    password = request.form['password']
    user = User.query.filter_by(username=username, password=password).first()
    if user:
        session['user'] = username
        return redirect('/books')
    return "账号或密码错误"

# 图书列表（搜索+分类）
@app.route('/books')
def books():
    if 'user' not in session:
        return redirect('/')
    search = request.args.get('search', '')
    category_id = request.args.get('category_id', 0, int)
    categories = Category.query.all()
    if category_id > 0:
        books = Book.query.filter(Book.title.contains(search), Book.category_id == category_id).all()
    else:
        books = Book.query.filter(Book.title.contains(search)).all()
    return render_template('books.html', books=books, categories=categories, search=search, category_id=category_id)

# 添加图书（新增 ISBN、库存）
@app.route('/add', methods=['GET', 'POST'])
def add_book():
    if 'user' not in session:
        return redirect('/')
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        isbn = request.form['isbn']
        stock = request.form['stock']
        category_id = request.form['category_id']
        book = Book(title=title, author=author, isbn=isbn, stock=stock, category_id=category_id)
        db.session.add(book)
        db.session.commit()
        return redirect('/books')
    categories = Category.query.all()
    return render_template('add_book.html', categories=categories)

# 删除图书
@app.route('/delete/<int:id>')
def delete_book(id):
    book = Book.query.get(id)
    db.session.delete(book)
    db.session.commit()
    return redirect('/books')

# 借阅
@app.route('/borrow/<int:id>')
def borrow_book(id):
    if 'user' not in session:
        return redirect('/')
    book = Book.query.get(id)
    if book.borrowed or book.stock <= 0:
        return "已借出或无库存"
    book.borrowed = True
    book.stock -= 1
    borrow = Borrow(book_id=id, username=session['user'])
    db.session.add(borrow)
    db.session.commit()
    return redirect('/borrows')

# 借阅记录
@app.route('/borrows')
def borrows():
    if 'user' not in session:
        return redirect('/')
    borrows = Borrow.query.all()
    return render_template('borrows.html', borrows=borrows)

# 归还图书
@app.route('/return/<int:id>')
def return_book(id):
    if 'user' not in session:
        return redirect('/')
    borrow = Borrow.query.get(id)
    if not borrow or borrow.returned:
        return "已归还或记录不存在"
    book = Book.query.get(borrow.book_id)
    book.borrowed = False
    book.stock += 1
    borrow.returned = True
    borrow.return_time = datetime.now()
    db.session.commit()
    return redirect('/borrows')

# 退出
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0',port=5000)