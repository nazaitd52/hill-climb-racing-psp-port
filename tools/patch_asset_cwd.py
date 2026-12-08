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
                int chdirResult = sceIoChdir(appDir);\n                FILE* log = fopen("hcr_asset_log.txt", "w");\n                if (log) {\n                    SceIoStat stat;\n                    memset(&stat, 0, sizeof(stat));\n                    fprintf(log, "EBOOT=%s\\nCHDIR=%s (%d)\\n", bootFile, appDir, chdirResult);\n                    int assetsOk = sceIoGetstat("assets/coin-icon.tex", &stat);\n                    fprintf(log, "coin-icon.tex=%d\\n", assetsOk);\n                    assetsOk = sceIoGetstat("assets/fonts/gamefont_0.tex", &stat);\n                    fprintf(log, "font-atlas.tex=%d\\n", assetsOk);\n                    fclose(log);\n                }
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

# Add a startup asset-load trace so a PSP test can identify missing files.
tex_path = Path("src/graphics/Texture.cpp")
if tex_path.exists():
    tex = tex_path.read_text(encoding="utf-8")
    if "HCR_AssetLoadTrace" not in tex:
        marker = "bool Texture::Load(const char* filepath) {"
        helper = """#if defined(__PSP__)
static void HCR_AssetLoadTrace(const char* path, const char* resolved, bool ok) {
    FILE* log = fopen("hcr_asset_log.txt", "a");
    if (log) {
        fprintf(log, "%s | %s | %s\\n", ok ? "OK" : "FAIL",
                path ? path : "(null)", resolved ? resolved : "-");
        fclose(log);
    }
}
#endif

"""
        if marker not in tex:
            raise SystemExit("Texture::Load anchor not found")
        tex = tex.replace(marker, helper + marker, 1)
        tex = tex.replace(
            """    if (LoadTex(texPath)) {
        return true;
    }
    if (strcmp(texPath, filepath) != 0 && LoadTex(filepath)) {
        return true;
    }

    printf("Failed to load texture: %s\\n", texPath);
    return false;""",
            """    if (LoadTex(texPath)) {
        HCR_AssetLoadTrace(filepath, texPath, true);
        return true;
    }
    if (strcmp(texPath, filepath) != 0 && LoadTex(filepath)) {
        HCR_AssetLoadTrace(filepath, filepath, true);
        return true;
    }

    HCR_AssetLoadTrace(filepath, texPath, false);
    printf("Failed to load texture: %s\\n", texPath);
    return false;""",
            1,
        )
        tex_path.write_text(tex, encoding="utf-8")
