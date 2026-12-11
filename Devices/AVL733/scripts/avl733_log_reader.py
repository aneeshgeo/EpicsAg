
import os
import re
import time
import epics

LOG_FILE = '/home/epics/avl733/logs/avl733_serial.log'
PV_NAME = 'AVL733:LOG:TXRX'
MAX_CHARS = 15000
UPDATE_INTERVAL = 0.5

HEADER = re.compile(
    r'^(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}\.\d+) '
    r'\[([^,]+),[^]]*\] .*?\s(read|write)\s+\d+\s*$'
)

def visible(data):
    return data.replace('\x02', r'\x02').replace('\x03', r'\x03').strip()

def format_log(content):
    lines = content.splitlines()
    output = []
    pending = ''
    pending_time = None
    pending_port = None

    i = 0
    while i < len(lines):
        match = HEADER.match(lines[i])
        if not match:
            i += 1
            continue

        timestamp, port, direction = match.groups()
        data = lines[i + 1] if i + 1 < len(lines) else ''

        # Skip the second, escaped duplicate representation.
        i += 3

        if direction == 'write':
            if pending:
                pending = ''
                pending_time = None
                pending_port = None

            message = visible(data)
            if message:
                output.append(
                    f'{timestamp}; {port}; Write: {message}'
                )

        else:
            if not pending:
                pending_time = timestamp
                pending_port = port

            # A new STX means a previous incomplete response can be discarded.
            if '\x02' in data and pending and '\x03' not in pending:
                pending = ''
                pending_time = timestamp
                pending_port = port

            pending += data

            if '\x03' in pending:
                message = visible(pending)
                output.append(
                    f'{pending_time}; {pending_port}; Read: {message}'
                )
                pending = ''
                pending_time = None
                pending_port = None

    return '\n'.join(output)

pv = epics.PV(PV_NAME)
if not pv.wait_for_connection(timeout=10):
    raise RuntimeError(f'Cannot connect to {PV_NAME}')

print('AVL733 formatted TX/RX log reader started')

last_display = None

while True:
    try:
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r', errors='replace') as log:
                content = log.read()

            display = format_log(content)[-MAX_CHARS:]

            if display != last_display:
                pv.put(display.encode('ascii', errors='replace'), wait=True)
                last_display = display

    except Exception as error:
        print('Log reader error:', error)

    time.sleep(UPDATE_INTERVAL)
