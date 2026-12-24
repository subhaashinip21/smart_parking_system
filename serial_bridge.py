"""Forward live parking counts from Flask to an Arduino over USB serial."""

import argparse
import json
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

import serial


def read_stats(url):
    with urlopen(url, timeout=3) as response:
        stats = json.loads(response.read().decode("utf-8"))

    keys = ("total", "occupied", "available")
    if not isinstance(stats, dict) or any(
        isinstance(stats.get(key), bool) or not isinstance(stats.get(key), int)
        or stats[key] < 0
        for key in keys
    ):
        raise ValueError("The stats API returned invalid slot counts")

    return tuple(stats[key] for key in keys)


def main():
    parser = argparse.ArgumentParser(
        description="Send the Flask parking slot counts to an Arduino Uno LCD."
    )
    parser.add_argument("--port", required=True, help="Arduino serial port, for example COM3")
    parser.add_argument("--url", default="http://127.0.0.1:5000/api/stats")
    parser.add_argument("--baud", type=int, default=9600)
    parser.add_argument("--interval", type=float, default=1.5)
    args = parser.parse_args()

    if args.baud <= 0 or args.interval <= 0:
        parser.error("--baud and --interval must be greater than zero")

    try:
        with serial.Serial(args.port, args.baud, timeout=2) as arduino:
            # Opening the Uno's serial port resets it; allow its sketch to start.
            time.sleep(2)
            print(f"Connected to Arduino on {args.port}; reading {args.url}")
            last_payload = None

            while True:
                try:
                    total, occupied, available = read_stats(args.url)
                    payload = f"{total},{occupied},{available}\n"
                    if payload != last_payload:
                        arduino.write(payload.encode("ascii"))
                        arduino.flush()
                        print(
                            f"LCD updated: total={total}, occupied={occupied}, "
                            f"available={available}"
                        )
                        last_payload = payload
                except (URLError, TimeoutError, json.JSONDecodeError, ValueError) as error:
                    print(f"Could not read valid parking stats: {error}", file=sys.stderr)

                time.sleep(args.interval)
    except serial.SerialException as error:
        print(f"Could not use Arduino serial port {args.port}: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nSerial bridge stopped.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
