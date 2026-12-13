#!/usr/bin/env python3
"""
Builds the unified native C++20 Project: 54 V3 shared library:
  - Linux / Kaggle / Colab / AWS: cloud-server/native/libproject54_core.so (g++ -O3 -std=c++20 -shared -fPIC)
  - Windows:                      cloud-server/native/project54_core.dll   (MSVC cl.exe /std:c++20 /O2 /LD)
Also stages the compiled binary into godot-v2/bin/ for Godot 4.4 GDExtension loading!

Compiles BOTH verified pure-C++20 simulation kernels with ZERO Unreal headers:
  1. GameplayCore (src/gameplay/core/*.cpp: FreeAim, SpringRecoil, Ballistics, WeaponFSM, HealthSuppression, TrueFirstPersonIK)
  2. TacticalAIKernel (src/ai/core/TacticalAIKernel.cpp + TacticalAIKernelCAPI.cpp)
  3. Godot 4.4 GDExtension C++20 shim (cloud-server/native/p54_gdext_entry.cpp)
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NATIVE_DIR = Path(__file__).resolve().parent
CORE_DIR = ROOT / "src" / "gameplay" / "core"
AI_CORE_DIR = ROOT / "src" / "ai" / "core"
GODOT_BIN_DIR = ROOT / "godot-v2" / "bin"

CPP_SOURCES = [
    NATIVE_DIR / "project54_c_api.cpp",
    NATIVE_DIR / "p54_gdext_entry.cpp",
    CORE_DIR / "JsonDataLoader.cpp",
    CORE_DIR / "FreeAimController.cpp",
    CORE_DIR / "SpringRecoilSolver.cpp",
    CORE_DIR / "BallisticsSolver.cpp",
    CORE_DIR / "WeaponStateMachine.cpp",
    CORE_DIR / "HealthSuppression.cpp",
    CORE_DIR / "TrueFirstPersonIK.cpp",
    AI_CORE_DIR / "TacticalAIKernel.cpp",
    AI_CORE_DIR / "TacticalAIKernelCAPI.cpp",
]


def _detect_gdextension_include_dir() -> Path | None:
    candidates: list[Path] = []
    env_dir = os.environ.get("GODOT_GDEXTENSION_INCLUDE", "").strip()
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.extend([
        NATIVE_DIR / "gdextension",
        ROOT / "third_party" / "godot-cpp" / "gdextension",
        Path("/tmp/godot/gdextension"),
    ])
    for d in candidates:
        if (d / "gdextension_interface.h").is_file():
            return d
    return None


def _stage_into_godot_bin(built_lib: Path) -> None:
    try:
        GODOT_BIN_DIR.mkdir(parents=True, exist_ok=True)
        dest = GODOT_BIN_DIR / built_lib.name
        shutil.copy2(built_lib, dest)
        print(f"[STAGE] Synced GDExtension binary -> {dest}")
    except OSError as exc:
        print(f"[WARN] Could not stage {built_lib.name} into {GODOT_BIN_DIR}: {exc}", file=sys.stderr)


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
    for src in CPP_SOURCES:
        if not src.is_file():
            raise FileNotFoundError(f"Required C++20 source missing: {src}")

    gdext_inc = _detect_gdextension_include_dir()
    system = platform.system().lower()
    if system == "windows":
        out_dll = NATIVE_DIR / "project54_core.dll"
        vcvars = find_vcvars64()
        if vcvars:
            src_args = " ".join(f'"{s}"' for s in CPP_SOURCES)
            obj_dir = NATIVE_DIR / "obj"
            obj_dir.mkdir(parents=True, exist_ok=True)
            gdext_flags = f'/DP54_HAS_GDEXTENSION_HEADER /I"{gdext_inc}" ' if gdext_inc else ""
            bat = obj_dir / "build_msvc.bat"
            bat.write_text(
                "@echo off\r\n"
                f'call "{vcvars}" >nul\r\n'
                f'cl /nologo /std:c++20 /O2 /EHsc /MD /W3 /DP54_C_API_EXPORTS '
                f'{gdext_flags}'
                f'/I"{CORE_DIR}" /I"{AI_CORE_DIR}" /I"{NATIVE_DIR}" '
                f'{src_args} /LD /Fe:"{out_dll}" /Fo"{obj_dir.as_posix()}/"\r\n',
                encoding="utf-8",
            )
            print("[BUILD] Compiling unified Windows C++20 DLL (GameplayCore + TacticalAIKernel + GDExt) with MSVC...")
            r = subprocess.run(["cmd.exe", "/c", str(bat)], capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout)
                print(r.stderr, file=sys.stderr)
                raise RuntimeError(f"MSVC build failed with code {r.returncode}")
            print(f"[OK] Built {out_dll} ({out_dll.stat().st_size:,} bytes)")
            _stage_into_godot_bin(out_dll)
            return out_dll
        gpp = shutil.which("g++")
        if gpp:
            cmd = [
                gpp, "-O3", "-std=c++20", "-Wall", "-Wextra", "-shared", "-DP54_C_API_EXPORTS",
                f"-I{CORE_DIR}", f"-I{AI_CORE_DIR}", f"-I{NATIVE_DIR}",
            ]
            if gdext_inc:
                cmd.extend(["-DP54_HAS_GDEXTENSION_HEADER", f"-I{gdext_inc}"])
            cmd.extend([*[str(s) for s in CPP_SOURCES], "-o", str(out_dll)])
            subprocess.run(cmd, check=True)
            print(f"[OK] Built {out_dll} ({out_dll.stat().st_size:,} bytes)")
            _stage_into_godot_bin(out_dll)
            return out_dll
        raise RuntimeError("No C++20 compiler (MSVC or g++) found on Windows.")
    else:
        out_so = NATIVE_DIR / "libproject54_core.so"
        cxx = shutil.which("g++") or shutil.which("clang++")
        if not cxx:
            raise RuntimeError("No g++ or clang++ found on Linux.")
        cmd = [
            cxx, "-O3", "-std=c++20", "-Wall", "-Wextra", "-shared", "-fPIC", "-DP54_C_API_EXPORTS",
            f"-I{CORE_DIR}", f"-I{AI_CORE_DIR}", f"-I{NATIVE_DIR}",
        ]
        if gdext_inc:
            cmd.extend(["-DP54_HAS_GDEXTENSION_HEADER", f"-I{gdext_inc}"])
        cmd.extend([*[str(s) for s in CPP_SOURCES], "-o", str(out_so)])
        print(f"[BUILD] Compiling unified Linux C++20 shared library (GameplayCore + TacticalAIKernel + GDExt) with {cxx}...")
        subprocess.run(cmd, check=True)
        print(f"[OK] Built {out_so} ({out_so.stat().st_size:,} bytes)")
        _stage_into_godot_bin(out_so)
        return out_so


if __name__ == "__main__":
    build()
