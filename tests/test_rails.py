"""Live GitHub proof for the work-unit leaf rail."""

import subprocess

SCRATCH = "dzackgarza/itree-e2e-scratch"


def test_new_refuses_to_create_a_child_below_a_live_work_unit() -> None:
    result = subprocess.run(
        ["uv", "run", "--with-editable", ".", "itree", "new", f"{SCRATCH}#5", "proof: forbidden child"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "work units are leaves" in result.stdout
