#!/usr/bin/env python3
"""
Builds the native C++20 Project: 54 shared library:
  - Linux / Kaggle / Colab / AWS: cloud-server/native/libproject54_core.so (g++ -O3 -std=c++20 -shared -fPIC)
  - Windows:                      cloud-server/native/project54_core.dll   (MSVC cl.exe /std:c++20 /O2 /LD)
Zero Unreal Engine headers required — compiles our exact verified src/gameplay/core/*.cpp kernel!
"""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NATIVE_DIR = Path(__file__).resolve().parent
CORE_DIR = ROOT / "src" / "gameplay" / "core"

CPP_SOURCES = [
    NATIVE_DIR / "project54_c_api.cpp",
    CORE_DIR / "JsonDataLoader.cpp",
    CORE_DIR / "FreeAimController.cpp",
    CORE_DIR / "SpringRecoilSolver.cpp",
    CORE_DIR / "BallisticsSolver.cpp",
    CORE_DIR / "WeaponStateMachine.cpp",
    CORE_DIR / "HealthSuppression.cpp",
    CORE_DIR / "TrueFirstPersonIK.cpp",
]


def find_vcvars64() -> str | None:
    candidates = [
        r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def build() -> Path:
    system = platform.system().lower()
    if system == "windows":
        out_dll = NATIVE_DIR / "project54_core.dll"
        vcvars = find_vcvars64()
        if vcvars:
            src_args = " ".join(f'"{s}"' for s in CPP_SOURCES)
            obj_dir = NATIVE_DIR / "obj"
            obj_dir.mkdir(parents=True, exist_ok=True)
            bat = obj_dir / "build_msvc.bat"
            bat.write_text(
                "@echo off\r\n"
                f'call "{vcvars}" >nul\r\n'
                f'cl /nologo /std:c++20 /O2 /EHsc /MD /W3 /DP54_C_API_EXPORTS '
                f'/I"{CORE_DIR}" /I"{NATIVE_DIR}" '
                f'{src_args} /LD /Fe:"{out_dll}" /Fo"{obj_dir.as_posix()}/"\r\n',
                encoding="utf-8",
            )
            print("[BUILD] Compiling native Windows C++20 DLL with MSVC...")
            r = subprocess.run(["cmd.exe", "/c", str(bat)], capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout)
                print(r.stderr, file=sys.stderr)
                raise RuntimeError(f"MSVC build failed with code {r.returncode}")
            print(f"[OK] Built {out_dll} ({out_dll.stat().st_size:,} bytes)")
            return out_dll
        gpp = shutil.which("g++")
        if gpp:
            cmd = [
                gpp, "-O3", "-std=c++20", "-shared", "-DP54_C_API_EXPORTS",
                f"-I{CORE_DIR}", f"-I{NATIVE_DIR}",
                *[str(s) for s in CPP_SOURCES],
                "-o", str(out_dll),
            ]
            subprocess.run(cmd, check=True)
            print(f"[OK] Built {out_dll} ({out_dll.stat().st_size:,} bytes)")
            return out_dll
        raise RuntimeError("No C++20 compiler (MSVC or g++) found on Windows.")
    else:
        out_so = NATIVE_DIR / "libproject54_core.so"
        cxx = shutil.which("g++") or shutil.which("clang++")
        if not cxx:
            raise RuntimeError("No g++ or clang++ found on Linux.")
        cmd = [
            cxx, "-O3", "-std=c++20", "-shared", "-fPIC", "-DP54_C_API_EXPORTS",
            f"-I{CORE_DIR}", f"-I{NATIVE_DIR}",
            *[str(s) for s in CPP_SOURCES],
            "-o", str(out_so),
        ]
        print(f"[BUILD] Compiling native Linux C++20 shared library with {cxx}...")
        subprocess.run(cmd, check=True)
        print(f"[OK] Built {out_so} ({out_so.stat().st_size:,} bytes)")
        return out_so


if __name__ == "__main__":
    build()
