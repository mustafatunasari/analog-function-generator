"""Create the PCB (placed, unrouted, GND zone) from the KiCad netlist. Run with KiCad's python."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from sexp import parse, find, findall

NET, OUT = sys.argv[1], sys.argv[2]
FPDIR = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
mm = pcbnew.FromMM

n = parse(open(NET, encoding="utf-8").read())[0]
comps = {}
for c in findall(find(n, "components"), "comp"):
    ts = [t for t in findall(c, "tstamps")]
    comps[find(c, "ref")[1]] = (find(c, "value")[1], find(c, "footprint")[1], ts[0][1] if ts else "")
nets = {}
for net in findall(find(n, "nets"), "net"):
    name = find(net, "name")[1]
    for node in findall(net, "node"):
        nets[(find(node, "ref")[1], find(node, "pin")[1])] = name

X0, Y0, W, H = 100, 100, 130, 95
# (x, y, rotation) in mm
P = {
    "J1": (106, 126, 0),
    "C4": (111, 109, 90), "C5": (118, 127, 0), "C6": (190, 108, 0), "C7": (190, 140, 0),
    # Blok 1
    "U1": (118, 113, 0),
    "R2": (130, 112, 0), "R1": (130, 117, 0), "Rlim": (130, 122, 0),
    "DZ1": (130, 127, 0), "DZ2": (130, 132, 0), "Rmin": (130, 137, 0),
    "C1": (150, 112, 0), "C2": (150, 118, 0), "C3": (150, 124, 0),
    "U2": (172, 118, 0),
    # Blok 2
    "Rs1": (200, 112, 0), "RV3": (222, 112, 0), "Rp": (200, 117, 0),
    "D1": (200, 122, 0), "D2": (200, 127, 0), "Rf": (200, 132, 0), "Rg": (200, 137, 0),
    # Blok 3
    "Rq1": (130, 143, 0), "Rq2": (130, 148, 0), "Rd1": (170, 142, 0), "Rd2": (170, 147, 0),
    "Rf4": (200, 145, 0), "Rg4": (200, 150, 0), "Rout": (200, 155, 0),
    # on panel (front edge)
    "RV1": (108, 168, 90), "SW1": (124, 174, 0), "SW2": (147, 174, 0),
    "Rw1": (150, 152, 0), "Rw2": (150, 157, 0), "Rw3": (150, 162, 0),
    "RV2": (170, 168, 90), "SW3": (190, 176, 0), "J2": (222, 175, 0),
}

board = pcbnew.CreateEmptyBoard()
netinfo = {}
def getnet(name):
    if name not in netinfo:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    return netinfo[name]

for ref, (val, fpid, tstamp) in comps.items():
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint not found " + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(val)
    if tstamp:
        fp.SetPath(pcbnew.KIID_PATH("/" + tstamp))
    board.Add(fp)
    x, y, r = P[ref]
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(r)
    for pad in fp.Pads():
        key = (ref, pad.GetNumber())
        if key in nets:
            pad.SetNet(getnet(nets[key]))
    fp.Value().SetVisible(False)

# board outline
pts = [(X0, Y0), (X0 + W, Y0), (X0 + W, Y0 + H), (X0, Y0 + H)]
for a, b in zip(pts, pts[1:] + pts[:1]):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1])))
    s.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    board.Add(s)

# mounting holes
for i, (hx, hy) in enumerate([(X0 + 4, Y0 + 4), (X0 + W - 4, Y0 + 4), (X0 + 4, Y0 + H - 4), (X0 + W - 4, Y0 + H - 4)]):
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    fp.SetReference("H%d" % (i + 1)); fp.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetBoardOnly(True)
    board.Add(fp)

def silk(txt, x, y, size=1.5, left=False):
    t = pcbnew.PCB_TEXT(board)
    if left: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetText(txt); t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetLayer(pcbnew.F_SilkS); t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
    board.Add(t)

silk("EEE311 ANALOG FONKSIYON URETECI", X0 + 65, Y0 + 3.5, 2.0)
silk("+12V", 108.5, 126, 1.0, True); silk("GND", 108.5, 128.54, 1.0, True); silk("-12V", 108.5, 131.08, 1.0, True)
silk("FREKANS", 108, 150, 1.2); silk("KADEME", 128, 187, 1.2); silk("DALGA", 151, 187, 1.2); silk("1=56n 2=5.6n 3=560p", 128, 189.5, 0.9); silk("1=KARE 2=UCGEN 3=SINUS", 151, 189.5, 0.9)
silk("GENLIK", 170, 150, 1.2); silk("x1 / x0.1", 194, 185, 1.2); silk("1=x1 2=x0.1", 194, 187.5, 0.9); silk("CIKIS", 223, 180, 1.2)
silk("SINUS AYAR", 220, 118, 1.0)

# GND zone on bottom copper
gnd = getnet("GND")
z = pcbnew.ZONE(board)
z.SetLayer(pcbnew.B_Cu); z.SetNet(gnd)
z.SetLocalClearance(mm(0.4)); z.SetMinThickness(mm(0.25))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
o = z.Outline(); o.NewOutline()
for (px, py) in [(X0 + 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + H - 0.5), (X0 + 0.5, Y0 + H - 0.5)]:
    o.Append(mm(px), mm(py))
board.Add(z)

# design rules suited to hobby fabs
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.25)
ds.m_MinClearance = mm(0.2)

# zones are filled by kicad-cli --refill-zones
board.Save(OUT)
print("saved", OUT, len(comps), "parts", len(netinfo), "nets")
