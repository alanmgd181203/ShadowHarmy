#!/usr/bin/env python3
"""Lanza un tanto de velas 1m en sesión propia (no muere con el chat/terminal).

Uso:
  python3 lanzar_tanto.py --parte 2
  python3 lanzar_tanto.py --parte 3 --hilos 2
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description="Lanza descargar.py desprendido del shell.")
    ap.add_argument("--parte", type=int, required=True)
    ap.add_argument("--hilos", type=int, default=2)
    args = ap.parse_args()

    log = AQUI / f"tanto{args.parte}_log.txt"
    pidfile = AQUI / f"tanto{args.parte}.pid"
    py = sys.executable
    descargar = AQUI / "descargar.py"

    with log.open("a", encoding="utf-8") as stamp:
        stamp.write(
            f"\n##### LANZAR_TANTO {time.strftime('%Y-%m-%d %H:%M:%S')} "
            f"parte={args.parte} hilos={args.hilos} #####\n"
        )

    fout = open(log, "a", encoding="utf-8")
    cmd = [
        "caffeinate",
        "-dims",
        py,
        "-u",
        str(descargar),
        "--parte",
        str(args.parte),
        "--hilos",
        str(args.hilos),
    ]
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    # start_new_session = setsid: el ritual no se cae cuando cierra el agente/terminal
    proc = subprocess.Popen(
        cmd,
        cwd=str(AQUI),
        stdout=fout,
        stderr=subprocess.STDOUT,
        env=env,
        start_new_session=True,
    )
    pidfile.write_text(str(proc.pid) + "\n", encoding="utf-8")
    print(f"lanzado parte={args.parte} pid={proc.pid} log={log.name}", flush=True)

    time.sleep(2)
    try:
        os.kill(proc.pid, 0)
        print("vivo=SI", flush=True)
    except OSError:
        print("vivo=NO (revisa el log)", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
