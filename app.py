from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_mysqldb import MySQL
import google.generativeai as genai
import os

app = Flask(__name__)
app.secret_key = 'calmspace_secret_key'

# 1. Database Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'calmsspace_db'

mysql = MySQL(app)

# 2. AI Configuration
# FIX: Forces the API to use the stable v1 instead of v1beta
os.environ["GOOGLE_API_VERSION"] = "v1"

# Using your provided API Key
genai.configure(api_key="AIzaSyAA8eOnKD5GxmcCvPrvN8F35hn6-DUJA6g") 

# FIX: Using the full explicit model path
model = genai.GenerativeModel(
    model_name='models/gemini-1.5-flash',
    system_instruction=(
        "You are CalmSpace AI, a deeply empathetic mental health companion. "
        "Your goal is to comfort users dealing with stress and academic pressure. "
        "Always validate their feelings first. Use soothing, warm language. "
        "Keep your responses conversational and supportive."
    )
)

@app.route('/ask_ai', methods=['POST'])
def ask_ai():
    try:
        user_message = request.json.get('message')
        
        # Safety Settings: Prevents the AI from blocking sensitive mental health topics
        safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
        ]

        # Generate response
        response = model.generate_content(
            user_message,
            safety_settings=safety_settings
        )
        
        if response.text:
            return jsonify({"reply": response.text})
        else:
            return jsonify({"reply": "I'm listening, but I'm having trouble finding the words right now."})
    
    except Exception as e:
        # This will now display the ACTUAL error code in the terminal for you to see
        print(f"DEBUG ERROR: {str(e)}")
        # If it still shows an error in the chat, it will tell you exactly why
        return jsonify({"reply": f"Connection Issue: {str(e)[:100]}"})

# --- ROUTES ---
@app.route('/')
def login():
    if 'user_id' in session: return redirect(url_for('features'))
    return render_template('home.html')

@app.route('/login_process', methods=['POST'])
def login_process():
    username = request.form.get('username')
    password = request.form.get('password')
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
    user = cur.fetchone()
    cur.close()
    if user:
        session['user_id'] = user[0]
        session['username'] = user[1]
        return redirect(url_for('features'))
    return "<h1>Invalid Login.</h1><a href='/'>Try again</a>"

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        username = request.form.get('username')
        password = request.form.get('password')
        cur = mysql.connection.cursor()
        try:
            cur.execute("INSERT INTO users (fullname, username, password) VALUES (%s, %s, %s)", (full_name, username, password))
            mysql.connection.commit()
            cur.close()
            return redirect(url_for('login'))
        except Exception as e: return f"Error: {str(e)}"
    return render_template('signup.html')

@app.route('/features')
def features():
    if 'user_id' not in session: return redirect(url_for('login'))
    return render_template('features.html')

@app.route('/chatbot')
def chatbot():
    if 'user_id' not in session: return redirect(url_for('login'))
    return render_template('chatbot.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        try:
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)", (name, email, message))
            mysql.connection.commit()
            cur.close()
            return '', 200 
        except Exception as e:
            return f"Database Error: {str(e)}", 500
    return render_template('contact.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/about')
def about(): 
    return render_template('about.html')

if __name__ == '__main__':
    app.run(debug=True)