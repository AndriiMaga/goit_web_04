from flask import Flask, render_template, send_from_directory, request, redirect, url_for
import socket
import json
import threading
from datetime import datetime
import os


STORAGE_DIR = "storage"
DATA_FILE = os.path.join(STORAGE_DIR, "data.json")
os.makedirs(STORAGE_DIR, exist_ok=True)

if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f, ensure_ascii=False, indent=2)
    print("[INIT] Created new storage/data.json")
else:
    print("[INIT] Storage already exists")

app = Flask(__name__, template_folder='.')
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/message', methods=['GET', 'POST'])
def message():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        msg = request.form.get('message', '').strip()
        if not username or not msg:
            error = "Both fields are required"
            return render_template('message.html', error=error, username=username, message=msg)
        send_via_udp({"username": username, "message": msg})
        return redirect(url_for('index'))
    return render_template('message.html')

def send_via_udp(data: dict, host='127.0.0.1', port=5000):
    try:
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
        udp_socket.sendto(payload, (host, port))
        print(f"[UDP] Sent {len(payload)} bytes to {payload.decode('utf-8')}")
    except Exception as e:
        print(f"UDP send error: {e}")
    finally:
        udp_socket.close()


@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html'), 404

@app.route('/style.css')
def style_css():
    return send_from_directory('.', 'style.css')


@app.route('/logo.png')
def logo():
    return send_from_directory('.', 'logo.png')

def run_udp_server(ip="127.0.0.1", port=5000):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server = ip, port
    sock.bind(server)
    print(f"[UDP server] Listening on {ip}:{port}")
    while True:
        try:
            data, address = sock.recvfrom(4096)
            decoded_data = data.decode('utf-8')
            message_dict = json.loads(decoded_data)

            timestamp = str(datetime.now())
            new_data = {timestamp: message_dict}

            try:
                with open('storage/data.json', 'r', encoding='utf-8') as file:
                    database = json.load(file)
            except (FileNotFoundError, json.JSONDecodeError):
                database = {}

            database.update(new_data)

            with open(DATA_FILE, 'w', encoding='utf-8') as file:
                json.dump(database, file, ensure_ascii=False, indent=2)
            print(f"[UDP server] Saved message from {address} at {timestamp}")

        except Exception as i:
            print(f"[UDP server] Error: {i}")



if __name__ == '__main__':
    udp_thread = threading.Thread(target=run_udp_server, daemon=True)
    udp_thread.start()
    app.run(port=3000, debug=True, use_reloader=False)