import socket
import threading
import pickle

MASTER_PORT = 5000
STORAGE_NODES = [("172.20.10.2", 6001), ("172.20.10.2", 6002), ("172.20.10.2", 6003)]

file_map = {}       # filename -> [(node1, node2, chunk_name)...]
client_files = {}   # client_ip -> [filename1, filename2, ...]

def handle_client(conn, addr):
    print(f"[Master] Connected: {addr}")
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            msg = pickle.loads(data)
            action = msg.get("action")

            # ========== UPLOAD ==========
            if action == "UPLOAD":
                filename = msg["filename"]
                chunks = msg["chunks"]
                assigned_nodes = []
                for i, _ in enumerate(chunks):
                    node1 = STORAGE_NODES[i % len(STORAGE_NODES)]
                    node2 = STORAGE_NODES[(i + 1) % len(STORAGE_NODES)]
                    assigned_nodes.append([(node1[0], node1[1]), (node2[0], node2[1]), f"{filename}_part{i}"])

                file_map[filename] = assigned_nodes
                client_files.setdefault(addr[0], []).append(filename)
                conn.sendall(pickle.dumps({"status": "OK", "nodes": assigned_nodes}))

            # ========== DOWNLOAD ==========
            elif action == "DOWNLOAD":
                filename = msg["filename"]
                if filename in file_map:
                    conn.sendall(pickle.dumps({"status": "OK", "nodes": file_map[filename]}))
                else:
                    conn.sendall(pickle.dumps({"status": "NOT_FOUND"}))

            # ========== DELETE ==========
            elif action == "DELETE":
                filename = msg["filename"]
                if filename in file_map:
                    for (node1, node2, chunk_name) in file_map[filename]:
                        for node in [node1, node2]:
                            try:
                                s = socket.socket()
                                s.connect(node)
                                s.sendall(pickle.dumps({"action": "DELETE_CHUNK", "chunk_name": chunk_name}))
                                s.close()
                            except:
                                pass
                    del file_map[filename]
                    if addr[0] in client_files and filename in client_files[addr[0]]:
                        client_files[addr[0]].remove(filename)
                    conn.sendall(pickle.dumps({"status": "DELETED"}))
                else:
                    conn.sendall(pickle.dumps({"status": "NOT_FOUND"}))

            # ========== LIST ==========
            elif action == "LIST":
                user_files = client_files.get(addr[0], [])
                conn.sendall(pickle.dumps({"status": "OK", "files": user_files}))

    except Exception as e:
        print(f"[Master] Error: {e}")
    finally:
        conn.close()
        print(f"[Master] Disconnected: {addr}")

def start_master():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("0.0.0.0", MASTER_PORT))
        s.listen()
        print(f"[Master] Listening on port {MASTER_PORT}...")
        while True:
            conn, addr = s.accept()
            threading.Thread(target=handle_client, args=(conn, addr)).start()

if __name__ == "__main__":
    start_master()
