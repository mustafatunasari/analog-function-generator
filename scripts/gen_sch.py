"""Generate the KiCad schematic for the EEE311 function generator (label-connected, block layout)."""
import sys, os, math, uuid, copy, json
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump, find, findall, Sym

KI = r"C:\Program Files\KiCad\10.0\share\kicad"
OUT = sys.argv[1]
PROJ = os.path.splitext(os.path.basename(OUT))[0]
ROOT = str(uuid.uuid5(uuid.NAMESPACE_DNS, "eee311-fg-root"))
_u = [0]
def uid():
    _u[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, "eee311-fg-%d" % _u[0]))

_libs = {}
def libsym(lib, name):
    if lib not in _libs:
        _libs[lib] = parse(open(os.path.join(KI, "symbols", lib + ".kicad_sym"), encoding="utf-8").read())[0]
    for e in findall(_libs[lib], "symbol"):
        if e[1] == name:
            ext = find(e, "extends")
            if not ext:
                return copy.deepcopy(e)
            base = libsym(lib, ext[1])
            # flatten: base graphics/pins, derived properties
            out = [Sym("symbol"), name]
            dprops = {p[1]: p for p in findall(e, "property")}
            for it in base[2:]:
                if isinstance(it, list) and it[0] == "property" and it[1] in dprops:
                    out.append(copy.deepcopy(dprops.pop(it[1])))
                elif isinstance(it, list) and it[0] == "symbol":
                    sub = copy.deepcopy(it); sub[1] = sub[1].replace(ext[1], name, 1); out.append(sub)
                else:
                    out.append(copy.deepcopy(it))
            out[2:2] = [copy.deepcopy(p) for p in dprops.values()]
            return out
    raise KeyError(lib + ":" + name)

used = {}       # lib_id -> embedded symbol
def use(lib_id):
    if lib_id not in used:
        lib, name = lib_id.split(":")
        s = libsym(lib, name)
        s[1] = lib_id
        used[lib_id] = s
    return used[lib_id]

def pins_of(lib_id, unit):
    s = use(lib_id)
    res = {}
    for sub in findall(s, "symbol"):
        parts = sub[1].rsplit("_", 2)
        u = int(parts[-2])
        if u not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            res[find(p, "number")[1]] = (float(at[1]), float(at[2]), float(at[3]))
    return res

def place_pt(x, y, rot, px, py):
    t = math.radians(rot)
    rx = px * math.cos(t) - py * math.sin(t)
    ry = px * math.sin(t) + py * math.cos(t)
    return (round(x + rx, 2), round(y - ry, 2))

ITEMS = []
def eff(size=1.27, hide=False, justify=None):
    e = [Sym("effects"), [Sym("font"), [Sym("size"), size, size]]]
    if justify: e.append([Sym("justify")] + [Sym(j) for j in justify.split()])
    if hide: e.append([Sym("hide"), Sym("yes")])
    return e

pwr_n = [0]
def vpos(kind, x, y, rot):
    down = kind == "GND"          # body direction at rot 0 (schematic y down)
    v = (0, 5.0 if down else -5.0)
    t = math.radians(rot)
    vx = v[0] * math.cos(t) + v[1] * math.sin(t)
    vy = -v[0] * math.sin(t) + v[1] * math.cos(t)
    return (round(x + vx, 2), round(y + vy, 2))
def power(kind, x, y, rot=0):
    x, y = g(x), g(y)
    pwr_n[0] += 1
    lib_id = "power:" + kind
    use(lib_id)
    ref = "#PWR%02d" % pwr_n[0] if kind != "PWR_FLAG" else "#FLG%02d" % pwr_n[0]
    ITEMS.append([Sym("symbol"), [Sym("lib_id"), lib_id], [Sym("at"), x, y, rot], [Sym("unit"), 1],
                  [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")], [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("no")],
                  [Sym("uuid"), uid()],
                  [Sym("property"), "Reference", ref, [Sym("at"), x, y, 0], eff(hide=True)],
                  [Sym("property"), "Value", kind, [Sym("at"), *vpos(kind, x, y, rot), 0], eff(hide=(kind == "PWR_FLAG"))],
                  [Sym("property"), "Footprint", "", [Sym("at"), x, y, 0], eff(hide=True)],
                  [Sym("property"), "Datasheet", "", [Sym("at"), x, y, 0], eff(hide=True)],
                  [Sym("pin"), "1", [Sym("uuid"), uid()]],
                  [Sym("instances"), [Sym("project"), PROJ, [Sym("path"), "/" + ROOT, [Sym("reference"), ref], [Sym("unit"), 1]]]]])

def g(v):
    return round(round(v / 1.27) * 1.27, 2)

def wire(a, b):
    a = (g(a[0]), g(a[1])); b = (g(b[0]), g(b[1]))
    ITEMS.append([Sym("wire"), [Sym("pts"), [Sym("xy"), a[0], a[1]], [Sym("xy"), b[0], b[1]]],
                  [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), uid()]])

def label(name, x, y, d):
    ang = {"R": 0, "U": 90, "L": 180, "D": 270}[d]
    just = "left bottom" if d in ("R", "U") else "right bottom"
    ITEMS.append([Sym("label"), name, [Sym("at"), x, y, ang], eff(justify=just), [Sym("uuid"), uid()]])

def noconn(x, y):
    ITEMS.append([Sym("no_connect"), [Sym("at"), x, y], [Sym("uuid"), uid()]])

def text(s, x, y, size=1.27, bold=False):
    e = eff(size, justify="left bottom")
    if bold: e[1].append([Sym("bold"), Sym("yes")])
    ITEMS.append([Sym("text"), s, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), x, y, 0], e, [Sym("uuid"), uid()]])

def rect(x1, y1, x2, y2, dash=True):
    ITEMS.append([Sym("rectangle"), [Sym("start"), x1, y1], [Sym("end"), x2, y2],
                  [Sym("stroke"), [Sym("width"), 0.254 if not dash else 0], [Sym("type"), Sym("dash" if dash else "default")]],
                  [Sym("fill"), [Sym("type"), Sym("none")]], [Sym("uuid"), uid()]])

NETS = {}
def comp(lib_id, ref, value, fp, x, y, rot, pins, unit=1, refpos=None, valpos=None, extra=None):
    """pins: {pin_number: net}. net 'GND'/'+12V'/'-12V' -> power symbol, 'NC' -> no-connect."""
    x, y = g(x), g(y)
    pp = pins_of(lib_id, unit)
    sym = [Sym("symbol"), [Sym("lib_id"), lib_id], [Sym("at"), x, y, rot], [Sym("unit"), unit],
           [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")], [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("no")],
           [Sym("uuid"), uid()]]
    if rot in (90, 270) and refpos is None:
        rp, vp, fa, j = (x, y - 3.2), (x, y + 3.2), rot, None
    else:
        rp = refpos or (x + 3.5, y - 1.3)
        vp = valpos or (x + 3.5, y + 1.3)
        fa, j = (rot if rot in (90, 270) else 0), "left"
    sym.append([Sym("property"), "Reference", ref, [Sym("at"), rp[0], rp[1], fa], eff(justify=j)])
    sym.append([Sym("property"), "Value", value, [Sym("at"), vp[0], vp[1], fa], eff(justify=j)])
    sym.append([Sym("property"), "Footprint", fp, [Sym("at"), x, y, 0], eff(hide=True)])
    sym.append([Sym("property"), "Datasheet", "", [Sym("at"), x, y, 0], eff(hide=True)])
    for k, v in (extra or {}).items():
        sym.append([Sym("property"), k, v, [Sym("at"), x, y, 0], eff(hide=True)])
    for num in pp:
        sym.append([Sym("pin"), num, [Sym("uuid"), uid()]])
    sym.append([Sym("instances"), [Sym("project"), PROJ, [Sym("path"), "/" + ROOT, [Sym("reference"), ref], [Sym("unit"), unit]]]])
    ITEMS.append(sym)
    for num, net in pins.items():
        px, py, pa = pp[num]
        pt = place_pt(x, y, rot, px, py)
        a = math.radians(pa + rot + 180)            # outward direction (lib, y up)
        dx, dy = round(math.cos(a)), round(math.sin(a))
        end = (round(pt[0] + 2.54 * dx, 2), round(pt[1] - 2.54 * dy, 2))
        d = {(1, 0): "R", (-1, 0): "L", (0, 1): "U", (0, -1): "D"}[(dx, dy)]
        if net.startswith("lbl:"):
            net = net[4:]
            NETS.setdefault(net, []).append(ref + "." + num)
            wire(pt, end); label(net, end[0], end[1], d); continue
        NETS.setdefault(net, []).append(ref + "." + num)
        if net == "NC":
            noconn(*pt); continue
        wire(pt, end)
        if net in ("GND", "+12V", "-12V"):
            rotp = 0
            if net == "GND":
                rotp = {"D": 0, "U": 180, "R": 90, "L": 270}[d]
            else:
                rotp = {"U": 0, "D": 180, "R": 270, "L": 90}[d]
            power(net, end[0], end[1], rotp)
        else:
            label(net, end[0], end[1], d)

# ---------------- footprints ----------------
FR = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
FCF = "Capacitor_THT:C_Rect_L7.2mm_W3.0mm_P5.00mm_FKS2_FKP2_MKS2_MKP2"
FCC = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FD = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
FPOT = "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical"
FTRIM = "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical"
FDIP4 = "Button_Switch_THT:SW_DIP_SPSTx04_Slide_9.78x12.34mm_W7.62mm_P2.54mm"
FDIP2 = "Button_Switch_THT:SW_DIP_SPSTx02_Slide_9.78x7.26mm_W7.62mm_P2.54mm"

def R(ref, val, x, y, a, b, rot=0): comp("Device:R", ref, val, FR, x, y, rot, {"1": a, "2": b})
def C(ref, val, x, y, a, b, fp=FCC, rot=0): comp("Device:C", ref, val, fp, x, y, rot, {"1": a, "2": b})

# ================= GUC =================
rect(15, 25, 100, 95); text("GUC GIRISI + DEKUPLAJ", 17, 23, 2, True)
comp("Connector_Generic:Conn_01x03", "J1", "+12V / GND / -12V", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
     50.8, 45.72, 0, {"1": "lbl:+12V", "2": "lbl:GND", "3": "lbl:-12V"}, refpos=(49, 39), valpos=(22, 62))
for yy, lab, kind, prot in [(35.56, "+12V", "+12V", 270), (45.72, "GND", "GND", 90), (55.88, "-12V", "-12V", 90)]:
    label(lab, 63.5, yy, "L"); wire((63.5, yy), (71.12, yy)); wire((71.12, yy), (78.74, yy))
    power("PWR_FLAG", 71.12, yy); power(kind, 78.74, yy, prot)
for i, (x, net) in enumerate([(25, "+12V"), (35, "GND"), (45, "-12V")]):
    pass

C("C4", "100n", 30, 75, "+12V", "GND")
C("C5", "100n", 45, 75, "GND", "-12V")
C("C6", "100n", 65, 75, "+12V", "GND")
C("C7", "100n", 80, 75, "GND", "-12V")
text("C4,C5: U1 (LM318) pin 7 / pin 4 yanina", 17, 90, 1.27)
text("C6,C7: U2 (TL084) pin 4 / pin 11 yanina", 17, 93, 1.27)

# ================= BLOK 1 =================
rect(110, 25, 300, 140); text("BLOK 1 - KARE + UCGEN (Schmitt tetikleyici + entegrator)", 112, 23, 2, True)
comp("Amplifier_Operational:LM318N", "U1", "LM318N", "Package_DIP:DIP-8_W7.62mm", 135, 60, 0,
     {"2": "GND", "3": "INP", "6": "O1", "7": "+12V", "4": "-12V", "1": "NC", "5": "NC", "8": "NC"}, refpos=(140, 52), valpos=(140, 68))
R("R2", "10k", 125, 95, "SQ", "INP", rot=90)
R("R1", "4.7k", 125, 115, "TRI", "INP", rot=90)
R("Rlim", "470", 165, 45, "O1", "SQ", rot=90)
comp("Device:D_Zener", "DZ1", "1N750 (4.7V)", FD, 185, 90, 90, {"1": "SQ", "2": "ZM"}, refpos=(192, 88), valpos=(192, 92))
comp("Device:D_Zener", "DZ2", "1N750 (4.7V)", FD, 185, 120, 270, {"2": "ZM", "1": "GND"}, refpos=(192, 118), valpos=(192, 122))
R("Rmin", "4.7k", 210, 45, "SQ", "N1A", rot=90)
comp("Device:R_Potentiometer", "RV1", "100k lin (FREKANS)", FPOT, 235, 60, 0, {"1": "N1A", "2": "N1", "3": "N1"}, refpos=(229, 52), valpos=(229, 70))
comp("Amplifier_Operational:TL084", "U2", "TL084", "Package_DIP:DIP-14_W7.62mm", 280, 65, 0,
     {"2": "N1", "3": "GND", "1": "TRI"}, unit=1, refpos=(284, 57), valpos=(284, 73))
comp("Switch:SW_DIP_x04", "SW1", "KADEME (4lu DIP)", FDIP4, 230, 105, 0, {"1": "N1", "2": "N1", "3": "N1", "8": "CA", "7": "CB", "6": "CC", "4": "NC", "5": "NC"}, refpos=(224, 96), valpos=(222, 114))
C("C1", "56n film", 265, 95, "CA", "TRI", fp=FCF, rot=90)
C("C2", "5.6n film", 265, 110, "CB", "TRI", fp=FCF, rot=90)
C("C3", "560p C0G", 265, 125, "CC", "TRI", rot=90)
text("f = R2 / (4 * R1 * (Rmin + RV1) * C)     SW1: ayni anda sadece BIR anahtar ON (1=56n, 2=5.6n, 3=560p)", 112, 137, 1.5)

# ================= BLOK 2 =================
rect(310, 25, 405, 140); text("BLOK 2 - SINUS (diyotlu sekillendirici)", 312, 23, 2, True)
R("Rs1", "4.7k", 325, 45, "TRI", "ST", rot=90)
comp("Device:R_Potentiometer_Trim", "RV3", "2k trim (SINUS)", FTRIM, 345, 60, 0, {"1": "ST", "2": "SH", "3": "SH"}, refpos=(350, 55), valpos=(350, 66))
R("Rp", "2.2k", 325, 85, "SH", "GND")
comp("Device:D", "D1", "1N4148", FD, 345, 90, 90, {"2": "SH", "1": "GND"}, refpos=(352, 88), valpos=(352, 92))
comp("Device:D", "D2", "1N4148", FD, 365, 90, 270, {"1": "SH", "2": "GND"}, refpos=(372, 88), valpos=(372, 92))
comp("Amplifier_Operational:TL084", "U2", "TL084", "Package_DIP:DIP-14_W7.62mm", 380, 120, 0,
     {"5": "SH", "6": "N3", "7": "SINE"}, unit=2, refpos=(384, 112), valpos=(384, 128))
R("Rf", "47k", 345, 120, "SINE", "N3", rot=90)
R("Rg", "10k", 325, 120, "N3", "GND")

# ================= BLOK 3 =================
rect(15, 155, 405, 252); text("BLOK 3 - KARE TAMPON + DALGA SECICI + GENLIK + CIKIS", 17, 153, 2, True)
R("Rq1", "4.7k", 35, 180, "SQ", "QD", rot=90)
R("Rq2", "4.7k", 35, 205, "QD", "GND")
comp("Amplifier_Operational:TL084", "U2", "TL084", "Package_DIP:DIP-14_W7.62mm", 75, 190, 0,
     {"12": "QD", "13": "SQB", "14": "SQB"}, unit=4, refpos=(79, 182), valpos=(79, 198))
R("Rw1", "470", 100, 181, "SQB", "WSQ", rot=90)
R("Rw2", "470", 100, 197, "TRI", "WTR", rot=90)
R("Rw3", "470", 100, 213, "SINE", "WSN", rot=90)
comp("Switch:SW_DIP_x04", "SW2", "DALGA (4lu DIP)", FDIP4, 138, 192, 0, {"1": "WSQ", "2": "WTR", "3": "WSN", "8": "SEL", "7": "SEL", "6": "SEL", "4": "NC", "5": "NC"}, refpos=(132, 183), valpos=(130, 201))
comp("Device:R_Potentiometer", "RV2", "10k log (GENLIK)", FPOT, 165, 195, 0, {"1": "SEL", "2": "A1", "3": "GND"}, refpos=(170, 190), valpos=(170, 201))
R("Rd1", "91k", 195, 180, "A1", "A01", rot=90)
R("Rd2", "10k", 215, 200, "A01", "GND")
comp("Switch:SW_DIP_x02", "SW3", "x1 / x0.1 (2li DIP)", FDIP2, 245, 190, 0, {"1": "A1", "4": "U4P", "2": "A01", "3": "U4P"}, refpos=(239, 184), valpos=(237, 196))
comp("Amplifier_Operational:TL084", "U2", "TL084", "Package_DIP:DIP-14_W7.62mm", 290, 195, 0,
     {"10": "U4P", "9": "N4", "8": "O4"}, unit=3, refpos=(294, 187), valpos=(294, 203))
R("Rf4", "2.2k", 290, 215, "O4", "N4", rot=90)
R("Rg4", "10k", 270, 228, "N4", "GND")
R("Rout", "100", 330, 195, "O4", "OUT", rot=90)
comp("Connector_Generic:Conn_01x02", "J2", "CIKIS", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
     375, 195, 180, {"1": "OUT", "2": "GND"}, refpos=(372, 188), valpos=(372, 202))
comp("Amplifier_Operational:TL084", "U2", "TL084", "Package_DIP:DIP-14_W7.62mm", 355, 225, 0,
     {"4": "+12V", "11": "-12V"}, unit=5, refpos=(362, 222), valpos=(362, 228))
text("U2: TL084 (TL074 de olur). A = entegrator, B = sinus yukseltec, C = cikis (x1.22), D = kare tampon.", 17, 244, 1.5)
text("SW2: sadece BIR anahtar ON (1=kare, 2=ucgen, 3=sinus). Rw1-3 iki anahtar birden acilirsa op-amp cikislarini korur. SW3: 1=x1, 2=x0.1. Test yuku kartta yok.", 17, 249, 1.5)

# ---------------- write ----------------
lib_symbols = [Sym("lib_symbols")] + list(used.values())
doc = [Sym("kicad_sch"), [Sym("version"), 20231120], [Sym("generator"), "eeschema"], [Sym("generator_version"), "8.0"],
       [Sym("uuid"), ROOT], [Sym("paper"), "A3"],
       [Sym("title_block"), [Sym("title"), "EEE311 Analog Fonksiyon Ureteci"], [Sym("rev"), "1"],
        [Sym("comment"), 1, "Kare / ucgen / sinus, 100 Hz - 100 kHz, 50 mV - 5 Vpp"]],
       lib_symbols] + ITEMS + [[Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]]]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write(dump(doc) + "\n")
pro = os.path.splitext(OUT)[0] + ".kicad_pro"
if not os.path.exists(pro):
    json.dump({"meta": {"filename": os.path.basename(pro), "version": 1}}, open(pro, "w"))
json.dump({k: v for k, v in NETS.items()}, open(os.path.join(os.path.dirname(__file__), "intended_nets.json"), "w"), indent=0)
print("ok", len(ITEMS), "items,", len(used), "lib symbols")
