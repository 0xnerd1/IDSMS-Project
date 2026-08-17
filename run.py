import os
import sys
import socket

sys.path.insert(0, os.path.dirname(__file__))

port = int(os.environ.get("PORT") or 5000)

# Bind the port IMMEDIATELY so Replit's port detector sees it right away.
# We keep the socket open and hand it to Werkzeug after initialisation.
_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
_sock.bind(("0.0.0.0", port))
_sock.listen(5)

# Now do the heavier init (still fast, but after the port is bound)
from app import create_app
from seed import seed_db

app = create_app()

with app.app_context():
    seed_db()

# Hand the pre-bound socket to Werkzeug so there is no port rebind gap
from werkzeug.serving import make_server

server = make_server("0.0.0.0", port, app, fd=_sock.fileno())
server.serve_forever()
