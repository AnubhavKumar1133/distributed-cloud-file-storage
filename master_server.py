import socket
import threading
import pickle

MASTER_PORT = 5000
STORAGE_NODES = [("172.20.10.2", 6001), ("172.20.10.2", 6002), ("172.20.10.2", 6003)]
file_map = {}  # filename -> list of [(node1_ip, node1_port), (node2_ip, node2_port), chunk_name]

def handle_client(conn, addr):
    print(f"[Master] Connected: {addr}")
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            msg = pickle.loads(data)
            action = msg.get("action")

            if action == "UPLOAD":
                filename = msg["filename"]
                chunks = msg["chunks"]
                assigned_nodes = []
                for i, _ in enumerate(chunks):
                    # Choose two nodes per chunk for replication
                    node1 = STORAGE_NODES[i % len(STORAGE_NODES)]
                    node2 = STORAGE_NODES[(i + 1) % len(STORAGE_NODES)]
                    assigned_nodes.append([(node1[0], node1[1]), (node2[0], node2[1]), f"{filename}_part{i}"])
                file_map[filename] = assigned_nodes
                conn.sendall(pickle.dumps({"status": "OK", "nodes": assigned_nodes}))

            elif action == "DOWNLOAD":
                filename = msg["filename"]
                if filename in file_map:
                    conn.sendall(pickle.dumps({"status": "OK", "nodes": file_map[filename]}))
                else:
                    conn.sendall(pickle.dumps({"status": "NOT_FOUND"}))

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
                    conn.sendall(pickle.dumps({"status": "DELETED"}))
                else:
                    conn.sendall(pickle.dumps({"status": "NOT_FOUND"}))

    except Exception as e:
        print(f"[Master] Error: {e}")
    finally:
        conn.close()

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
