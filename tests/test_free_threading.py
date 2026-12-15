# This file is part of sphgeom.
#
# Developed for the LSST Data Management System.
# This product includes software developed by the LSST Project
# (http://www.lsst.org).
# See the COPYRIGHT file at the top-level directory of this distribution
# for details of code ownership.
#
# This software is dual licensed under the GNU General Public License and also
# under a 3-clause BSD license. Recipients may choose which of these licenses
# to use; please see the files gpl-3.0.txt and/or bsd_license.txt,
# respectively.  If you choose the GPL option then the following text applies
# (but note that there is still no warranty even if you opt for BSD instead):
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
#

import os
import subprocess
import sys
import sysconfig
import unittest


@unittest.skipUnless(sysconfig.get_config_var("Py_GIL_DISABLED"), "Requires a free-threaded Python build")
class FreeThreadingTestCase(unittest.TestCase):
    """Test support for free-threaded Python."""

    def test_import_keeps_gil_disabled(self):
        """Importing lsst.sphgeom must not re-enable the GIL."""
        env = {key: value for key, value in os.environ.items() if key != "PYTHON_GIL"}
        result = subprocess.run(
            [sys.executable, "-c", "import sys, lsst.sphgeom; print(sys._is_gil_enabled())"],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(result.stdout.strip(), "False", msg=result.stderr)


if __name__ == "__main__":
    unittest.main()
