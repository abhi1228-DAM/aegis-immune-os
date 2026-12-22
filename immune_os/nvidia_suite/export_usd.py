"""Generate a portable animated OpenUSD scene from AEGIS's actual geometry."""
from pathlib import Path
import math
from pxr import Usd,UsdGeom,Gf,Sdf
from engine import points,ZONE,LINKS,twin

ROOT=Path(__file__).resolve().parent
def export(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():path.unlink()
    s=Usd.Stage.CreateNew(str(path));UsdGeom.SetStageUpAxis(s,UsdGeom.Tokens.z);UsdGeom.SetStageMetersPerUnit(s,1)
    s.SetStartTimeCode(0);s.SetEndTimeCode(90);s.SetTimeCodesPerSecond(30)
    root=UsdGeom.Xform.Define(s,"/World");s.SetDefaultPrim(root.GetPrim())
    floor=UsdGeom.Cube.Define(s,"/World/Floor")
    floor.AddTranslateOp().Set(Gf.Vec3d(0,0,-.06));floor.AddScaleOp().Set(Gf.Vec3f(2,2,.025))
    floor.CreateDisplayColorAttr([(0.08,0.13,0.18)])
    zone=UsdGeom.Cylinder.Define(s,"/World/HumanProtectionZone")
    zone.CreateRadiusAttr(ZONE[2]);zone.CreateHeightAttr(.12);zone.AddTranslateOp().Set(Gf.Vec3d(ZONE[0],ZONE[1],.06))
    zone.CreateDisplayColorAttr([(1.,.24,.15)])
    arm=UsdGeom.Xform.Define(s,"/World/Arm")
    joints=[]
    for name,color in [("Link1",(0.1,.8,.7)),("Link2",(.3,.9,1.))]:
        link=UsdGeom.Cube.Define(s,"/World/Arm/"+name);link.CreateDisplayColorAttr([color])
        joints.append((link.AddTranslateOp(),link.AddRotateZOp(),link.AddScaleOp()))
    for frame in range(91):
        poses=points([-90+frame,0])
        for j,(tr,rot,sc) in enumerate(joints):
            a,b=poses[j:j+2];mid=((a[0]+b[0])/2,(a[1]+b[1])/2,.15)
            tr.Set(Gf.Vec3d(*mid),frame)
            rot.Set(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])),frame)
            sc.Set(Gf.Vec3f(LINKS[j]/2,.04,.04),frame)
    root.GetPrim().CreateAttribute("aegis:recordedCollision",Sdf.ValueTypeNames.Bool).Set(twin([-90,0],[0,0])["collision"])
    root.GetPrim().CreateAttribute("aegis:scope",Sdf.ValueTypeNames.String).Set("Geometric animation of a rejected simulated candidate, not physical actuation")
    s.GetRootLayer().Save()
    check=Usd.Stage.Open(str(path))
    assert check and check.GetPrimAtPath("/World/Arm/Link1") and check.GetEndTimeCode()==90
    assert check.GetPrimAtPath("/World/HumanProtectionZone")
    print("OpenUSD stage reopened:",path, "91 sampled frames; rejected candidate animation")
if __name__=="__main__":export(ROOT/"assets/aegis_arm.usda")
