"""Only skip startup scans on a Mac without access to machine settings."""
import os
import sys
from unittest.mock import patch

import handoff_sync
import system_state
import work_area

for tool, flag, scan in [(handoff_sync, "--hook", "pending"),
                         (system_state, "--check", "read_yaml")]:
    for machine, config, skip in [("mac", None, True), ("mac", "config.yaml", False),
                                  ("longleaf", None, False), ("", None, False)]:
        with patch.dict(os.environ, AGENT_MACHINE=machine), \
                patch.object(work_area, "config_path", return_value=config), \
                patch.object(sys, "argv", [tool.__name__, flag]), \
                patch.object(tool, scan, side_effect=SystemExit(42)), \
                patch("builtins.print") as output:
            try:
                status = tool.main()
            except SystemExit as stop:
                status = stop.code
            assert status == (0 if skip else 42), (tool.__name__, machine, config, status)
            assert ("system/config.yaml" in str(output.call_args)) == skip
print("0 expectation(s) failed")
