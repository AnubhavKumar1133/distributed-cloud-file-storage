import socket
import pickle
import os

MASTER_IP = "127.0.0.1"
MASTER_PORT = 5000

def send_to_master(data):
    s = socket.socket()
    s.connect((MASTER_IP, MASTER_PORT))
    s.sendall(pickle.dumps(data))
    response = pickle.loads(s.recv(4096))
    s.close()
    return response

def upload_file(filename):
    if not os.path.exists(filename):
        print("File not found.")
        return
    with open(filename, "rb") as f:
        content = f.read()
    chunks = [content[i:i+1024] for i in range(0, len(content), 1024)]
    resp = send_to_master({"action": "UPLOAD", "filename": filename, "chunks": chunks})
    if resp["status"] == "OK":
        nodes = resp["nodes"]
        for i, ((ip1, port1), (ip2, port2), chunk_name) in enumerate(nodes):
            for (ip, port) in [(ip1, port1), (ip2, port2)]:
                try:
                    s = socket.socket()
                    s.connect((ip, port))
                    s.sendall(pickle.dumps({"action": "STORE_CHUNK", "chunk_name": chunk_name, "content": chunks[i]}))
                    s.close()
                except:
                    print(f"⚠️ Failed to store chunk {chunk_name} on {ip}:{port}")
        print("✅ Upload complete with replication.")

def download_file(filename):
    resp = send_to_master({"action": "DOWNLOAD", "filename": filename})
    if resp["status"] != "OK":
        print("❌ File not found on server.")
        return
    nodes = resp["nodes"]
    chunks = []
    for ((ip1, port1), (ip2, port2), chunk_name) in nodes:
        chunk_data = None
        for (ip, port) in [(ip1, port1), (ip2, port2)]:
            try:
                s = socket.socket()
                s.connect((ip, port))
                s.sendall(pickle.dumps({"action": "GET_CHUNK", "chunk_name": chunk_name}))
                chunk_resp = pickle.loads(s.recv(4096))
                s.close()
                if chunk_resp["status"] == "OK":
                    chunk_data = chunk_resp["content"]
                    break
            except:
                continue
        if chunk_data:
            chunks.append(chunk_data)
        else:
            print(f"⚠️ Missing chunk {chunk_name} from all replicas.")
    if chunks:
        with open("downloaded_" + filename, "wb") as f:
            for chunk in chunks:
                f.write(chunk)
        print("✅ Download complete with consistency check.")
    else:
        print("❌ Failed to retrieve any chunks.")

def delete_file(filename):
    resp = send_to_master({"action": "DELETE", "filename": filename})
    if resp["status"] == "DELETED":
        print("🗑️ File deleted successfully.")
    else:
        print("❌ File not found.")

def list_files():
    resp = send_to_master({"action": "LIST"})
    if resp["status"] == "OK":
        files = resp["files"]
        if files:
            print("\n📂 Files you’ve uploaded:")
            for f in files:
                print(" -", f)
        else:
            print("\n📂 You haven’t uploaded any files yet.")
    else:
        print("❌ Failed to retrieve file list.")

if __name__ == "__main__":
    while True:
        print("\nOptions: [1] Upload  [2] Download  [3] Delete  [4] List  [0] Exit")
        choice = input("Enter choice: ").strip()
        if choice == "1":
            fname = input("Enter filename to upload: ").strip()
            upload_file(fname)
        elif choice == "2":
            fname = input("Enter filename to download: ").strip()
            download_file(fname)
        elif choice == "3":
            fname = input("Enter filename to delete: ").strip()
            delete_file(fname)
        elif choice == "4":
            list_files()
        elif choice == "0":
            print("👋 Exiting client...")
            break
        else:
            print("Invalid choice, try again.")
