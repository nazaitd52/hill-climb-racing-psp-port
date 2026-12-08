#!/usr/bin/env python3
"""Make PSP relative asset paths resolve beside the running EBOOT.PBP."""
from pathlib import Path

path = Path("src/core/System.cpp")
src = path.read_text(encoding="utf-8")

if "#include <pspinit.h>" not in src:
    src = src.replace(
        '#include <psppower.h>',
        '#include <psppower.h>\n#include <pspinit.h>\n#include <pspiofilemgr.h>\n#include <string.h>',
        1,
    )

anchor = "bool System::Init() {\n"
patch = """bool System::Init() {
    // XMB/ARK can launch an EBOOT from a folder whose name is chosen by the user.
    // Resolve the executable's actual directory instead of assuming a fixed path.
    const char* bootFile = sceKernelInitFileName();
    if (bootFile && bootFile[0]) {
        char appDir[256];
        size_t bootLen = strlen(bootFile);
        if (bootLen < sizeof(appDir)) {
            memcpy(appDir, bootFile, bootLen + 1);
            char* lastSlash = strrchr(appDir, '/');
            if (lastSlash) {
                *lastSlash = '\\0';
                sceIoChdir(appDir);
            }
        }
    }
"""
if "sceKernelInitFileName()" not in src:
    if anchor not in src:
        raise SystemExit("System::Init anchor not found")
    src = src.replace(anchor, patch, 1)

path.write_text(src, encoding="utf-8")
print("PSP asset working directory now follows sceKernelInitFileName()")
