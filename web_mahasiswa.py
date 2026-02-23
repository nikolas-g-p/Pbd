import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.parse

# ==============================
# INISIALISASI DATABASE
# ==============================

def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jurusan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama_jurusan TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mahasiswa (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nim TEXT NOT NULL,
        nama TEXT NOT NULL,
        jurusan_id INTEGER NOT NULL,
        FOREIGN KEY (jurusan_id) REFERENCES jurusan(id)
    )
    """)

    cursor.execute("SELECT COUNT(*) FROM jurusan")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO jurusan (nama_jurusan) VALUES ('Informatika')")
        cursor.execute("INSERT INTO jurusan (nama_jurusan) VALUES ('Sistem Informasi')")
        cursor.execute("INSERT INTO jurusan (nama_jurusan) VALUES ('Teknik Komputer')")

    conn.commit()
    conn.close()

init_db()

# ==============================
# SERVER
# ==============================

class MyHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        # ================= DELETE =================
        if path == "/hapus":
            id = query.get("id", [""])[0]
            cursor.execute("DELETE FROM mahasiswa WHERE id=?", (id,))
            conn.commit()
            conn.close()
            self.redirect("/")
            return

        # ================= EDIT =================
        if path == "/edit":
            id = query.get("id", [""])[0]

            cursor.execute("SELECT * FROM mahasiswa WHERE id=?", (id,))
            mhs = cursor.fetchone()

            cursor.execute("SELECT * FROM jurusan")
            jurusan_list = cursor.fetchall()

            options = ""
            for j in jurusan_list:
                selected = "selected" if j[0] == mhs[3] else ""
                options += f"<option value='{j[0]}' {selected}>{j[1]}</option>"

            html = f"""
            <html>
            <head>
            <title>Edit Data</title>
            {self.style()}
            </head>
            <body>
            <div class='container'>
            <h2>Edit Mahasiswa</h2>
            <form method='POST' action='/update'>
                <input type='hidden' name='id' value='{mhs[0]}'>
                <label>NIM</label>
                <input name='nim' value='{mhs[1]}' required>

                <label>Nama</label>
                <input name='nama' value='{mhs[2]}' required>

                <label>Jurusan</label>
                <select name='jurusan_id'>
                    {options}
                </select>

                <button type='submit'>Update</button>
            </form>
            <br><a href="/">Kembali</a>
            </div>
            </body></html>
            """
            conn.close()
            self.respond(html)
            return

        # ================= TAMPIL DATA =================
        cursor.execute("""
        SELECT mahasiswa.id, mahasiswa.nim, mahasiswa.nama,
        IFNULL(jurusan.nama_jurusan,'-')
        FROM mahasiswa
        LEFT JOIN jurusan ON mahasiswa.jurusan_id = jurusan.id
        ORDER BY mahasiswa.id DESC
        """)

        data = cursor.fetchall()

        cursor.execute("SELECT * FROM jurusan")
        jurusan_list = cursor.fetchall()

        options = ""
        for j in jurusan_list:
            options += f"<option value='{j[0]}'>{j[1]}</option>"

        html = f"""
        <html>
        <head>
        <title>Sistem Mahasiswa</title>
        {self.style()}
        </head>
        <body>

        <div class='container'>
        <h2>Sistem Informasi Mahasiswa</h2>

        <h3>Tambah Data</h3>
        <form method="POST" action="/tambah">
            <label>NIM</label>
            <input name="nim" required>

            <label>Nama</label>
            <input name="nama" required>

            <label>Jurusan</label>
            <select name="jurusan_id">
                {options}
            </select>

            <button type="submit">Tambah</button>
        </form>

        <hr>

        <h3>Data Mahasiswa</h3>
        <table>
        <tr>
            <th>ID</th>
            <th>NIM</th>
            <th>Nama</th>
            <th>Jurusan</th>
            <th>Aksi</th>
        </tr>
        """

        for row in data:
            html += f"""
            <tr>
            <td>{row[0]}</td>
            <td>{row[1]}</td>
            <td>{row[2]}</td>
            <td>{row[3]}</td>
            <td>
                <a class='btn edit' href='/edit?id={row[0]}'>Edit</a>
                <a class='btn delete' href='/hapus?id={row[0]}'>Hapus</a>
            </td>
            </tr>
            """

        html += "</table></div></body></html>"

        conn.close()
        self.respond(html)

    # ================= POST =================
    def do_POST(self):
        length = int(self.headers['Content-Length'])
        body = self.rfile.read(length).decode()
        data = urllib.parse.parse_qs(body)

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        if self.path == "/tambah":
            cursor.execute("""
            INSERT INTO mahasiswa (nim, nama, jurusan_id)
            VALUES (?, ?, ?)
            """, (data["nim"][0], data["nama"][0], data["jurusan_id"][0]))

        if self.path == "/update":
            cursor.execute("""
            UPDATE mahasiswa
            SET nim=?, nama=?, jurusan_id=?
            WHERE id=?
            """, (data["nim"][0], data["nama"][0], data["jurusan_id"][0], data["id"][0]))

        conn.commit()
        conn.close()

        self.redirect("/")

    def respond(self, html):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    def redirect(self, path):
        self.send_response(303)
        self.send_header("Location", path)
        self.end_headers()

    def style(self):
        return """
        <style>
        body { font-family: Arial; background:#f4f6f9; }
        .container { width:80%; margin:40px auto; background:white;
                     padding:25px; border-radius:8px;
                     box-shadow:0 0 15px rgba(0,0,0,0.1); }
        input, select {
            width:100%; padding:8px; margin:8px 0;
            border:1px solid #ccc; border-radius:4px;
        }
        button {
            padding:10px; background:#3498db;
            color:white; border:none; border-radius:5px;
            cursor:pointer;
        }
        button:hover { background:#2980b9; }
        table {
            width:100%; border-collapse:collapse;
            margin-top:15px;
        }
        th { background:#3498db; color:white; padding:10px; }
        td { padding:8px; text-align:center; }
        tr:nth-child(even) { background:#f2f2f2; }
        .btn { padding:6px 10px; color:white;
               text-decoration:none; border-radius:4px; }
        .edit { background:#27ae60; }
        .delete { background:#e74c3c; }
        </style>
        """

# ==============================
# JALANKAN SERVER
# ==============================

server = HTTPServer(("localhost", 8000), MyHandler)
print("Server jalan di http://localhost:8000")
server.serve_forever()
