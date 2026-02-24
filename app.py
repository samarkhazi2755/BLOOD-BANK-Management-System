from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from supabase import create_client, Client
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_this_please_use_something_long_and_random'

# Supabase configuration
SUPABASE_URL = "https://jczbyclpowqujpfmmrhn.supabase.co"
SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImpjemJ5Y2xwb3dxdWpwZm1tcmhuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzE1ODMyNTYsImV4cCI6MjA4NzE1OTI1Nn0.YhadeSI8xqeOCd8nKZcle8Wl0FtQkesvW1z8vEKdI20"
supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)    

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')   # ← plain text
        
        if not email or not password:
            return render_template('login.html', error='Email and password are required')

        try:
            response = supabase.table('users') \
                .select('*') \
                .eq('email', email) \
                .eq('password', password) \
                .execute()
            
            if response.data:
                user = response.data[0]
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                session['user_role'] = user['role']
                
                if user['role'] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                else:
                    return redirect(url_for('user_dashboard'))
            else:
                return render_template('login.html', error='Invalid email or password')
        except Exception as e:
            return render_template('login.html', error=f'Database error: {str(e)}')
    
    return render_template('login.html')

@app.route('/register', methods=['POST'])
def register():
    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')   # ← plain text
    address = request.form.get('address')

    if not all([name, email, password, address]):
        return jsonify({'success': False, 'message': 'All fields are required'})

    try:
        data = {
            'name': name,
            'email': email,
            'password': password,
            'address': address,
            'role': 'user'
        }
        response = supabase.table('users').insert(data).execute()
        return jsonify({'success': True, 'message': 'Registration successful!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/user/dashboard')
def user_dashboard():
    if 'user_id' not in session or session['user_role'] != 'user':
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    donors = supabase.table('donors').select('*').eq('user_id', user_id).execute()
    requests = supabase.table('blood_requests').select('*').eq('user_id', user_id).execute()
    
    return render_template('user_dashboard.html', 
                         user_name=session['user_name'],
                         donors=donors.data,
                         requests=requests.data)

@app.route('/user/add_donor', methods=['POST'])
def add_donor():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
   
    data = {
        'full_name': request.form.get('full_name'),
        'age': request.form.get('age'),
        'blood_group': request.form.get('blood_group'),
        'address': request.form.get('address'),
        'contact_number': request.form.get('contact_number'),
        'donation_date': request.form.get('donation_date'),
        'donation_time': request.form.get('donation_time'),
        'user_id': session['user_id'],
        'status': 'pending'  # ← starts as pending – admin must approve
    }
   
    # Basic validation
    required_fields = ['full_name', 'age', 'blood_group', 'address', 'contact_number', 'donation_date', 'donation_time']
    if not all(data.get(field) for field in required_fields):
        return jsonify({'success': False, 'message': 'All fields are required'}), 400
   
    try:
        response = supabase.table('donors').insert(data).execute()
       
        new_donor_id = response.data[0]['id']
       
        return jsonify({
            'success': True,
            'message': 'Donor registration submitted successfully! It is now in the waiting list for admin approval.',
            'donor_id': new_donor_id
        })
   
    except Exception as e:
        print(f"Add donor error: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/user/add_request', methods=['POST'])
def add_request():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    data = {
        'name': request.form['name'],
        'age': request.form['age'],
        'blood_group': request.form['blood_group'],
        'address': request.form['address'],
        'contact_number': request.form['contact_number'],
        'priority': request.form['priority'],
        'user_id': session['user_id']
    }
    
    try:
        response = supabase.table('blood_requests').insert(data).execute()
        
        if data['priority'] == 'emergency':
            emergency_data = {
                'blood_bank_name': request.form['blood_bank_name'],
                'hospital_address': request.form['hospital_address'],
                'blood_group': data['blood_group'],
                'units_needed': request.form.get('units_needed', 1),
                'request_id': response.data[0]['id']
            }
            supabase.table('emergency').insert(emergency_data).execute()
        
        return jsonify({'success': True, 'message': 'Blood request added successfully!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session['user_role'] != 'admin':
        return redirect(url_for('login'))
    
    blood_stock = supabase.table('blood_stock').select('*').execute()
    transactions = supabase.table('blood_transactions').select('*').order('date_time', desc=True).execute()
    donors = supabase.table('donors').select('*').execute()
    requests = supabase.table('blood_requests').select('*').execute()
    
    return render_template('admin_dashboard.html',
                         user_name=session['user_name'],
                         blood_stock=blood_stock.data,
                         transactions=transactions.data,
                         donors=donors.data,
                         requests=requests.data)

@app.route('/admin/update_stock', methods=['POST'])
def update_stock():
    if 'user_id' not in session or session['user_role'] != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    stock_id = request.form['stock_id']
    units = request.form['units_available']
    
    try:
        supabase.table('blood_stock') \
            .update({'units_available': units, 'last_updated': str(datetime.now())}) \
            .eq('id', stock_id) \
            .execute()
        return jsonify({'success': True, 'message': 'Stock updated!'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin/accept_donor/<int:donor_id>', methods=['POST'])
def accept_donor(donor_id):
    if 'user_id' not in session or session['user_role'] != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    try:
        donor = supabase.table('donors') \
            .select('blood_group, status') \
            .eq('id', donor_id) \
            .single() \
            .execute()
       
        if not donor.data or donor.data['status'] != 'pending':
            return jsonify({'success': False, 'message': 'Donor not found or already processed'}), 400
       
        blood_group = donor.data['blood_group']
        
        # Add or update stock
        stock = supabase.table('blood_stock') \
            .select('id, units_available') \
            .eq('blood_group', blood_group) \
            .limit(1) \
            .execute()
        
        if stock.data:
            stock_id = stock.data[0]['id']
            new_units = stock.data[0]['units_available'] + 1
            supabase.table('blood_stock') \
                .update({'units_available': new_units, 'last_updated': datetime.utcnow().isoformat()}) \
                .eq('id', stock_id) \
                .execute()
        else:
            supabase.table('blood_stock') \
                .insert({
                    'blood_group': blood_group,
                    'units_available': 1,
                    'expiry_date': '2026-12-31',
                    'donation_date': datetime.utcnow().date().isoformat(),
                    'donor_id': donor_id
                }) \
                .execute()
        
        # Mark as accepted
        supabase.table('donors') \
            .update({'status': 'accepted'}) \
            .eq('id', donor_id) \
            .execute()
        
        return jsonify({'success': True, 'message': 'Donation accepted – 1 unit added to stock!'})
    
    except Exception as e:
        print(f"Accept donor error for ID {donor_id}: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Register fulfill_request route
    from fulfill_request_route import fulfill_request
    app.add_url_rule('/admin/fulfill_request/<int:request_id>', view_func=fulfill_request, methods=['POST'])
    app.run(debug=True)