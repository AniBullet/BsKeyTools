import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/check-bs-retarget-lists.ps1"


def preset(rows, root=None, hips="Hips", v2=False):
    values = ["~undefined~"] * rows
    offset = int(v2)
    if v2:
        values[0] = "v2"
    values[offset] = hips
    if root is not None:
        values[offset+69] = root
    return values


CASES = [
    ("legacy conflict", {"one": preset(70,"Hips")}, 1, ["one"], []),
    ("v2 conflict", {"two": preset(77,"hIPs",v2=True)}, 1, ["two"], []),
    ("legacy 69", {"three": preset(69)}, 0, [], ["three"]),
    ("legacy 70", {"four": preset(70,"Root")}, 0, [], []),
    ("partial axes", {"five":preset(74,"Root"), "six":preset(76,"Root")}, 0, [], []),
    ("undefined slots", {"seven":preset(77,"~undefined~","~undefined~",True)}, 0, [], ["seven"]),
    ("short v2", {"eight":preset(76,"Root",v2=True)}, 1, ["eight"], []),
    ("multiple errors", {"nine":preset(70,"Hips"),"ten":preset(77,"Hips",v2=True)}, 1,
     ["nine","ten"], []),
]


def probe(script, case):
    label, files, code, errors, warnings = case
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        (base/"tools").mkdir()
        dest = base/"tools/check.ps1"
        shutil.copyfile(script, dest)
        folder = base/"_BsKeyTools/Scripts/BulletScripts/Res/BsMappingList"
        folder.mkdir(parents=True)
        for name, values in files.items():
            (folder/(name+".list")).write_bytes(("\n".join(values)+"\n").encode())
        command = (
            "$records = @(& ./tools/check.ps1 2>&1 3>&1); $rc = $LASTEXITCODE; "
            "$records | ForEach-Object { if ($_ -is [Management.Automation.ErrorRecord]) "
            "{ 'ERROR ' + $_.Exception.Message } elseif ($_ -is [Management.Automation.WarningRecord]) "
            "{ 'WARN ' + $_.Message } }; exit $rc")
        result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
            "Bypass","-Command",command],cwd=temp,capture_output=True,timeout=25)
        output = result.stdout.decode(errors="replace").splitlines()
        ok = (result.returncode == code and all(any(line.startswith("ERROR ") and n+".list" in line
              for line in output) for n in errors) and all(any(line.startswith("WARN ") and n+".list"
              in line for line in output) for n in warnings))
        if code == 0:
            ok = ok and not any(line.startswith("ERROR ") for line in output)
        return dict(case=label,passed=ok,exit=result.returncode,output=output)


class RetargetPresetTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("powershell"), "requires Windows PowerShell")
    def test_presets(self):
        for case in CASES:
            with self.subTest(case=case[0]):
                observed = probe(SCRIPT,case)
                self.assertTrue(observed["passed"], json.dumps(observed))
