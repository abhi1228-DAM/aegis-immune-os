"""Optional Isaac Sim stage-load smoke test. Run only in a supported Isaac Sim installation."""
from pathlib import Path
from isaacsim import SimulationApp
app=SimulationApp({"headless":True})
try:
    import omni.usd
    ctx=omni.usd.get_context()
    path=Path(__file__).resolve().parent/"assets/aegis_arm.usda"
    ctx.open_stage(str(path))
    for _ in range(180):
        app.update()
        stage=ctx.get_stage()
        if stage and stage.GetPrimAtPath("/World/Arm/Link1"):break
    else:raise RuntimeError("AEGIS stage failed to open")
    assert stage.GetPrimAtPath("/World/HumanProtectionZone")
    print("AEGIS USD scene loaded. No physics or robot actuation validated.")
finally:app.close()
