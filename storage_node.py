import socket
import threading
import pickle
import os
import sys

PORT = int(sys.argv[1])
STORAGE_DIR = f"storage_{PORT}"
os.makedirs(STORAGE_DIR, exist_ok=True)

def handle_client(conn):
    try:
        data = conn.recv(4096)
        if not data:
            return
        msg = pickle.loads(data)
        action = msg.get("action")

        if action == "STORE_CHUNK":
            filename = msg["chunk_name"]
            content = msg["content"]
            with open(os.path.join(STORAGE_DIR, filename), "wb") as f:
                f.write(content)
            conn.sendall(pickle.dumps({"status": "STORED"}))

        elif action == "GET_CHUNK":
            filename = msg["chunk_name"]
            filepath = os.path.join(STORAGE_DIR, filename)
            if os.path.exists(filepath):
                with open(filepath, "rb") as f:
                    data = f.read()
                conn.sendall(pickle.dumps({"status": "OK", "content": data}))
            else:
                conn.sendall(pickle.dumps({"status": "NOT_FOUND"}))

        elif action == "DELETE_CHUNK":
            filename = msg["chunk_name"]
            filepath = os.path.join(STORAGE_DIR, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
                conn.sendall(pickle.dumps({"status": "DELETED"}))
            else:
                conn.sendall(pickle.dumps({"status": "NOT_FOUND"}))
    except:
        pass
    finally:
        conn.close()

def start_node():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("0.0.0.0", PORT))
        s.listen()
        print(f"[Storage Node {PORT}] Ready.")
        while True:
            conn, _ = s.accept()
            threading.Thread(target=handle_client, args=(conn,)).start()

if __name__ == "__main__":
    start_node()
