#!/usr/bin/env python3
from pathlib import Path
import sys

p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("src/graphics/Renderer2D.cpp")
s = p.read_text(encoding="utf-8")
repls = [
("""    sBatchTexture = tex;
    int base = sBatchQuadCount * 6;
""", """    sBatchTexture = tex;
#if defined(__PSP__)
    // sceGuDrawArray with GU_TEXTURE_32BITF expects texel coordinates.
    const float texelU = (float)tex->GetTextureWidth();
    const float texelV = (float)tex->GetTextureHeight();
    u0 *= texelU; u1 *= texelU; u2 *= texelU; u3 *= texelU;
    v0 *= texelV; v1 *= texelV; v2 *= texelV; v3 *= texelV;
#endif
    int base = sBatchQuadCount * 6;
"""),
("""    float maxU = tex->GetMaxU();
    float maxV = tex->GetMaxV();
    float cu = 0.5f * maxU;
    float cv = 0.5f * maxV;
""", """    float maxU = tex->GetMaxU();
    float maxV = tex->GetMaxV();
#if defined(__PSP__)
    maxU *= (float)tex->GetTextureWidth();
    maxV *= (float)tex->GetTextureHeight();
#endif
    float cu = 0.5f * maxU;
    float cv = 0.5f * maxV;
"""),
("""        float u = x * texScale - baseU;
        float vTop = baseV - y * texScale;
        float vBot = baseV - bottomY * texScale;
""", """        float u = x * texScale - baseU;
        float vTop = baseV - y * texScale;
        float vBot = baseV - bottomY * texScale;
#if defined(__PSP__)
        u *= (float)groundTex->GetTextureWidth();
        vTop *= (float)groundTex->GetTextureHeight();
        vBot *= (float)groundTex->GetTextureHeight();
#endif
"""),
("""            float u = x * uScale * maxU - baseU;

            v[i * 2 + 0].u = u;
""", """            float u = x * uScale * maxU - baseU;
#if defined(__PSP__)
            u *= (float)surfaceTex->GetTextureWidth();
#endif

            v[i * 2 + 0].u = u;
"""),
("""            v[i * 2 + 0].v = vTop;
""", """#if defined(__PSP__)
            v[i * 2 + 0].v = vTop * (float)surfaceTex->GetTextureHeight();
#else
            v[i * 2 + 0].v = vTop;
#endif
"""),
("""            v[i * 2 + 1].v = vBot;
""", """#if defined(__PSP__)
            v[i * 2 + 1].v = vBot * (float)surfaceTex->GetTextureHeight();
#else
            v[i * 2 + 1].v = vBot;
#endif
"""),
("""        float u = x * uScale * maxU - baseU;

        v[i * 2 + 0].u = u;
        v[i * 2 + 0].v = 0.0f;
""", """        float u = x * uScale * maxU - baseU;
#if defined(__PSP__)
        u *= (float)tex->GetTextureWidth();
#endif

        v[i * 2 + 0].u = u;
        v[i * 2 + 0].v = 0.0f;
"""),
("""        v[i * 2 + 1].v = maxV;
""", """#if defined(__PSP__)
        v[i * 2 + 1].v = maxV * (float)tex->GetTextureHeight();
#else
        v[i * 2 + 1].v = maxV;
#endif
""")
]
for old, new in repls:
    if old not in s:
        raise SystemExit("Patch anchor not found; source version differs.")
    s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("PSP UV fix applied:", p)
