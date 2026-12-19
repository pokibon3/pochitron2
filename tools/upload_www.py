#!/usr/bin/env python3
"""Put a web page (penplot.html) on pochitron2 over WiFi.

The file goes through the file API (POST /server/files/upload, root=www)
into the board's /data/www, beside Mainsail; nothing else on the board's
storage changes (G-code, printer.cfg and the settings stay).  Then the
page opens at http://<host>/<name>.

  python3 tools/upload_www.py                       # tools/penplot.html -> 192.168.4.1
  python3 tools/upload_www.py --host 192.168.1.50 tools/penplot.html

Needs ESP32Klipper with the "www" root (built after Dec 2026).
"""
import argparse
import os
import sys
import urllib.error
import urllib.request
import uuid

here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
ap.add_argument('file', nargs='?', default=os.path.join(here, 'penplot.html'))
ap.add_argument('--host', default='192.168.4.1')
ap.add_argument('--port', type=int, default=80)
ap.add_argument('--name', help='name on the board (default: the file name)')
a = ap.parse_args()

name = a.name or os.path.basename(a.file)
if name.lower() in ('index.html',) or '/' in name:
    sys.exit(f'{name}: not this one (Mainsail\'s own page)')
data = open(a.file, 'rb').read()
base = f'http://{a.host}:{a.port}'

b = uuid.uuid4().hex
body = (f'--{b}\r\nContent-Disposition: form-data; name="root"\r\n\r\nwww\r\n'
        f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
        'Content-Type: text/html\r\n\r\n').encode() + data + f'\r\n--{b}--\r\n'.encode()
req = urllib.request.Request(base + '/server/files/upload', data=body, method='POST',
                             headers={'Content-Type': 'multipart/form-data; boundary=' + b})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        r.read()
except urllib.error.HTTPError as e:
    msg = e.read().decode(errors='replace')
    if 'Bad upload' in msg:
        sys.exit('the board has no "www" root: update ESP32Klipper (app-flash) first')
    sys.exit(f'upload failed: {e.code} {msg}')
except OSError as e:
    sys.exit(f'{base}: {e}')

# Read it back: the page must be served as it was sent
with urllib.request.urlopen(f'{base}/{name}', timeout=30) as r:
    back = r.read()
if back != data:
    sys.exit(f'{name}: sent {len(data)} bytes, the board serves {len(back)}')
print(f'{name}: {len(data)} bytes -> {base}/{name}')
