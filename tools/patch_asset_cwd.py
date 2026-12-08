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
patch = r"""bool System::Init() {
    // Resolve the executable's actual directory; do not assume a fixed folder name.
    const char* bootFile = sceKernelInitFileName();
    if (bootFile && bootFile[0]) {
        char appDir[256];
        size_t bootLen = strlen(bootFile);
        if (bootLen < sizeof(appDir)) {
            memcpy(appDir, bootFile, bootLen + 1);
            char* lastSlash = strrchr(appDir, '/');
            if (lastSlash) {
                *lastSlash = '\0';
                int chdirResult = sceIoChdir(appDir);
                FILE* log = fopen("hcr_asset_log.txt", "w");
                if (log) {
                    SceIoStat stat;
                    memset(&stat, 0, sizeof(stat));
                    fprintf(log, "EBOOT=%s\nCHDIR=%s (%d)\n", bootFile, appDir, chdirResult);
                    int assetsOk = sceIoGetstat("assets/coin-icon.tex", &stat);
                    fprintf(log, "coin-icon.tex=%d\n", assetsOk);
                    assetsOk = sceIoGetstat("assets/fonts/gamefont_0.tex", &stat);
                    fprintf(log, "font-atlas.tex=%d\n", assetsOk);
                    fclose(log);
                }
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

# Trace individual texture loads to hcr_asset_log.txt on the PSP.
tex_path = Path("src/graphics/Texture.cpp")
if tex_path.exists():
    tex = tex_path.read_text(encoding="utf-8")
    if "HCR_AssetLoadTrace" not in tex:
        marker = "bool Texture::Load(const char* filepath) {"
        helper = r"""#if defined(__PSP__)
static void HCR_AssetLoadTrace(const char* path, const char* resolved, bool ok) {
    FILE* log = fopen("hcr_asset_log.txt", "a");
    if (log) {
        fprintf(log, "%s | %s | %s\n", ok ? "OK" : "FAIL",
                path ? path : "(null)", resolved ? resolved : "-");
        fclose(log);
    }
}
#endif

"""
        if marker not in tex:
            raise SystemExit("Texture::Load anchor not found")
        tex = tex.replace(marker, helper + marker, 1)
        old = r"""    if (LoadTex(texPath)) {
        return true;
    }
    if (strcmp(texPath, filepath) != 0 && LoadTex(filepath)) {
        return true;
    }

    printf("Failed to load texture: %s\n", texPath);
    return false;"""
        new = r"""    if (LoadTex(texPath)) {
        HCR_AssetLoadTrace(filepath, texPath, true);
        return true;
    }
    if (strcmp(texPath, filepath) != 0 && LoadTex(filepath)) {
        HCR_AssetLoadTrace(filepath, filepath, true);
        return true;
    }

    HCR_AssetLoadTrace(filepath, texPath, false);
    printf("Failed to load texture: %s\n", texPath);
    return false;"""
        if old not in tex:
            raise SystemExit("Texture::Load PSP branch not found")
        tex = tex.replace(old, new, 1)
        tex_path.write_text(tex, encoding="utf-8")
