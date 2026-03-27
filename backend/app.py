from flask import Flask, request, jsonify
from flask_mysqldb import MySQL
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash ,  check_password_hash

app = Flask(__name__)
CORS(app)  # Allow frontend JS to call backend

# --- MySQL Configuration ---
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'NewPassword123!'  # CHANGE to your MySQL root password
app.config['MYSQL_DB'] = 'job_portal'

mysql = MySQL(app)

# --- Home route ---
@app.route('/')
def home():
    return "Job Portal Backend Running!"

# =================== USER ===================

@app.route('/user/signup', methods=['POST'])
def user_signup():
    data = request.get_json()
    name = data['name']
    email = data['email']
    password = generate_password_hash(data['password'])
    dob = data.get('dob', None)
    phone = data.get('phone', '')
    address = data.get('address', '')
    skills = data.get('skills', '')
    experience = data.get('experience', '')
    disability_type = data.get('disability_type', '')
    gender = data.get('gender', '')

    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO users
            (name, password, dob, phone, address, skills, experience, disability_type, gender, email)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (name, password, dob, phone, address, skills, experience, disability_type, gender, email))
        mysql.connection.commit()
        cur.close()
        return jsonify({"message": "User registered successfully"}), 201
    except Exception as e:
        return jsonify({"message": f"Error: {str(e)}"}), 400

@app.route('/user/login', methods=['POST'])
def user_login():
    data = request.get_json()
    email = data['email']
    password = data['password']

    cur = mysql.connection.cursor()
    cur.execute("SELECT password FROM users WHERE email=%s", (email,))
    result = cur.fetchone()
    cur.close()
    if result and check_password_hash(result[0], password):
        return jsonify({"message": "User login successful"}), 200
    return jsonify({"message": "Invalid credentials"}), 401

# =================== EMPLOYER ===================

@app.route('/employer/signup', methods=['POST'])
def employer_signup():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    contact = data.get('contact')
    password = data.get('password')

    if not (name and email and contact and password):
        return jsonify({"message": "All fields are required"}), 400

    hashed_password = generate_password_hash(password)  # hash the password

    try:
        cursor = mysql.connection.cursor()
        cursor.execute(
            "INSERT INTO employer (name, email, contact, password) VALUES (%s,%s,%s,%s)",
            (name, email, contact, hashed_password)
        )
        mysql.connection.commit()
        cursor.close()
        return jsonify({"message": "Signup successful"}), 201
    except Exception as e:
        return jsonify({"message": f"Error: {str(e)}"}), 500


# ---------- Employer Login ----------

@app.route('/employer/login', methods=['POST'])
def employer_login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"message": "Email and password required"}), 400

    try:
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT employer_id, password FROM employer WHERE email=%s", (email,))
        employer = cursor.fetchone()
        cursor.close()

        if employer:
            employer_id = employer[0]
            db_hashed_password = employer[1]

            if check_password_hash(db_hashed_password, password):
                return jsonify({'message': 'Login successful', 'employer_id': employer_id}), 200
            else:
                return jsonify({'message': 'Invalid password'}), 401
        else:
            return jsonify({'message': 'Email not found'}), 401

    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500


# ---------- Jobs CRUD ----------
@app.route('/job/add', methods=['POST'])
def add_job():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO jobs (employer_id, job_title, job_description, location, job_type, qualification, disability_accessibility, skills, salary)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        data['employer_id'],
        data['job_title'],
        data['job_description'],
        data['location'],
        data['job_type'],
        data['qualification'],
        data['disability_accessibility'],
        data['skills'],
        data['salary']
    ))
    mysql.connection.commit()
    cur.close()
    return jsonify({'message': 'Job added successfully!'})


# ---------- List Jobs (Employer Dashboard) ----------
@app.route('/job/list', methods=['GET'])
def list_jobs():
    employer_id = request.args.get('employer_id')
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT job_id, job_title, job_description, location, job_type, qualification, disability_accessibility, skills, salary
        FROM jobs WHERE employer_id = %s
    """, (employer_id,))
    rows = cur.fetchall()
    cur.close()

    jobs = []
    for row in rows:
        jobs.append({
            "job_id": row[0],
            "job_title": row[1],
            "job_description": row[2],
            "location": row[3],
            "job_type": row[4],
            "qualification": row[5],
            "disability_accessibility": row[6],
            "skills": row[7],
            "salary": row[8]
        })
    return jsonify({'jobs': jobs})


# ---------- Delete Job ----------
@app.route('/job/delete', methods=['POST'])
def delete_job():
    job_id = request.json['job_id']
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM jobs WHERE job_id=%s", (job_id,))
    mysql.connection.commit()
    cur.close()
    return jsonify({'message': 'Job deleted successfully!'})


# ---------- Update Job ----------
@app.route('/job/update', methods=['POST'])
def update_job():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE jobs
        SET job_title=%s, job_description=%s, location=%s, job_type=%s,
            qualification=%s, disability_accessibility=%s, skills=%s, salary=%s
        WHERE employer_id=%s AND job_id=%s
    """, (
        data['job_title'],
        data['job_description'],
        data['location'],
        data['job_type'],
        data['qualification'],
        data['disability_accessibility'],
        data['skills'],
        data['salary'],
        data['employer_id'],
        data.get('job_id')  # you must send job_id in your frontend update
    ))
    mysql.connection.commit()
    cur.close()
    return jsonify({'message': 'Job updated successfully!'})


# ---------- Public Job List (For users) ----------
@app.route('/jobs', methods=['GET'])
def get_jobs():
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT j.job_id, j.job_title, j.job_description, j.location, j.job_type,
                   j.qualification, j.disability_accessibility, j.skills, e.name
            FROM jobs j
            JOIN employer e ON j.employer_id = e.employer_id
        """)
        rows = cur.fetchall()
        cur.close()

        jobs = []
        for row in rows:
            jobs.append({
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "location": row[3],
                "type": row[4],
                "qualification": row[5],
                "disability_accessibility": row[6],
                "skills": row[7],
                "company": row[8]
            })

        return jsonify({"jobs": jobs})
    except Exception as e:
        print("Error fetching jobs:", e)
        return jsonify({"error": "Error loading jobs"}), 500


# ---------- Apply for a job ----------
@app.route('/apply', methods=['POST'])
def apply_job():
    data = request.get_json()
    user_id = data.get('user_id')
    job_id = data.get('job_id')

    try:
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO applications (user_id, job_id) VALUES (%s, %s)", (user_id, job_id))
        mysql.connection.commit()

        # Get job + employer details
        cur.execute("""
            SELECT j.job_title, j.job_description, j.location, j.job_type, j.qualification, j.disability_accessibility, j.skills, j.salary,
                   e.name, e.email, e.contact
            FROM jobs j
            JOIN employer e ON j.employer_id = e.employer_id
            WHERE j.job_id=%s
        """, (job_id,))
        job_info = cur.fetchone()
        cur.close()

        return jsonify({
            "message": "Application submitted successfully!",
            "job_info": {
                "job_title": job_info[0],
                "job_description": job_info[1],
                "location": job_info[2],
                "job_type": job_info[3],
                "qualification": job_info[4],
                "disability_accessibility": job_info[5],
                "skills": job_info[6],
                "salary": job_info[7],
                "employer_name": job_info[8],
                "employer_email": job_info[9],
                "employer_contact": job_info[10]
            }
        })

    except Exception as e:
        print("Apply error:", e)
        return jsonify({"message": "Error applying for job"}), 500

@app.route('/employer/applications/<int:employer_id>', methods=['GET'])
def view_applications(employer_id):
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT a.application_id, u.user_id, u.name, u.email, u.phone, u.skills, j.job_id, j.job_title
            FROM applications a
            JOIN users u ON a.user_id = u.user_id
            JOIN jobs j ON a.job_id = j.job_id
            WHERE j.employer_id=%s
        """, (employer_id,))
        rows = cur.fetchall()

        applications = []
        for r in rows:
            applications.append({
                "application_id": r[0],
                "user_id": r[1],
                "user_name": r[2],
                "user_email": r[3],
                "user_phone": r[4],
                "user_skills": r[5],
                "job_id": r[6],
                "job_title": r[7]
            })

        return jsonify({"applications": applications})

    except Exception as e:
        print("View applications error:", e)
        return jsonify({"message": "Error fetching applications"}), 500
    finally:
        cur.close()

if __name__ == '__main__':
    app.run(debug=True)
