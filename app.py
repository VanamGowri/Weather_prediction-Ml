from flask import Flask, render_template, request, redirect, url_for, flash, session, Response, jsonify
import sqlite3
import hashlib
import numpy as np
from datetime import datetime, timedelta
from functools import wraps
import random
import csv
from io import StringIO

app = Flask(__name__)
app.secret_key = 'weather_secret_key_12345'

# ------------------ DATABASE SETUP ------------------
def init_db():
    conn = sqlite3.connect('weather_users.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  email TEXT,
                  city TEXT DEFAULT 'Hyderabad',
                  temp_unit TEXT DEFAULT 'celsius',
                  receive_alerts INTEGER DEFAULT 1)''')
    
    # Favorite cities table
    c.execute('''CREATE TABLE IF NOT EXISTS favorite_cities
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  city TEXT,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')
    
    # Weather alerts table
    c.execute('''CREATE TABLE IF NOT EXISTS weather_alerts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  alert_type TEXT,
                  message TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')
    
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    return hash_password(password) == hashed

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ------------------ COMPLETE CITY DATABASE ------------------
CITY_WEATHER_DATA = {
    # Telangana Cities
    'Hyderabad': {'base_temp': 28, 'humidity': 65, 'air_quality': 120, 'region': 'Telangana', 'elevation': 505},
    'Warangal': {'base_temp': 30, 'humidity': 68, 'air_quality': 115, 'region': 'Telangana', 'elevation': 302},
    'Nizamabad': {'base_temp': 31, 'humidity': 70, 'air_quality': 125, 'region': 'Telangana', 'elevation': 395},
    'Karimnagar': {'base_temp': 32, 'humidity': 66, 'air_quality': 118, 'region': 'Telangana', 'elevation': 265},
    'Khammam': {'base_temp': 33, 'humidity': 72, 'air_quality': 130, 'region': 'Telangana', 'elevation': 107},
    
    # Andhra Pradesh Cities
    'Kadapa': {'base_temp': 35, 'humidity': 60, 'air_quality': 140, 'region': 'Andhra Pradesh', 'elevation': 138},
    'Rajampeta': {'base_temp': 34, 'humidity': 62, 'air_quality': 135, 'region': 'Andhra Pradesh', 'elevation': 200},
    'Pulivendula': {'base_temp': 34, 'humidity': 58, 'air_quality': 132, 'region': 'Andhra Pradesh', 'elevation': 272},
    'Tirupati': {'base_temp': 33, 'humidity': 68, 'air_quality': 110, 'region': 'Andhra Pradesh', 'elevation': 151},
    'Nellore': {'base_temp': 34, 'humidity': 75, 'air_quality': 145, 'region': 'Andhra Pradesh', 'elevation': 18},
    'Kurnool': {'base_temp': 36, 'humidity': 55, 'air_quality': 150, 'region': 'Andhra Pradesh', 'elevation': 274},
    'Anantapur': {'base_temp': 33, 'humidity': 58, 'air_quality': 138, 'region': 'Andhra Pradesh', 'elevation': 331},
    'Vijayawada': {'base_temp': 32, 'humidity': 72, 'air_quality': 125, 'region': 'Andhra Pradesh', 'elevation': 11},
    'Visakhapatnam': {'base_temp': 31, 'humidity': 78, 'air_quality': 100, 'region': 'Andhra Pradesh', 'elevation': 45},
    'Guntur': {'base_temp': 33, 'humidity': 70, 'air_quality': 128, 'region': 'Andhra Pradesh', 'elevation': 33},
    'Ongole': {'base_temp': 33, 'humidity': 72, 'air_quality': 132, 'region': 'Andhra Pradesh', 'elevation': 27},
    
    # Major Indian Cities
    'Chennai': {'base_temp': 32, 'humidity': 75, 'air_quality': 140, 'region': 'Tamil Nadu', 'elevation': 6},
    'Mumbai': {'base_temp': 30, 'humidity': 80, 'air_quality': 160, 'region': 'Maharashtra', 'elevation': 14},
    'Delhi': {'base_temp': 25, 'humidity': 55, 'air_quality': 180, 'region': 'Delhi', 'elevation': 216},
    'Bangalore': {'base_temp': 24, 'humidity': 70, 'air_quality': 90, 'region': 'Karnataka', 'elevation': 920},
    'Kolkata': {'base_temp': 29, 'humidity': 78, 'air_quality': 150, 'region': 'West Bengal', 'elevation': 9},
}

def get_all_cities():
    return sorted(CITY_WEATHER_DATA.keys())

# ------------------ WEATHER FUNCTIONS ------------------
def get_current_weather(city='Hyderabad', unit='celsius'):
    now = datetime.now()
    current_date = now.strftime('%B %d, %Y | %I:%M %p')
    
    city_data = CITY_WEATHER_DATA.get(city, CITY_WEATHER_DATA['Hyderabad'])
    base_temp = city_data['base_temp']
    
    hour = now.hour
    if 6 <= hour < 12:
        time_offset = -2
        weather_options = ['☀️ Sunny', '⛅ Partly Cloudy', '🌤️ Mostly Sunny']
        wind_speed = random.randint(5, 15)
    elif 12 <= hour < 17:
        time_offset = 3
        weather_options = ['☀️ Hot and Sunny', '🌤️ Warm', '⛅ Breezy']
        wind_speed = random.randint(10, 25)
    elif 17 <= hour < 20:
        time_offset = -1
        weather_options = ['🌙 Pleasant', '☁️ Cloudy', '🌅 Cool Breeze']
        wind_speed = random.randint(5, 20)
    else:
        time_offset = -4
        weather_options = ['🌙 Cool', '❄️ Chilly', '🌫️ Misty']
        wind_speed = random.randint(0, 10)
    
    current_temp = base_temp + time_offset + random.uniform(-1, 1)
    feels_like = current_temp + (2 if random.random() > 0.5 else -1)
    
    if unit == 'fahrenheit':
        current_temp = (current_temp * 9/5) + 32
        feels_like = (feels_like * 9/5) + 32
    
    weather_condition = random.choice(weather_options)
    rain_probability = random.randint(10, 60) if hour >= 12 else random.randint(0, 30)
    sunrise = f"{6 + random.randint(0,1)}:{(random.randint(0,59)):02d} AM"
    sunset = f"{6 + random.randint(5,7)}:{(random.randint(0,59)):02d} PM"
    
    return {
        'current_temp': round(current_temp, 1),
        'feels_like': round(feels_like, 1),
        'weather_condition': weather_condition,
        'current_humidity': city_data['humidity'] + random.randint(-5, 5),
        'wind_speed': wind_speed,
        'wind_direction': random.choice(['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']),
        'current_date': current_date,
        'air_quality': city_data['air_quality'] + random.randint(-10, 10),
        'uv_index': random.randint(3, 11),
        'rain_probability': rain_probability,
        'sunrise': sunrise,
        'sunset': sunset,
        'region': city_data['region'],
        'elevation': city_data['elevation']
    }

def get_weather_forecast(city='Hyderabad', days=7, unit='celsius'):
    forecasts = []
    today = datetime.today()
    city_data = CITY_WEATHER_DATA.get(city, CITY_WEATHER_DATA['Hyderabad'])
    base_temp = city_data['base_temp']
    
    for i in range(1, days + 1):
        forecast_date = today + timedelta(days=i)
        
        temp_max = base_temp + (i * 0.2) + random.uniform(-3, 3)
        temp_min = temp_max - 7 + random.uniform(-2, 2)
        
        if unit == 'fahrenheit':
            temp_max = (temp_max * 9/5) + 32
            temp_min = (temp_min * 9/5) + 32
        
        humidity = city_data['humidity'] + random.randint(-10, 10) + (i * 0.5)
        humidity = max(20, min(95, humidity))
        rain_chance = random.randint(10, 70) if i % 2 == 0 else random.randint(0, 40)
        conditions = ['☀️ Sunny', '⛅ Partly Cloudy', '☁️ Cloudy', '🌧️ Rainy', '⛈️ Storm']
        condition = random.choice(conditions[:3] if rain_chance < 30 else conditions)
        
        forecasts.append({
            'date': forecast_date.strftime('%A, %b %d'),
            'full_date': forecast_date.strftime('%Y-%m-%d'),
            'temp_max': round(temp_max, 1),
            'temp_min': round(temp_min, 1),
            'humidity': round(humidity),
            'rain_chance': rain_chance,
            'condition': condition
        })
    return forecasts

def get_hourly_forecast(city='Hyderabad', unit='celsius'):
    hourly = []
    now = datetime.now()
    city_data = CITY_WEATHER_DATA.get(city, CITY_WEATHER_DATA['Hyderabad'])
    base_temp = city_data['base_temp']
    
    for i in range(24):
        hour_time = now + timedelta(hours=i)
        hour = hour_time.hour
        
        if 6 <= hour < 12:
            temp_offset = -2
            condition = '☀️ Sunny' if i % 2 == 0 else '🌤️ Partly Cloudy'
        elif 12 <= hour < 17:
            temp_offset = 3
            condition = '☀️ Hot' if i % 2 == 0 else '🌤️ Warm'
        elif 17 <= hour < 20:
            temp_offset = -1
            condition = '🌙 Pleasant' if i % 2 == 0 else '🌅 Cool Breeze'
        else:
            temp_offset = -4
            condition = '🌙 Cool' if i % 2 == 0 else '🌫️ Misty'
        
        temp = base_temp + temp_offset + (i * 0.1) + random.uniform(-1, 1)
        if unit == 'fahrenheit':
            temp = (temp * 9/5) + 32
        
        hourly.append({
            'time': hour_time.strftime('%I %p'),
            'temp': round(temp, 1),
            'condition': condition,
            'rain_chance': random.randint(0, 50)
        })
    return hourly

def check_weather_alerts(weather_data):
    alerts = []
    temp = weather_data['current_temp']
    if temp > 38:
        alerts.append({'type': 'danger', 'message': f'🔥 Heatwave Alert! Temperature is {temp}°C. Stay hydrated!'})
    elif temp < 15:
        alerts.append({'type': 'info', 'message': f'❄️ Cold weather! Temperature is {temp}°C. Wear warm clothes!'})
    if weather_data['rain_probability'] > 70:
        alerts.append({'type': 'warning', 'message': '☔ Heavy rain expected! Carry an umbrella!'})
    if weather_data['uv_index'] > 8:
        alerts.append({'type': 'warning', 'message': '☀️ High UV Index! Use sunscreen!'})
    if weather_data['air_quality'] > 150:
        alerts.append({'type': 'danger', 'message': '😷 Poor Air Quality! Wear a mask outdoors!'})
    return alerts

def get_clothing_recommendation(temp, condition, unit='celsius'):
    if unit == 'fahrenheit':
        temp = (temp - 32) * 5/9
    if temp > 35:
        return {'outfit': '🩳 Light cotton clothes, shorts', 'accessories': '🧴 Sunscreen, 🕶️ Sunglasses', 'advice': 'Stay hydrated!'}
    elif temp > 30:
        return {'outfit': '👕 Cotton t-shirt, light pants', 'accessories': '🧴 Sunscreen, 🧢 Hat', 'advice': 'Wear light colors'}
    elif temp > 25:
        return {'outfit': '👚 Light shirt, jeans', 'accessories': '🧥 Light jacket', 'advice': 'Perfect weather!'}
    else:
        return {'outfit': '🧥 Warm jacket, sweater', 'accessories': '🧤 Gloves, 🧣 Scarf', 'advice': 'Keep warm!'}

def get_activity_score(weather):
    score = 100
    temp = weather['current_temp']
    if temp > 38 or temp < 10:
        score -= 40
    elif temp > 35 or temp < 15:
        score -= 20
    if weather['rain_probability'] > 70:
        score -= 50
    elif weather['rain_probability'] > 40:
        score -= 25
    if weather['uv_index'] > 8:
        score -= 30
    if weather['wind_speed'] > 30:
        score -= 20
    return max(0, min(100, score))

def get_activity_suggestion(score):
    if score >= 80:
        return {'status': 'Excellent!', 'suggestion': 'Perfect for outdoor activities!', 'icon': '🏃‍♂️'}
    elif score >= 60:
        return {'status': 'Good!', 'suggestion': 'Good for outdoor activities.', 'icon': '🚶‍♀️'}
    elif score >= 40:
        return {'status': 'Fair', 'suggestion': 'Limited outdoor activities.', 'icon': '🏠'}
    else:
        return {'status': 'Not Recommended', 'suggestion': 'Stay indoors!', 'icon': '🏡'}

def get_weather_tips():
    tips = ["💧 Drink 8-10 glasses of water daily!", "🧴 Apply sunscreen on cloudy days too!", "🌳 Plant trees to reduce heat!", "🚗 Check tire pressure regularly!", "🏠 Close curtains during day to keep cool!"]
    return random.choice(tips)

def export_forecast_csv(forecast, city):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Max Temp (°C)', 'Min Temp (°C)', 'Humidity (%)', 'Rain Chance (%)', 'Condition'])
    for day in forecast:
        writer.writerow([day['date'], day['temp_max'], day['temp_min'], day['humidity'], day['rain_chance'], day['condition']])
    return output.getvalue()

# ------------------ ROUTES ------------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        city = request.form['city']
        
        conn = sqlite3.connect('weather_users.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, email, city) VALUES (?, ?, ?, ?)",
                     (username, hash_password(password), email, city))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists!', 'danger')
        finally:
            conn.close()
    
    cities = get_all_cities()
    return render_template('register.html', cities=cities)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('weather_users.db')
        c = conn.cursor()
        c.execute("SELECT id, username, password, city FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()
        
        if user and verify_password(password, user[2]):
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['city'] = user[3]
            session['temp_unit'] = 'celsius'
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    city = session.get('city', 'Hyderabad')
    username = session.get('username', 'User')
    unit = session.get('temp_unit', 'celsius')
    
    current_weather = get_current_weather(city, unit)
    forecast = get_weather_forecast(city, 7, unit)
    hourly = get_hourly_forecast(city, unit)
    alerts = check_weather_alerts(current_weather)
    
    clothing = get_clothing_recommendation(current_weather['current_temp'], current_weather['weather_condition'], unit)
    activity_score = get_activity_score(current_weather)
    activity_suggestion = get_activity_suggestion(activity_score)
    weather_tip = get_weather_tips()
    
    conn = sqlite3.connect('weather_users.db')
    c = conn.cursor()
    c.execute("SELECT city FROM favorite_cities WHERE user_id = ?", (session['user_id'],))
    favorites = [row[0] for row in c.fetchall()]
    conn.close()
    
    all_cities = get_all_cities()
    
    return render_template('dashboard.html', 
                         forecast=forecast, hourly=hourly, username=username,
                         city=city, current_weather=current_weather, alerts=alerts,
                         favorites=favorites, all_cities=all_cities, unit=unit,
                         CITY_WEATHER_DATA=CITY_WEATHER_DATA,
                         clothing_outfit=clothing['outfit'], clothing_accessories=clothing['accessories'],
                         activity_score=activity_score, activity_status=activity_suggestion['status'],
                         activity_suggestion=activity_suggestion['suggestion'], weather_tip=weather_tip)

@app.route('/change_city', methods=['POST'])
@login_required
def change_city():
    new_city = request.form['city']
    conn = sqlite3.connect('weather_users.db')
    c = conn.cursor()
    c.execute("UPDATE users SET city = ? WHERE id = ?", (new_city, session['user_id']))
    conn.commit()
    conn.close()
    session['city'] = new_city
    flash(f'City changed to {new_city}!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/toggle_unit')
@login_required
def toggle_unit():
    current = session.get('temp_unit', 'celsius')
    session['temp_unit'] = 'fahrenheit' if current == 'celsius' else 'celsius'
    flash(f'Temperature unit changed', 'info')
    return redirect(url_for('dashboard'))

@app.route('/add_favorite', methods=['POST'])
@login_required
def add_favorite():
    city = request.form['city']
    conn = sqlite3.connect('weather_users.db')
    c = conn.cursor()
    try:
        c.execute("INSERT INTO favorite_cities (user_id, city) VALUES (?, ?)", (session['user_id'], city))
        conn.commit()
        flash(f'{city} added to favorites!', 'success')
    except:
        flash('City already in favorites!', 'warning')
    finally:
        conn.close()
    return redirect(url_for('dashboard'))

@app.route('/remove_favorite/<city>')
@login_required
def remove_favorite(city):
    conn = sqlite3.connect('weather_users.db')
    c = conn.cursor()
    c.execute("DELETE FROM favorite_cities WHERE user_id = ? AND city = ?", (session['user_id'], city))
    conn.commit()
    conn.close()
    flash(f'{city} removed from favorites', 'info')
    return redirect(url_for('dashboard'))

@app.route('/compare_weather')
@login_required
def compare_weather():
    city1 = request.args.get('city1', session.get('city', 'Hyderabad'))
    city2 = request.args.get('city2', 'Chennai')
    unit = session.get('temp_unit', 'celsius')
    
    weather1 = get_current_weather(city1, unit)
    weather2 = get_current_weather(city2, unit)
    
    return render_template('compare.html', city1=city1, city2=city2, 
                         weather1=weather1, weather2=weather2, unit=unit)

@app.route('/export_forecast')
@login_required
def export_forecast():
    city = session.get('city', 'Hyderabad')
    unit = session.get('temp_unit', 'celsius')
    forecast = get_weather_forecast(city, 7, unit)
    csv_data = export_forecast_csv(forecast, city)
    return Response(csv_data, mimetype="text/csv", 
                   headers={"Content-disposition": f"attachment; filename={city}_weather.csv"})

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        new_city = request.form['city']
        conn = sqlite3.connect('weather_users.db')
        c = conn.cursor()
        c.execute("UPDATE users SET city = ? WHERE id = ?", (new_city, session['user_id']))
        conn.commit()
        conn.close()
        session['city'] = new_city
        flash('Profile updated!', 'success')
        return redirect(url_for('dashboard'))
    
    cities = get_all_cities()
    return render_template('profile.html', city=session.get('city', 'Hyderabad'), cities=cities)

if __name__ == '__main__':
    init_db()
    print(f"🌤️ Weather App Started with {len(CITY_WEATHER_DATA)} cities!")
    print("📍 Go to: http://127.0.0.1:5000")
    app.run(debug=True, port=5000)