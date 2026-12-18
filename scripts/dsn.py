"""Export DSN for Freerouting, or import SES back. Usage: dsn.py export|import board.kicad_pcb file"""
import sys, pcbnew
mode, pcb, f = sys.argv[1:4]
b = pcbnew.LoadBoard(pcb)
if mode == "export":
    ds = b.GetDesignSettings()
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(pcbnew.FromMM(0.4))
    nc.SetClearance(pcbnew.FromMM(0.25))
    nc.SetViaDiameter(pcbnew.FromMM(0.8))
    nc.SetViaDrill(pcbnew.FromMM(0.4))
    b.Save(pcb)
    # export without zones so Freerouting also routes GND as real tracks (zone stays in the .kicad_pcb)
    for z in list(b.Zones()):
        b.Remove(z)
    print("export", pcbnew.ExportSpecctraDSN(b, f))
else:
    print("import", pcbnew.ImportSpecctraSES(b, f))
    b.Save(pcb)
