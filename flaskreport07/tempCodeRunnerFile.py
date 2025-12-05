from flask import Flask, render_template, url_for, redirect, request, g, flash
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length
import sqlite3

# Use the existing `Templates` directory in this workspace (keeps current layout)
app = Flask(__name__, template_folder="Templates")
app.config['SECRET_KEY'] = 'dev-secret-change-in-production'
app.config['DATABASE'] = 'records.db'

# RECORDS  = []



def get_db():
    """ 
    g: special Flask  object that stores data for one request.
    Ensures we don't create multiple connections per request.
    """
    
    if 'db' not in g:
        # Create connection to SQLite database
        g.db = sqlite3.connect(app.config['DATABASE'])
        # Row Factory return rows as dictionaries of tuples
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    """
    Close database connection when request ends.
    teardown_appcontext: run after each request, even if error occured.
    """
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """
    Initalize database schema.
    Create table if it does not exists.
    """
    db = get_db()
    db.execute(
                ''' 
                CREATE TABLE IF NOT EXISTS  records(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                '''
               )
    db.commit()

@app.cli.command('init-db')
def init_db_command():
    """Initialize the database: run `flask init-db` from the project root."""
    init_db()
    print('Database initialized')



class RecordForm(FlaskForm):
    title = StringField(
        'Title',
        validators=[
            DataRequired(message='title is required'),
            Length(min=1, max=140, message='TItle must be 1-140 characters')
        ]
    )
    content = TextAreaField(
        'Content',
        validators=[
            Length(max=2000, message='Content cannot exceed 2000 characters')
        ]
    )
    submit = SubmitField('Save Record')


@app.route('/records/new', methods=['GET', 'POST'])
def create_record():
    form = RecordForm()


    # validate_on_submit(): checks if POST request AND all validators Passed
    if form.validate_on_submit():
        db = get_db()
        """ parameterized values (prevents SQL Injection) """
        db.execute(
            'INSERT INTO records (title, content) VALUES (?,?)',
            (form.title.data, form.content.data)
        )
        """
        new_record = {
            'id': len(RECORDS) + 1,
            'title': form.title.data,
            'content': form.content.data
        }
        RECORDS.append(new_record)
        """
        db.commit() # save changes to database
        flash('Record created successfully!', 'success')

        return redirect(url_for('list_records'))
    
    return render_template('form.html', form=form, action='Create')

# SELECTION *
@app.route('/records')
def list_records():
    db = get_db()
    records = db.execute(
        'SELECT id, title, content, created_at FROM records ORDER BY created_at DESC'
    ).fetchall()

    return render_template('records_list.html', records=records)

    """
    fetch methods comparison
    .fetchone()     : 1 row ( or None)
    .fetchmany()    : Up to n rows
    .fecthall()     : All rows
    """

# SELECTION WHERE
@app.route('/records/<int:id>')
def view_records(id):
    db = get_db()

    record = db.execute('SELECT id, title, content, created_at FROM records WHERE id = ?',
               (id,)
               ).fetchone()
    
    if record is None:
        flash('Record not found', 'error')
        return redirect(url_for('list_records'))
    
    return render_template('records_details.html', record=record)

# UPDATE   
@app.route('/records/<int:id>/edit', methods=['GET', 'POST'])
def edit_record(id):
    db = get_db()
    record = db.execute(
        'SELECT id, title, content FROM records WHERE id = ?',
        (id,)
    ).fetchone()

    if record is None:
        flash('Record not found', 'error')
        return redirect(url_for('list_records'))
    
    form = RecordForm()

    if form.validate_on_submit():
        db.execute('UPDATE records SET title = ?, content = ? WHERE id = ?',
                    (form.title.data, form.content.data, id)
                    )
        db.commit()
        flash('Record updated successfully', 'success')
        return redirect(url_for('view_records', id=id))
    
    if not form.is_submitted():
        form.title.data = record['title']
        form.content.data = record['content']
    
    return render_template('form.html', form=form, action='Edit')

# DELETE
@app.route('/records/<int:id>/delete', methods=['POST', 'GET'])
def delete_record(id):
    db = get_db()
    db.execute('DELETE FROM records WHERE id = ?', (id,))
    db.commit()

    flash('Record deleted successfully', 'success')
    return redirect(url_for('list_records'))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")



if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True, port=5503)