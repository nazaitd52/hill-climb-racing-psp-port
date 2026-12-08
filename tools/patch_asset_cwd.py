#!/usr/bin/env python3
"""Make PSP relative asset paths resolve and trace missing textures."""
from pathlib import Path

path = Path("src/core/System.cpp")
src = path.read_text(encoding="utf-8")

if "#include <pspiofilemgr.h>" not in src:
    src = src.replace(
        '#include <psppower.h>',
        '#include <psppower.h>\n#include <pspiofilemgr.h>\n#include <string.h>\n#include <stdio.h>',
        1,
    )

anchor = "bool System::Init() {\n"
patch = r"""bool System::Init() {
    // Relative paths normally start beside EBOOT.PBP. If not, recover the
    // standard install folders used by the PSP package.
    SceIoStat assetStat;
    memset(&assetStat, 0, sizeof(assetStat));
    if (sceIoGetstat("assets/coin-icon.tex", &assetStat) < 0) {
        if (sceIoChdir("ms0:/PSP/GAME/HILLRACING") < 0) {
            sceIoChdir("ms0:/PSP/GAME/HCR");
        }
    }
    FILE* assetLog = fopen("hcr_asset_log.txt", "w");
    if (assetLog) {
        int coinStatus = sceIoGetstat("assets/coin-icon.tex", &assetStat);
        fprintf(assetLog, "coin-icon.tex=%d\n", coinStatus);
        int fontStatus = sceIoGetstat("assets/fonts/gamefont_0.tex", &assetStat);
        fprintf(assetLog, "font-atlas.tex=%d\n", fontStatus);
        fclose(assetLog);
    }
"""
if "sceIoGetstat(\"assets/coin-icon.tex\"" not in src:
    if anchor not in src:
        raise SystemExit("System::Init anchor not found")
    src = src.replace(anchor, patch, 1)

path.write_text(src, encoding="utf-8")
print("PSP asset directory fallback and startup checks patched")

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
