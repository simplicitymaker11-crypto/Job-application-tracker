from flask import Flask, render_template,request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_required, current_user,login_user, logout_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from datetime import datetime, timezone
from sqlalchemy import inspect 
import os

app = Flask(__name__)

secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    raise RuntimeError("Set the SECRET_KEY environment variable")

uri = os.environ.get("DATABASE_URL")
if not uri:
    if os.environ.get("VERCEL"):
        raise RuntimeError("DATABASE_URL is not set in Vercel Environment Variables")
    uri = "sqlite:///jobapp.db"                      # local development only
if uri.startswith("postgres://"):
    uri = uri.replace("postgres://", "postgresql://", 1)

app.config["SECRET_KEY"] = secret_key
csrf = CSRFProtect(app)
app.config['SQLALCHEMY_DATABASE_URI'] = uri
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {"pool_pre_ping": True, "pool_recycle": 300}

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

db = SQLAlchemy(app)
migrate = Migrate(app, db)

@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    # Add this only if your app asks for and uses a name.
   #display_name = db.Column(db.String(100))

    jobs = db.relationship("Job", back_populates="owner")


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(100), nullable=False)
    date_applied = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
        index=True
    )
    owner = db.relationship("User", back_populates="jobs")

     

    def __repr__(self):
        return f'<Job {self.company} - {self.role}>' 
   
##with app.app_context():
  ##          db.create_all()
          


@app.route('/register', methods=["GET", "POST"])
def register():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password == confirm_password:

             new_user = User(
             email=email,
             password_hash=generate_password_hash(password)
             )

             existing_user = User.query.filter_by(email=email).first()

             if existing_user:
                 flash("An account with this email already exists.")
                 return render_template("register.html")


             db.session.add(new_user)
             db.session.commit()
             return redirect('/login')

        else:
            flash("Both passwords are not same! Try again.")
            return render_template("register.html")

    return render_template('register.html')


@app.route('/login', methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)  # Start the user's logged-in session
            return redirect(url_for("home"))
        else:
             flash("Invalid email or password.")
             return redirect(url_for("login"))
    
    return render_template('login.html')

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for("login"))

@app.route("/")
@login_required
def home():
    jobs = Job.query.filter_by(owner_id=current_user.id).all()
    return render_template("index.html", jobs=jobs)
    

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == "POST":
        company = request.form['company']
        role = request.form['role']
        date_str = request.form['date']
        status = request.form['status']
        if date_str:
            date_applied = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        else:
            date_applied = datetime.now(timezone.utc)

        new_job = Job(company=company, role=role, date_applied=date_applied, status=status, owner_id=current_user.id)
        db.session.add(new_job)
        db.session.commit()
        return redirect('/')
    
    return render_template('add.html')
    
@app.route('/delete/<int:id>', methods=['DELETE'])
@login_required
def delete(id):
    job = Job.query.filter_by(
        id=id,
        owner_id=current_user.id
    ).first_or_404()
    db.session.delete(job)
    db.session.commit()
    return {"message": "Job deleted successfully"}, 200

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    job = Job.query.filter_by(
        id=id,
        owner_id=current_user.id
    ).first_or_404()

    if request.method == "POST":
        
        job.company = request.form['company']
        job.role = request.form['role']
        date_str = request.form['date']
        if date_str:
            job.date_applied = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        else:
            job.date_applied = datetime.now(timezone.utc)
        job.status = request.form['status']
        db.session.commit()
        return redirect('/')
    
    return render_template('edit.html', job_to_edit=job)

@app.route('/search')
@login_required
def search():
     query=request.args.get("q","").strip()
     if not query:
            
            return redirect(url_for("home") )
    
     jobs=Job.query.filter(Job.owner_id == current_user.id, 
                           db.or_(Job.company.ilike(f"%{query}%"),
                           Job.role.ilike(f"%{query}%"),
                           Job.status.ilike(f"%{query}%"))).all()
    
     return render_template ("index.html", jobs=jobs, search_query=query)
 
@app.route('/contact')
def contact():
    
    return render_template('contact.html')

@app.route('/about')
def about():


    return render_template('about.html')

if __name__ == '__main__':
            
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")

  