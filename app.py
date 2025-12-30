import os
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'ultra-secure-nexus-key-2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///nexus.db'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login' # Matches the function name

# --- DATABASE MODELS ---
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Lab(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(255), nullable=False)
    short_desc = db.Column(db.String(200))
    difficulty = db.Column(db.String(20)) # Beginner, Intermediate, Advanced
    category = db.Column(db.String(50))
    creator = db.Column(db.String(50), default="Admin")
    is_active = db.Column(db.Boolean, default=True)
    launch_count = db.Column(db.Integer, default=0)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- ROUTES ---

@app.route('/')
def index():
    # Sort labs by category so the grouping works perfectly
    labs = Lab.query.filter_by(is_active=True).order_by(Lab.category).all()
    return render_template('index.html', labs=labs)

@app.route('/category/<name>')
def category_view(name):
    # Fetch only labs that match the clicked category
    labs = Lab.query.filter_by(category=name, is_active=True).all()
    return render_template('category.html', category_name=name, labs=labs)


@app.route('/admin-panel', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid administrative credentials.', 'danger')
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    labs = Lab.query.all()
    return render_template('dashboard.html', labs=labs)

@app.route('/add-lab', methods=['GET', 'POST'])
@login_required
def add_lab():
    if request.method == 'POST':
        new_lab = Lab(
            name=request.form['name'],
            url=request.form['url'],
            short_desc=request.form['desc'],
            difficulty=request.form['diff'],
            category=request.form['cat'],
            creator=request.form['creator']
        )
        db.session.add(new_lab)
        db.session.commit()
        return redirect(url_for('dashboard'))
    return render_template('add_lab.html')


@app.route('/delete_lab/<int:id>')  # Note the underscore _
@login_required
def delete_lab(id):
    lab = Lab.query.get_or_404(id)
    db.session.delete(lab)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/launch/<int:id>')
def launch(id):
    lab = Lab.query.get_or_404(id)
    lab.launch_count += 1
    db.session.commit()
    return redirect(lab.url)

@app.route('/toggle/<int:id>')
@login_required
def toggle(id):
    lab = Lab.query.get_or_404(id)
    lab.is_active = not lab.is_active
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(username='admin').first():
            db.session.add(User(
                username='admin', 
                password=generate_password_hash('admin123')
            ))
            db.session.commit()
    

    port = int(os.environ.get("PORT", 5222))
   
    app.run(host='0.0.0.0', port=port)