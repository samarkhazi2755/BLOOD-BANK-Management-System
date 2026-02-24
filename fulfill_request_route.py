from flask import jsonify, request, session
from datetime import datetime
from app import supabase

def fulfill_request(request_id):
    if 'user_id' not in session or session['user_role'] != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    try:
        # Get the request
        req = supabase.table('blood_requests').select('blood_group, status').eq('id', request_id).single().execute()
        if not req.data or req.data['status'] != 'pending':
            return jsonify({'success': False, 'message': 'Request not found or already fulfilled'}), 400
        blood_group = req.data['blood_group']
        # Deduct 1 unit from stock
        stock = supabase.table('blood_stock').select('id, units_available').eq('blood_group', blood_group).limit(1).execute()
        if not stock.data or stock.data[0]['units_available'] < 1:
            return jsonify({'success': False, 'message': 'Insufficient stock'}), 400
        stock_id = stock.data[0]['id']
        new_units = stock.data[0]['units_available'] - 1
        supabase.table('blood_stock').update({'units_available': new_units, 'last_updated': datetime.utcnow().isoformat()}).eq('id', stock_id).execute()
        # Mark request as fulfilled
        supabase.table('blood_requests').update({'status': 'fulfilled'}).eq('id', request_id).execute()
        # Optionally, add a transaction record
        supabase.table('blood_transactions').insert({
            'request_id': request_id,
            'blood_group': blood_group,
            'units': 1,
            'date_time': datetime.utcnow().isoformat(),
            'type': 'fulfill'
        }).execute()
        return jsonify({'success': True, 'message': 'Request fulfilled successfully!'})
    except Exception as e:
        print(f"Fulfill request error for ID {request_id}: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500
