#!/usr/bin/env python3
"""Turns a Pocket Native checkout into R3Decomps. Usage: python3 apply.py <checkout>"""
import os, pathlib, re, sys

root = pathlib.Path(sys.argv[1])
filters = root / "frontend/src/filters"
base = (filters / "Scanlines.glsl").read_text()
head = base[base.index("#if defined(VERTEX)"):base.index("uniform float LINES;")]

def edit(path, old, new):
    text = path.read_text()
    assert old in text, f"Patch point missing in {path}: {old}"
    path.write_text(text.replace(old, new))

VIBRANT = """    float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b));
    c = mix(vec3(luma(c)), c, 1.0 + 0.45 * S * (1.0 - hi + lo));
"""
OLED = """    c = max(c - 0.025 * S, 0.0) / (1.0 - 0.025 * S);
    c = mix(c, c * c * (3.0 - 2.0 * c), 0.35 * S);
"""
RIM = """    float d = max(luma(c) - get(vec2(2, 0)), 0.0) + max(luma(c) - get(vec2(-2, 0)), 0.0)
            + max(luma(c) - get(vec2(0, 2)), 0.0) + max(luma(c) - get(vec2(0, -2)), 0.0);
    c += vec3(1.0, 0.92, 0.8) * min(d, 1.0) * 0.28 * S;
"""
SHADE = """    float near = (get(vec2(3, 3)) + get(vec2(-3, -3)) + get(vec2(3, -3)) + get(vec2(-3, 3))) * 0.25;
    c *= 1.0 - clamp(near - luma(c), 0.0, 0.5) * 0.55 * S;
"""
AIR = """    float glow = max(get(vec2(4, 0)) - 0.6, 0.0) + max(get(vec2(-4, 0)) - 0.6, 0.0)
               + max(get(vec2(0, 4)) - 0.6, 0.0) + max(get(vec2(0, -4)) - 0.6, 0.0);
    c += glow * 0.4 * S;
    c = mix(c, c * vec3(0.96, 0.99, 1.05), (1.0 - luma(c)) * S);
"""
effects = {"R3 Vibrant": [VIBRANT], "R3 OLED": [OLED], "R3 Edge glow": [RIM],
           "R3 Soft shade": [SHADE], "R3 Atmosphere": [AIR],
           "R3 Cinematic": [SHADE, RIM, AIR, VIBRANT, OLED]}
for name, parts in effects.items():
    body = ('#pragma parameter S "Effect strength" 1.0 0.0 1.5 0.05\n' + head +
            "uniform float S;\nfloat luma(vec3 v) { return dot(v, vec3(0.299, 0.587, 0.114)); }\n"
            "float get(vec2 o) { return luma(COMPAT_TEXTURE(Texture, at + o / vec2(400.0, 240.0)).rgb); }\n"
            "void main() {\n    vec3 c = COMPAT_TEXTURE(Texture, at).rgb;\n" +
            "".join("    {\n" + p + "    }\n" for p in parts) +
            "    FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);\n}\n#endif\n")
    (filters / f"{name}.glsl").write_text(body)

rs = root / "frontend/src/filters.rs"
rows = "".join(f', ("{n}", include_str!("filters/{n}.glsl"))' for n in effects)
edit(rs, "const BUILT_IN: [(&str, &str); 2]", "const BUILT_IN: [(&str, &str); 8]")
edit(rs, 'include_str!("filters/Scanlines.glsl"))]', 'include_str!("filters/Scanlines.glsl"))' + rows + "]")

# name, package, APK file
build = root / ".github/scripts/build-test-apk.sh"
edit(build, "io.github.pocketnative.test 'Pocket Native (test)'", "io.github.r3decomps R3Decomps")
edit(build, "pocket-native-test.apk", "R3Decomps.apk")

# stop the in-app updater offering upstream's builds
repo = os.environ.get("GITHUB_REPOSITORY", "r3decomps/r3decomps")
edit(root / "android/app/java/io/github/pocketnative/Launcher.java",
     "repos/whovian64/pocket-native/releases/latest", f"repos/{repo}/releases/latest")

# icon: two stacked screens
res = root / "android/app/res"
vec = '''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#14102B" android:pathData="M0,0h108v108H0z"/>
    <path android:fillColor="#FF4FA3" android:pathData="M30,27h48a4,4 0,0 1,4 4v20H26V31a4,4 0,0 1,4 -4z"/>
    <path android:fillColor="#35E0D0" android:pathData="M26,56h56v21a4,4 0,0 1,-4 4H30a4,4 0,0 1,-4 -4z"/>
    <path android:strokeColor="#14102B" android:strokeWidth="4" android:strokeLineCap="round" android:strokeLineJoin="round"
        android:pathData="M37,76V61h6a4.5,4.5 0,0 1,0 9h-6M43,70l5,6M58,61h11l-6,6a4.8,4.8 0,1 1,-5 7"/>
</vector>
'''
(res / "drawable").mkdir(exist_ok=True)
(res / "drawable/r3.xml").write_text(vec)
icons = list((res / "mipmap-anydpi-v26").glob("*.xml"))
assert icons, "no adaptive icon found"
for f in icons:
    f.write_text('<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                 '    <background android:drawable="@android:color/black"/>\n'
                 '    <foreground android:drawable="@drawable/r3"/>\n</adaptive-icon>\n')
print("R3Decomps applied.")

# dual-screen home
import shutil
java = root / "android/app/java/io/github/pocketnative"
shutil.copy(pathlib.Path(__file__).parent / "Home.java", java / "Home.java")
launcher = java / "Launcher.java"
src = launcher.read_text()
# open up what Home calls
for name in ["games", "play", "showGame", "showTab", "showSettings", "buildGames", "name",
             "gameProcess", "prefs", "IMPORT_TEXTURES", "SETTINGS", "GAMES"]:
    src, n = re.subn(rf"^(    )private ((?:static |final )*[^=(\n]*?\b{name}\b)", r"\1\2", src, count=1, flags=re.M)
    if not n:
        print("note: not private or not matched:", name)
launcher.write_text(src)
edit(launcher, "    protected void onResume() {\n        super.onResume();\n",
     "    protected void onResume() {\n        super.onResume();\n        getWindow().getDecorView().post(home::show);\n")
edit(launcher, "    protected void onActivityResult(int request, int result, Intent data) {\n",
     "    protected void onActivityResult(int request, int result, Intent data) {\n"
     "        if (request == Home.PICK_ROM) {\n"
     "            if (result == RESULT_OK && data != null) {\n"
     "                home.picked(data.getData());\n"
     "            }\n"
     "            return;\n"
     "        }\n")
edit(launcher, "    protected void onCreate(Bundle state) {\n",
     "    protected void onCreate(Bundle state) {\n")
src = launcher.read_text()
at = src.index("    @Override\n    protected void onCreate(Bundle state)")
launcher.write_text(src[:at] + "    private final Home home = new Home(this);\n\n"
    "    @Override\n    protected void onStop() {\n        home.hide();\n        super.onStop();\n    }\n\n" + src[at:])
print("Dual-screen home added.")

# lighter texture packs: 4096px uncompressed pictures can be 80+ MB each
edit(root / "engine/gpu/src/raster/gles.rs", "material.picture(4096)", "material.picture(1024)")
edit(root / "engine/gpu/src/pack.rs", "(cores / 2).clamp(1, 4)", "(cores / 4).clamp(1, 2)")

# R3Decomps colours and wording (folder names stay, so saves and imports still work)
src = launcher.read_text()
for old, new in [("GREY = 0xFF3A3A3A", "GREY = 0xFF2A2450"),
                 ("BLUE = 0xFF2F6FE0", "BLUE = 0xFF7A3FD0"),
                 ("LIGHT_BLUE = 0xFF5A8FF0", "LIGHT_BLUE = 0xFFFF4FA3"),
                 ("Open Pocket Native to play", "Open R3Decomps to play"),
                 ("Built with Pocket Native ", "Built with R3Decomps "),
                 ("let Pocket Native manage", "let R3Decomps manage"),
                 ("this version of Pocket Native", "this version of R3Decomps")]:
    src = src.replace(old, new)
launcher.write_text(src)
print("Texture limit and colours applied.")

# own folder in the Files app, and build pause/cancel
shutil.copy(pathlib.Path(__file__).parent / "GameFiles.java", java / "GameFiles.java")
edit(root / "android/app/AndroidManifest.xml", "        <service\n",
     '        <provider\n            android:name="io.github.pocketnative.GameFiles"\n'
     '            android:authorities="@PACKAGE@.files"\n            android:exported="true"\n'
     '            android:grantUriPermissions="true"\n'
     '            android:permission="android.permission.MANAGE_DOCUMENTS">\n'
     '            <intent-filter>\n                <action android:name="android.content.action.DOCUMENTS_PROVIDER" />\n'
     '            </intent-filter>\n        </provider>\n        <service\n')
src = launcher.read_text()
for name in ["busyBuilding", "deleteAll"]:
    src = re.sub(rf"^    private ((?:static )?\S+ {name}\()", r"    \1", src, count=1, flags=re.M)
launcher.write_text(src)

# public-domain libretro shaders, fetched at build time and built in
import urllib.request
RA = "https://raw.githubusercontent.com/libretro/glsl-shaders/5d06afcc1ec8e17358b7cd09116f2e6157735f93/"
extra = {"Sharp pixels": "interpolation/shaders/sharp-bilinear-simple.glsl", "LCD3x": "handheld/shaders/lcd3x.glsl"}
for name, path in extra.items():
    urllib.request.urlretrieve(RA + path, filters / f"{name}.glsl")
rows = "".join(f', ("{n}", include_str!("filters/{n}.glsl"))' for n in extra)
edit(rs, "const BUILT_IN: [(&str, &str); 8]", "const BUILT_IN: [(&str, &str); 10]")
edit(rs, 'include_str!("filters/R3 Cinematic.glsl"))', 'include_str!("filters/R3 Cinematic.glsl"))' + rows)
print("Folder, build controls and shaders applied.")

# bicubic, FXAA and sharpen
common = head + ("uniform float S;\nuniform vec2 TextureSize;\n" if "uniform vec2 TextureSize;" not in head else "uniform float S;\n")
tap = "#define T(p) COMPAT_TEXTURE(Texture, p).rgb\n"
more = {
"Bicubic": """vec4 w(float t) {
    float a = t * t, b = a * t;
    return 0.5 * vec4(-b + 2.0*a - t, 3.0*b - 5.0*a + 2.0, -3.0*b + 4.0*a + t, b - a);
}
void main() {
    vec2 p = at * TextureSize - 0.5, f = fract(p), base = floor(p) + 0.5;
    vec4 x = w(f.x), y = w(f.y);
    vec3 c = vec3(0.0);
    for (int j = 0; j < 4; j++)
        for (int i = 0; i < 4; i++)
            c += T((base + vec2(float(i - 1), float(j - 1))) / TextureSize) * x[i] * y[j];
    FragColor = vec4(clamp(mix(T(at), c, min(S, 1.0)), 0.0, 1.0), 1.0);
}
""",
"FXAA": """float l(vec3 v) { return dot(v, vec3(0.299, 0.587, 0.114)); }
void main() {
    vec2 px = 1.0 / TextureSize;
    vec3 m = T(at);
    float nw = l(T(at - px)), se = l(T(at + px));
    float ne = l(T(at + vec2(px.x, -px.y))), sw = l(T(at + vec2(-px.x, px.y)));
    float lo = min(l(m), min(min(nw, ne), min(sw, se)));
    float hi = max(l(m), max(max(nw, ne), max(sw, se)));
    vec2 d = vec2((sw + se) - (nw + ne), (nw + sw) - (ne + se));
    float scale = 1.0 / (min(abs(d.x), abs(d.y)) + max((nw + ne + sw + se) * 0.03125, 0.0078125));
    d = clamp(d * scale, -8.0, 8.0) * px;
    vec3 a = 0.5 * (T(at - d / 6.0) + T(at + d / 6.0));
    vec3 b = a * 0.5 + 0.25 * (T(at - d * 0.5) + T(at + d * 0.5));
    vec3 c = (l(b) < lo || l(b) > hi) ? a : b;
    FragColor = vec4(mix(m, c, min(S, 1.0)), 1.0);
}
""",
"Sharpen": """void main() {
    vec2 px = 1.0 / TextureSize;
    vec3 m = T(at);
    vec3 n = T(at - vec2(0.0, px.y)), s = T(at + vec2(0.0, px.y));
    vec3 w = T(at - vec2(px.x, 0.0)), e = T(at + vec2(px.x, 0.0));
    vec3 lo = min(m, min(min(n, s), min(w, e))), hi = max(m, max(max(n, s), max(w, e)));
    vec3 c = m + (4.0 * m - n - s - w - e) * 0.2 * S;
    FragColor = vec4(clamp(c, lo, hi), 1.0);
}
""",
}
for name, body in more.items():
    (filters / f"{name}.glsl").write_text('#pragma parameter S "Effect strength" 1.0 0.0 1.5 0.05\n' + common + tap + body + "#endif\n")
rows = "".join(f', ("{n}", include_str!("filters/{n}.glsl"))' for n in more)
edit(rs, "const BUILT_IN: [(&str, &str); 10]", "const BUILT_IN: [(&str, &str); 13]")
edit(rs, 'include_str!("filters/LCD3x.glsl"))', 'include_str!("filters/LCD3x.glsl"))' + rows)
print("Three more filters added.")
